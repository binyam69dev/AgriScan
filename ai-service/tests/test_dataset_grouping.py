"""Unit tests for the Phase 4 leaf-group key and the cross-class split guard.

Pure functions only: no dataset access, no manifests, no split files.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import build_splits  # noqa: E402
import dataset_common as dc  # noqa: E402

HEALTHY = "Tomato___healthy"
LATE = "Tomato___Late_blight"
BACTERIAL = "Tomato___Bacterial_spot"
EARLY = "Tomato___Early_blight"


def group(cls: str, suffix: str, leaf_map: dict[str, str] | None = None) -> str:
    repo_path = f"raw/color/{cls}/0000-0000___ {suffix}".replace("___ ", "___")
    return dc.group_key(cls, repo_path, leaf_map or {})


# --------------------------------------------------------------------------- #
# 1. leaf-map grouping is untouched
# --------------------------------------------------------------------------- #
def test_map_group_is_used_verbatim():
    leaf_map = {"gh_hl leaf 504.1": f"{HEALTHY}:::Leaf 504"}
    assert group(HEALTHY, "GH_HL Leaf 504.1.JPG", leaf_map) == f"{HEALTHY}|MAP|{HEALTHY}:::Leaf 504"


def test_map_entry_from_another_class_is_ignored():
    leaf_map = {"gh_hl leaf 504.1": "Blueberry___healthy:::Leaf 12"}
    assert group(HEALTHY, "GH_HL Leaf 504.1.JPG", leaf_map) == "GH_HL|KEY|504"


def test_map_group_wins_over_base_rule():
    leaf_map = {"ghlb2 leaf 124.3": f"{LATE}:::Leaf 900"}
    assert group(LATE, "GHLB2 Leaf 124.3.JPG", leaf_map) == f"{LATE}|MAP|{LATE}:::Leaf 900"


# --------------------------------------------------------------------------- #
# 2. eligible fallback families group by leaf base
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "cls, suffix, expected",
    [
        (HEALTHY, "GH_HL Leaf 504.1.JPG", "GH_HL|KEY|504"),
        (HEALTHY, "GH_HL Leaf 504.2.JPG", "GH_HL|KEY|504"),
        (HEALTHY, "GH_HL Leaf 204.JPG", "GH_HL|KEY|204"),
        (HEALTHY, "GH_HL Leaf 204.1.JPG", "GH_HL|KEY|204"),
        (LATE, "GHLB2 Leaf 124.3.JPG", "GHLB2|KEY|124"),
        (LATE, "GHLB2 Leaf 124.2.JPG", "GHLB2|KEY|124"),
        (LATE, "GHLB2 Leaf 145.4.JPG", "GHLB2|KEY|145"),
        (LATE, "GHLB2ES Leaf 63.JPG", "GHLB2ES|KEY|63"),
        (LATE, "GHLB2ES Leaf 63.1.JPG", "GHLB2ES|KEY|63"),
        (HEALTHY, "GH_HL Leaf 5 Day 3.JPG", "GH_HL|KEY|5"),
        (LATE, "GHLB2 Leaf 0124.JPG", "GHLB2|KEY|124"),
    ],
)
def test_eligible_family_groups_by_base(cls, suffix, expected):
    assert group(cls, suffix) == expected


def test_class_is_not_part_of_the_fallback_key():
    """One leaf, two labels: the pair must share a group so it cannot be split."""
    assert group(HEALTHY, "GH_HL Leaf 170.1.JPG") == "GH_HL|KEY|170"
    assert group(LATE, "GH_HL Leaf 170.JPG") == "GH_HL|KEY|170"
    assert group(HEALTHY, "GH_HL Leaf 173.5.JPG") == group(LATE, "GH_HL Leaf 173.2.JPG")


def test_families_do_not_collide():
    assert group(LATE, "GHLB2 Leaf 2.JPG") != group(LATE, "GHLB Leaf 2.JPG")


# --------------------------------------------------------------------------- #
# 3. deferred and unparsed names keep the old key
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "cls, suffix",
    [
        (LATE, "GHLB Leaf 2.1 Day 12.JPG"),
        (LATE, "GHLB_PS Leaf 35 Day 13.JPG"),
        (LATE, "GHLB_PS Leaf 35.1 Day 13.JPG"),
        (BACTERIAL, "UF.GRC_BS_Lab Leaf 123.JPG"),
        (BACTERIAL, "GCREC_Bact.Sp 3110.JPG"),
        (HEALTHY, "CG1.JPG"),
        (HEALTHY, "GH_HL Leaf 380.1JPG.JPG"),
        (HEALTHY, "2700323949_95aa2eaa01_o.JPG"),
    ],
)
def test_deferred_and_unparsed_names_keep_the_class_prefixed_key(cls, suffix):
    key = suffix.rsplit(".", 1)[0].split("___")[-1].lower()
    assert group(cls, suffix) == f"{cls}|KEY|{key}"


# --------------------------------------------------------------------------- #
# 4. deterministic bucket function
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "leaf_group, expected",
    [
        ("GH_HL|KEY|170", "train"),
        ("GH_HL|KEY|173", "train"),
        ("GH_HL|KEY|504", "val"),
        ("GHLB2|KEY|124", "test"),
        ("GHLB2ES|KEY|63", "train"),
    ],
)
def test_split_for_matches_the_documented_bucket_rule(leaf_group, expected):
    assert build_splits.split_for(leaf_group) == expected
    assert build_splits.split_for(leaf_group) == build_splits.split_for(leaf_group)


# --------------------------------------------------------------------------- #
# 5. cross-class guard
# --------------------------------------------------------------------------- #
def test_cross_class_groups_are_detected():
    rows = [
        {"group": "GH_HL|KEY|170", "cls": HEALTHY},
        {"group": "GH_HL|KEY|170", "cls": LATE},
        {"group": "GH_HL|KEY|204", "cls": HEALTHY},
    ]
    assert build_splits.cross_class_groups(rows) == {"GH_HL|KEY|170": [LATE, HEALTHY]}


def test_cross_class_groups_absent_when_single_class():
    rows = [{"group": "g1", "cls": HEALTHY}, {"group": "g2", "cls": LATE}]
    assert build_splits.cross_class_groups(rows) == {}


def test_guard_accepts_the_two_known_conflicts_in_train():
    rows = [
        {"group": "GH_HL|KEY|170", "cls": HEALTHY},
        {"group": "GH_HL|KEY|170", "cls": LATE},
        {"group": "GH_HL|KEY|173", "cls": HEALTHY},
        {"group": "GH_HL|KEY|173", "cls": LATE},
    ]
    assert build_splits.cross_class_violations(rows) == {}


def test_guard_flags_a_cross_class_group_outside_train(monkeypatch):
    rows = [
        {"group": "GH_HL|KEY|170", "cls": HEALTHY},
        {"group": "GH_HL|KEY|170", "cls": LATE},
    ]
    monkeypatch.setattr(build_splits, "split_for", lambda _group: "val")
    assert build_splits.cross_class_violations(rows) == {"GH_HL|KEY|170": "val"}
