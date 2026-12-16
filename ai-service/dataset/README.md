# Dataset — PlantVillage tomato subset

This directory holds the Phase 4 dataset preparation artifacts for the AgriScan
binary leaf classifier (`healthy` / `diseased`).

The runtime of the backend (`app.py`, `config.py`, `image_processing.py`,
`prediction.py`, `api/`, `services/`, `providers/`, `utils/`) is **not**
involved in dataset preparation and was not modified. All dataset work lives in
`ai-service/tools/` and writes only under `ai-service/dataset/`.

---

## 1. Provenance

| Field | Value |
|---|---|
| Dataset | PlantVillage, `color` variant |
| Citation | Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). *Using Deep Learning for Image-Based Plant Disease Detection.* Frontiers in Plant Science, 7:1419. DOI `10.3389/fpls.2016.01419` |
| Metadata mirror | `mohanty/PlantVillage` (Hugging Face), revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| Per-file delivery | `https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/` |
| Native format | 256×256 RGB JPEG |

The mirror publishes the class lists (`color_train.txt`, `color_test.txt`) and the
`leaf-map.json` leaf metadata, but no per-file image access, so bytes are fetched
from the upstream GitHub repository. Both metadata files and the leaf map are
stored verbatim under `manifests/source_files/` with their SHA-256 recorded in
`manifests/audit.json`, so the selection is reproducible without network access.

## 2. Licensing — unresolved, deliberately not described as verified

> The Hugging Face dataset card for `mohanty/PlantVillage` declares **CC BY-SA 3.0**.
> The upstream repository `spMohanty/PlantVillage-Dataset` contains **no licence
> file** (GitHub's licence API returns `null`), and the article's licence does not
> by itself establish the rights in the image files. **The underlying image rights
> are therefore not verified.**
>
> Images are used for internal, unpublished prototype development only. Raw
> images, processed images, and any model trained on them will **not** be publicly
> redistributed or published until the applicable image rights are clarified with
> the authors.

This constraint carries into Phase 5: the trained artifact stays internal.

`PlantWild` was rejected (CC BY-NC-ND 4.0). `PlantDoc` (CC BY 4.0) may be used
later as an optional qualitative external check only — never as a headline metric.

## 3. Class scope

Binary target, matching the frozen Phase 3 `ALLOWED_LABELS = ("healthy", "diseased")`:

| Source class | Binary label |
|---|---|
| `Tomato___Bacterial_spot` | diseased |
| `Tomato___Early_blight` | diseased |
| `Tomato___Late_blight` | diseased |
| `Tomato___Leaf_Mold` | diseased |
| `Tomato___Septoria_leaf_spot` | diseased |
| `Tomato___healthy` | healthy |

Excluded on purpose: `Tomato___Tomato_Yellow_Leaf_Curl_Virus`, `Tomato___Tomato_mosaic_virus`,
`Tomato___Spider_mites Two-spotted_spider_mite` (pest damage), `Tomato___Target_Spot`.

The class imbalance (diseased ≫ healthy) is handled with **train-only** class
weights in Phase 5. No image is duplicated or moved between splits to equalise it.

## 4. Leaf grouping

```
group = f"{class}|MAP|{leaf_map[key]}"   if leaf_map[key] starts with f"{class}:::"
group = f"{FAMILY}|KEY|<base>"           elif FAMILY is GH_HL, GHLB2 or GHLB2ES
group = f"{class}|KEY|{key}"             otherwise
```

`key` is the filename suffix after `___`, lowercased. The class-prefix guard is
mandatory: `leaf-map.json` contains cross-class key collisions (e.g. tomato
`healthy` filenames that resolve to a `Blueberry___healthy:::` entry).

The fallback rule parses `FAMILY Leaf <base>[.<sub>][ Day <n>]` and keeps `<base>`,
discarding `<sub>` and `Day <n>`. Within `GH_HL`, `GHLB2` and `GHLB2ES` that suffix
is a repeat capture of one physical leaf: `504.1`/`504.2`, `124.2`/`124.3`,
`63`/`63.1` share silhouette, notches, venation and lesion geometry. The disease
class is deliberately **not** part of that key — one leaf may carry different
labels across captures — so such a pair can never be split.

`GHLB` and `GHLB_PS` are deliberately **not** base-grouped. Their largest merged
groups (17 and 15 images) contain visibly different leaf outlines across subs and
days, so there `<n>.<sub>` indexes a leaf rather than a capture, and merging would
join different leaves. They keep the per-filename key.

Three tiers are reported separately:

| Tier | Group key | Images |
|---|---|---:|
| reliable leaf-map | `class|MAP|<leaf>` | 6,676 |
| fallback, leaf identity known | `FAMILY|KEY|<base>` | 1,349 |
| fallback, per filename | `class|KEY|<suffix>` | 1,308 |

For the third tier, separation is at *filename-group* level and **physical-leaf
separation is not guaranteed**; no report claims otherwise. Exact and
near-duplicate detection is the mitigation, not a proof.

Within a base-grouped family, one physical leaf can appear under two labels. That
is recorded here rather than silently resolved.

### Known cross-class label conflicts

| Group | Images | Classes | Split |
|---|---|---|---|
| `GH_HL\|KEY\|170` | `healthy/883b7c13-…___GH_HL Leaf 170.1.JPG`, `Late_blight/d674cbf6-…___GH_HL Leaf 170.JPG` | healthy, Late_blight | train |
| `GH_HL\|KEY\|173` | `healthy/1479f22a-…___GH_HL Leaf 173.5.JPG`, `Late_blight/cb3bd866-…___GH_HL Leaf 173.2.JPG` | healthy, Late_blight | train |

Both images of each pair are **kept**; no label is changed and no file is removed.
Both groups are confined to **train** by an assertion in `build_splits.py`, so a
label conflict can never become evaluation evidence.

Identity evidence (read-only review, 2026-12-12): area-normalised leaf-shape IoU
**0.976** and **0.958** at 0° rotation — same-leaf calibration is 0.933–0.976,
different-leaf 0.813–0.883 — plus a matching basal leaflet in all four images and
a matching dried apex blemish in the 173 pair. Neither late-blight capture carries
measurable brown necrotic tissue, so the label difference is not explained by any
visible symptom and cannot be resolved from the images. Resolving it needs the
source collection, not statistics. Both groups are therefore documented, not
adjudicated.

## 5. Reproducible pipeline

Run from `ai-service/` with the project virtualenv:

```powershell
.\venv\Scripts\python.exe tools\fetch_dataset.py --all          # G1 download + verify
.\venv\Scripts\python.exe tools\fetch_dataset.py --self-test-timeout  # deadline proof, offline
.\venv\Scripts\python.exe tools\audit_dataset.py                # G2 QC + duplicates
.\venv\Scripts\python.exe tools\build_splits.py                 # G4 deterministic splits
.\venv\Scripts\python.exe tools\build_processed.py              # G5 224x224 PNG cache
```

Order matters: **download → audit/dedupe → (human near-duplicate review) → splits → processed cache.**

Every step is idempotent and re-runnable; nothing depends on timestamps or RNG.

### Download guarantees (G1)

- max **6** concurrent workers, max **3** attempts per file;
- **one 90 s total deadline per file**, covering connect, body, retries and backoff;
  each blocking read sets its socket timeout to at most the remaining budget;
- exponential backoff (2 s, 4 s) for timeouts, connection resets, 429 and 5xx; 404 is not retried;
- `.part` file → decode + SHA-256 → `os.replace()`; a partial file never takes the final name;
- resume recomputes SHA-256 and refetches on any mismatch, short read or decode failure —
  an unverified file is never accepted;
- every attempt outcome is appended to `manifests/downloads.jsonl`; failures are
  summarised in `logs/download_failures.csv`.

### Duplicate policy (G2)

| Tier | Rule | Action |
|---|---|---|
| Exact, same class | identical SHA-256 | duplicate auto-rejected, lexicographically first path kept as representative |
| Exact, different classes | identical SHA-256 | **not auto-resolved**; flagged in `conflicting_duplicates.csv` for manual review, excluded from splits until decided |
| Near | 64-bit dHash, Hamming ≤ 6 | never auto-removed; grouped into connected clusters in `near_duplicates.csv`; pending clusters are fully retained |

`manifests/decisions/near_duplicate_decisions.csv` holds one row per candidate
with a `decision` of `pending` / `keep` / `remove`. A cluster is only acted on
when **no** member is pending and **at least one** member is kept; otherwise the
cluster is left intact and reported as invalid.

### Splits (G4)

```
bucket = int.from_bytes(sha256(group)[:4], "little") % 100
train < 70 <= val < 85 <= test
```

Per-group assignment (never per-image), so a leaf cannot straddle two splits.
`build_splits.py` refuses to write output unless these hold:

- `train + val + test == final_retained`
- group overlap for every pair of splits is `0`
- SHA-256 overlap for every pair of splits is `0`
- all six classes appear in all three splits
- no split is empty
- no cross-class group appears outside `train`

### Processed cache (G5)

PNG, `224×224`, RGB, produced with the same transform as the frozen Phase 3
pipeline (`convert("RGB")` → `resize(..., BILINEAR)`), named `sha256[:16].png`.
PNG was chosen over JPEG q88 because it is bit-exact to the preprocessing
contract: measured on 72 real pilot images, PNG was 72/72 bit-identical while
JPEG q88 had a mean absolute error of 2.64 (max 42, PSNR 37.4 dB), at a 5.24×
storage cost. Rebuilds are therefore byte-identical and no second lossy
generation is introduced.

Augmentation is **not** part of this cache. It happens in memory, in the Phase 5
`tf.data` pipeline, on the train split only.

## 6. Layout

```
dataset/
  raw/plantvillage_color/<class>/<file>.JPG   immutable, bytes exactly as received
  processed/tomato_224/<sha256[:16]>.png      224x224 RGB lossless cache
  manifests/
    source.json                               provenance + licensing record
    source_files/                             mirror metadata, verbatim
    downloads.jsonl                           append-only fetch log
    raw_downloads.csv                         one row per path, latest outcome
    raw.csv                                   QC + hash + group + duplicate status
    duplicates_exact.csv                      exact duplicates, representative + rejected
    conflicting_duplicates.csv                same hash, different class — manual review
    near_duplicates.csv                       dHash candidate pairs + cluster ids
    decisions/near_duplicate_decisions.csv    human review, defaults to pending
    audit.json                                reconciliation numbers
    split_summary.json                        split assertions + per-class counts
    processed.csv                             processed name ↔ source sha256 ↔ split
  splits/train.csv, val.csv, test.csv         deterministic split membership
  splits/split_report.md                      human-readable split report
  logs/                                       failure logs (git-ignored)
```

`raw/`, `processed/` and `logs/` are git-ignored; manifests, decisions and split
CSVs are the tracked records.

## 7. Count reconciliation

The audit report must always satisfy:

```
original_metadata_count
  = download_ok + download_failed
download_ok
  = final_retained + exact_duplicates_removed + near_duplicates_reviewed_removed
     + conflicting_label_pending
final_retained = train + val + test
distinct groups in raw.csv = train_groups + val_groups + test_groups
```

The final dataset size is **not** assumed to be 9,350 — 9,350 is the metadata
count, and the retained count is whatever survives verification and duplicate
review. See `manifests/audit.json` for the current numbers.

## 8. Known limitations

- PlantVillage images are lab-condition leaves. PlantVillage accuracy must not be
  presented as field accuracy; the prototype's own phone photos (in
  `dataset/healthy/`, `dataset/diseased/`) are the realistic check.
- dHash catches re-encodes, resizes and mild crops; it does not detect arbitrary
  edits or heavy crops.
- 28.5 % of the selected images have no reliable leaf-map entry. Of those, 1,349
  are grouped by leaf base within `GH_HL`, `GHLB2` and `GHLB2ES`; the remaining
  1,308 are separated by filename only, so whole-dataset physical-leaf separation
  cannot be claimed.
- Image rights remain unresolved; nothing here may be redistributed.


## 9. Dataset revision approval (project-internal)

**Approved for internal AgriScan development only.**

| Field | Value |
|---|---|
| Dataset | PlantVillage (color variant) |
| Repository | \mohanty/PlantVillage\ |
| Exact revision | \9e97599868962bd0079b8db4b7f1efa9185fa1e7\ |
| Approved for | Internal tomato leaf disease detection development and experimentation |
| Approval date | 2026-12-16 |
| Intended use | Internal training, validation, and testing of AgriScan's binary leaf classifier (\healthy\ / \diseased\) |
| Restriction | Raw images, processed images, and trained models must not be publicly redistributed until applicable licensing rights are clarified with the dataset authors (Hugging Face \mohanty/PlantVillage\ declares CC BY-SA 3.0, but the upstream repository contains no license file and rights are unverified). |

**Project-level approval** confirms the dataset revision for internal AgriScan use only. It does **not** constitute copyright or licensing permission. The underlying image rights remain unverified; see the licensing section (§2) for the existing restriction.

