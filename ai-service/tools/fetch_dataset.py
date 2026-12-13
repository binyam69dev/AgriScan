"""G1 - resumable, verified dataset download.

Guarantees
----------
* max 6 concurrent workers, max 3 attempts per file
* one 90 s total deadline per file, covering connection, body, retries and backoff
* every blocking read sets its socket timeout to at most the remaining budget
* downloads land in ``.part`` and are renamed only after decode + SHA-256 succeed
* resume verifies the stored SHA-256; unverified files are deleted and refetched

Run ``--self-test-timeout`` to prove the deadline behaviour against a local
stalling server (no network required).
"""

from __future__ import annotations

import argparse
import csv
import http.client
import json
import socket
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dataset_common as dc

MAX_WORKERS = 6
MAX_ATTEMPTS = 3
DEFAULT_DEADLINE = 90.0
SOCKET_CAP = 20.0
MAX_BYTES = 8 * 1024 * 1024
USER_AGENT = "AgriScan-Dataset-Fetcher/1.0"

PROGRESS_EVERY = 25


class Retryable(Exception):
    """Failure worth another attempt inside the same deadline."""


class Permanent(Exception):
    """Failure that retrying will not fix (e.g. 404)."""


@dataclass
class Record:
    repo_path: str
    cls: str
    ok: bool
    skipped: bool
    attempts: int
    elapsed: float
    status: int | None
    bytes: int
    sha256: str
    format: str
    width: int
    height: int
    error: str
    finished_at: str


def local_path(repo_path: str) -> Path:
    # repo_path looks like raw/color/<class>/<file>; RAW already is that root.
    return dc.RAW / "/".join(repo_path.split("/")[2:])


class Session:
    """One keep-alive connection per worker thread.

    A fresh TLS handshake per file was measured at 25-30 s on this link, while
    reusing a connection served the same files in 0.7-11 s. Six threads therefore
    hold at most six connections, which keeps the concurrency promise while
    removing almost all handshake cost.
    """

    def __init__(self) -> None:
        self.conn: http.client.HTTPConnection | None = None

    def open(self, scheme: str, host: str, port: int, remaining: float) -> http.client.HTTPConnection:
        if self.conn is None:
            factory = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
            timeout = max(0.5, min(SOCKET_CAP, remaining))
            self.conn = factory(host, port, timeout=timeout)
        return self.conn

    def close(self) -> None:
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:  # noqa: BLE001 - closing must never raise
                pass
            self.conn = None


_THREAD_STATE = threading.local()


def session() -> Session:
    current = getattr(_THREAD_STATE, "session", None)
    if current is None:
        current = Session()
        _THREAD_STATE.session = current
    return current


def _read_timeout(deadline: float) -> float:
    return max(0.5, min(SOCKET_CAP, deadline - time.monotonic()))


def download(url: str, deadline: float) -> tuple[int, bytes]:
    """GET ``url`` on a reused connection, with a hard total deadline.

    The socket timeout is recomputed before every blocking read, so one stalled
    read can never run past the file's budget.
    """
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Retryable("deadline exhausted before request")

    target = urllib.parse.urlsplit(url)
    path = target.path + (f"?{target.query}" if target.query else "")
    own = session()
    try:
        conn = own.open(target.scheme or "https", target.hostname or "", target.port or 443, remaining)
        if conn.sock is not None:  # already connected: shrink before the write
            conn.sock.settimeout(_read_timeout(deadline))
        conn.request("GET", path, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"})
        if conn.sock is not None:
            conn.sock.settimeout(_read_timeout(deadline))
        response = conn.getresponse()
        status = response.status
        if status == 404:
            own.close()
            raise Permanent("HTTP 404 not found")
        if status == 429 or 500 <= status < 600:
            own.close()
            raise Retryable(f"HTTP {status}")
        if status != 200:
            own.close()
            raise Permanent(f"HTTP {status}")

        sock = getattr(getattr(response.fp, "raw", None), "_sock", None) or conn.sock
        chunks: list[bytes] = []
        total = 0
        while True:
            if deadline - time.monotonic() <= 0:
                own.close()
                raise Retryable("deadline exceeded while reading body")
            if sock is not None:
                try:
                    sock.settimeout(_read_timeout(deadline))
                except OSError:
                    sock = None
            block = response.read(65536)
            if not block:
                break
            chunks.append(block)
            total += len(block)
            if total > MAX_BYTES:
                own.close()
                raise Permanent(f"response larger than {MAX_BYTES} bytes")
        if response.will_close:
            own.close()
        return status, b"".join(chunks)
    except Permanent:
        own.close()
        raise
    except Retryable:
        own.close()
        raise
    except (OSError, http.client.HTTPException) as exc:
        own.close()
        raise Retryable(f"{type(exc).__name__}: {exc}") from exc


def fetch_bytes(url: str, deadline_seconds: float, attempts: int = MAX_ATTEMPTS) -> tuple[int, bytes, int]:
    """Fetch with retries confined to one deadline. Returns (status, data, attempts)."""
    deadline = time.monotonic() + deadline_seconds
    last_error = "no attempt executed"
    used = 0
    while used < attempts:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        used += 1
        try:
            status, data = download(url, deadline)
            return status, data, used
        except Retryable as exc:
            last_error = str(exc)
            if used >= attempts:
                break
            backoff = 2 ** (used - 1)
            remaining = deadline - time.monotonic()
            if backoff >= remaining:
                break  # never let a sleep push us past the deadline
            time.sleep(backoff)
        except Permanent as exc:
            raise Permanent(str(exc)) from exc
    error = Retryable(last_error)
    error.attempts = used  # type: ignore[attr-defined]
    raise error


def fetch_one(repo_path: str, cls: str, known: dict[str, dict], deadline: float) -> Record:
    dest = local_path(repo_path)
    started = time.monotonic()
    known_sha = known.get(repo_path, {}).get("sha256")

    # --- resume: only an exact SHA match counts as done -------------------- #
    if dest.exists():
        if known_sha and dc.sha256_file(dest) == known_sha:
            return Record(repo_path, cls, True, True, 0, 0.0, None, dest.stat().st_size,
                          known_sha, "", 0, 0, "", dc.now_iso())
        dest.unlink()  # unrecorded, short or altered: never trust it

    url = dc.RAW_URL + urllib.parse.quote(repo_path)
    try:
        status, data, attempts = fetch_bytes(url, deadline)
        facts = dc.inspect_image_bytes(data)  # full decode
        digest = dc.sha256_bytes(data)
        dc.atomic_write(dest, data)
        return Record(repo_path, cls, True, False, attempts, round(time.monotonic() - started, 2),
                      status, len(data), digest, facts["format"], facts["width"], facts["height"],
                      "", dc.now_iso())
    except Permanent as exc:
        return Record(repo_path, cls, False, False, 1, round(time.monotonic() - started, 2),
                      None, 0, "", "", 0, 0, str(exc), dc.now_iso())
    except Retryable as exc:
        return Record(repo_path, cls, False, False, getattr(exc, "attempts", MAX_ATTEMPTS),
                      round(time.monotonic() - started, 2),
                      None, 0, "", "", 0, 0, str(exc), dc.now_iso())
    except Exception as exc:  # noqa: BLE001 - verification failure is a failure
        return Record(repo_path, cls, False, False, 1, round(time.monotonic() - started, 2),
                      None, 0, "", "", 0, 0, f"verify: {type(exc).__name__}: {exc}", dc.now_iso())


def load_known() -> dict[str, dict]:
    records = {}
    for record in dc.read_jsonl(dc.MANIFESTS / "downloads.jsonl"):
        if record.get("ok") and record.get("sha256"):
            records[record["repo_path"]] = record
    return records


def write_manifests() -> tuple[int, int]:
    records = dc.read_jsonl(dc.MANIFESTS / "downloads.jsonl")
    latest: dict[str, dict] = {}
    for record in records:
        latest[record["repo_path"]] = record
    rows = sorted(latest.values(), key=lambda r: r["repo_path"])
    fields = list(Record.__dataclass_fields__)
    with (dc.MANIFESTS / "raw_downloads.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    failures = [r for r in rows if not r["ok"]]
    with (dc.LOGS / "download_failures.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["repo_path", "cls", "attempts", "elapsed", "error", "finished_at"])
        writer.writeheader()
        for row in failures:
            writer.writerow({key: row[key] for key in ("repo_path", "cls", "attempts", "elapsed", "error", "finished_at")})
    return len(rows), len(failures)


# --------------------------------------------------------------------------- #
# Controlled timeout self-test
# --------------------------------------------------------------------------- #
def self_test_timeout() -> int:
    print("self-test: stalling server must be aborted at the deadline")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(8)
    port = server.getsockname()[1]

    def stall() -> None:
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            threading.Thread(target=lambda c=conn: (time.sleep(60), c.close()), daemon=True).start()

    threading.Thread(target=stall, daemon=True).start()

    # (a) server accepts but never answers: the 4 s deadline must abort it
    started = time.monotonic()
    try:
        fetch_bytes(f"http://127.0.0.1:{port}/stall", deadline_seconds=4.0)
        stalled_ok = False
    except Retryable:
        stalled_ok = True
    stalled_elapsed = time.monotonic() - started

    # (b) closed port: fast failures + backoff must not stretch a 3 s deadline
    closed = socket.socket()
    closed.bind(("127.0.0.1", 0))
    closed_port = closed.getsockname()[1]
    closed.close()
    started = time.monotonic()
    attempts_used = 0
    try:
        fetch_bytes(f"http://127.0.0.1:{closed_port}/closed", deadline_seconds=3.0)
        refused_ok = False
    except Retryable:
        refused_ok = True
    refused_elapsed = time.monotonic() - started

    print(f"(a) stalled request aborted={stalled_ok} elapsed={stalled_elapsed:.2f}s (deadline 4.0s)")
    print(f"(b) refused requests aborted={refused_ok} elapsed={refused_elapsed:.2f}s (deadline 3.0s)")
    ok = stalled_ok and stalled_elapsed <= 6.0 and refused_ok and refused_elapsed <= 5.0
    print("self-test: PASS" if ok else "self-test: FAIL")
    return 0 if ok else 1


# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(description="AgriScan dataset fetcher (G1)")
    parser.add_argument("--all", action="store_true", help="fetch every selected image")
    parser.add_argument("--max-files", type=int, default=0, help="limit number of jobs (testing)")
    parser.add_argument("--per-class", type=int, default=0, help="limit jobs per class (testing)")
    parser.add_argument("--budget-seconds", type=float, default=0.0, help="stop dispatching after N seconds")
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    parser.add_argument("--deadline", type=float, default=DEFAULT_DEADLINE)
    parser.add_argument("--self-test-timeout", action="store_true")
    args = parser.parse_args()

    if args.self_test_timeout:
        return self_test_timeout()
    if not args.all and args.max_files <= 0 and args.per_class <= 0:
        parser.error("pass --all, --max-files N or --per-class N")

    workers = max(1, min(args.workers, MAX_WORKERS))
    dc.ensure_disk_space()

    lines = dc.load_source_lines()
    jobs: list[tuple[str, str]] = []
    for line in lines:
        item = dc.trackable_line(line)
        if item:
            jobs.append(item)
    if args.max_files:
        jobs = jobs[: args.max_files]
    if args.per_class:
        picked: list[tuple[str, str]] = []
        seen: dict[str, int] = {}
        for cls, repo_path in jobs:
            if seen.get(cls, 0) < args.per_class:
                seen[cls] = seen.get(cls, 0) + 1
                picked.append((cls, repo_path))
        jobs = picked

    known = load_known()
    print(f"jobs={len(jobs)} workers={workers} deadline={args.deadline}s attempts<={MAX_ATTEMPTS}")
    started = time.monotonic()
    done = failed = skipped = 0
    downloaded_bytes = 0

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fetch_one, repo_path, cls, known, args.deadline): repo_path
                   for cls, repo_path in jobs}
        budget_hit = False
        for future in as_completed(futures):
            if not budget_hit and args.budget_seconds and time.monotonic() - started > args.budget_seconds:
                budget_hit = True
                print("budget reached: cancelling queued jobs, finishing in-flight ones")
                for pending_future in futures:
                    pending_future.cancel()
            if future.cancelled():
                continue
            try:
                record = future.result()
            except Exception as exc:  # noqa: BLE001 - never lose the run over one file
                failed += 1
                print(f"worker error: {type(exc).__name__}: {exc}")
                continue
            if record.skipped:
                skipped += 1
            elif record.ok:
                done += 1
                downloaded_bytes += record.bytes
            else:
                failed += 1
            # Every outcome is recorded, failures included: the append-only log is
            # the evidence trail and the source of the failure report.
            dc.append_jsonl(dc.MANIFESTS / "downloads.jsonl", asdict(record))
            if (done + failed + skipped) % PROGRESS_EVERY == 0:
                elapsed = time.monotonic() - started
                rate = downloaded_bytes / elapsed if elapsed else 0
                print(f"progress: ok={done} failed={failed} skipped={skipped} "
                      f"rate={rate/1024:.1f} KiB/s elapsed={elapsed/60:.1f} min")

    total_rows, failure_rows = write_manifests()
    elapsed = time.monotonic() - started
    print(f"finished: ok={done} failed={failed} skipped={skipped} "
          f"bytes={downloaded_bytes} elapsed={elapsed:.1f}s manifest_rows={total_rows}")
    if failure_rows:
        print(f"failures logged: {failure_rows} -> {dc.LOGS / 'download_failures.csv'}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
