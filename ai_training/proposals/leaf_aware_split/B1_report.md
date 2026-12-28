# Phase 5 Issue B1 — Leaf-Aware Split Proposal Final Report

**Status:** Proposal only — pending owner approval. No accepted artifact in
`ai_training/dataset/`, original image, label, or accepted split manifest was
modified or replaced. Phase 5 remains unaccepted and uncommitted.

**Branch / HEAD:** `backup/pre-flutter-development` / `8c1be84 docs: correct phase status and implementation documentation`.

## 1. Mapping Validation

- Source map pinned at `https://huggingface.co/datasets/mohanty/PlantVillage`,
  revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7`, file
  `leaf_grouping/leaf-map.json`.
- Local snapshot `leaf_map_snapshot.json`: 2,429,879 bytes, 40,328 entries,
  SHA-256 `3b4b253683c6911744959a3870a92509b1faa1ee34e9f8585e21d0fe6337a25b`.
  All keys are lowercase/trimmed; all values are non-empty lists of strings;
  suggestion-length distribution is 38,156 single, 2,152 double, 20 triple.
- Validated all 9,350 accepted manifest records against filenames, class
  directories, and metadata: unique filepaths 9,350; all files exist; 9,350
  decodable 256×256 RGB JPEGs; class directory and filename basename match for
  all; 9,336 unique SHA-256 values; 14 exact-duplicate groups (28 files), all
  same-class.
- Exact pinned source-loader logic applied to each `filename` and `class`
  (basename → remove `_final_masked` → suffix after `___` → split before
  `copy` → strip extension/whitespace → lowercase lookup; single suggestion
  accepted; multi-suggestion picks the suggestion containing the archive class
  token; otherwise unresolved `fallback_<image_identifier>`).
- Results: 6,997 mapped (74.83%) and 2,353 unresolved (25.17%). Mapping modes:
  6,676 single, 321 multi-suggestion class match, 0 multi-suggestion no class
  match, 2,353 missing. 1,750 distinct mapped leaf IDs, group sizes 3 images
  (3 IDs) and 4 images (1,747 IDs); 0 mapped leaf IDs span classes; 0
  class-prefix mismatches; 0 empty identifiers.

| Class | Images | Mapped | Unresolved |
|---|---:|---:|---:|
| Bacterial_spot | 2,127 | 2,127 | 0 |
| Early_blight | 1,000 | 999 | 1 |
| Late_blight | 1,909 | 920 | 989 |
| Leaf_Mold | 952 | 952 | 0 |
| Septoria_leaf_spot | 1,771 | 1,000 | 771 |
| healthy | 1,591 | 999 | 592 |
| **Total** | **9,350** | **6,997** | **2,353** |

## 2. Verified Leaf Groups Crossing Current Splits

- 1,320 of 1,750 verified source-map leaf groups cross the accepted seed-42
  split, covering 5,278 images; 430 verified leaf groups remain within one
  split.
- Per-group evidence is in `cross_split_verified_leaf_groups.json` (every
  group, current split files/counts, leaf ID, class, proposed split).
- Split combination counts:

| Current split combination | Leaf groups |
|---|---:|
| train+test | 480 |
| train+validation | 504 |
| train+validation+test | 323 |
| validation+test | 13 |
| **Total crossing** | **1,320** |

- This is source-filename metadata grouping, not independent visual
  verification of physical-leaf identity.

## 3. Proposed Strategy and Counts

**Strategy:** deterministic stratified group-aware split (seed 42). Atomic
groups: (a) images sharing a verified source leaf-map leaf ID; (b) unresolved
images sharing an exact SHA-256 hash; (c) unresolved singleton images.
Near-duplicate pairs and fallback IDs are not used to form biological groups.
Within each class, groups are ordered by `SHA-256("<seed>|<group_id>")`;
per-class 70/15/15 image targets are allocated by Hamilton largest remainder;
each group is assigned intact to the split with the largest remaining
image-count deficit (ties: train, validation, test).

Atomic groups: 4,089 total — 1,750 verified leaf groups (6,997 images),
14 unresolved exact-hash groups (28 images), 2,325 unresolved singletons
(2,325 images).

| Split | Current | Proposed | Proposed % | Delta |
|---|---:|---:|---:|---:|
| train | 6,546 | 6,545 | 70.00% | -1 |
| validation | 1,401 | 1,407 | 15.05% | +6 |
| test | 1,403 | 1,398 | 14.95% | -5 |
| **Total** | **9,350** | **9,350** | **100.00%** | **0** |

| Class | Split | Current | Proposed | Target |
|---|---|---:|---:|---:|
| Bacterial_spot | train | 1,519 | 1,487 | 1,489 |
| Bacterial_spot | validation | 296 | 320 | 319 |
| Bacterial_spot | test | 312 | 320 | 319 |
| Early_blight | train | 683 | 701 | 700 |
| Early_blight | validation | 160 | 151 | 150 |
| Early_blight | test | 157 | 148 | 150 |
| Late_blight | train | 1,330 | 1,336 | 1,336 |
| Late_blight | validation | 288 | 287 | 287 |
| Late_blight | test | 291 | 286 | 286 |
| Leaf_Mold | train | 664 | 664 | 666 |
| Leaf_Mold | validation | 141 | 144 | 143 |
| Leaf_Mold | test | 147 | 144 | 143 |
| Septoria_leaf_spot | train | 1,261 | 1,241 | 1,240 |
| Septoria_leaf_spot | validation | 260 | 267 | 266 |
| Septoria_leaf_spot | test | 250 | 263 | 265 |
| healthy | train | 1,089 | 1,116 | 1,114 |
| healthy | validation | 256 | 238 | 239 |
| healthy | test | 246 | 237 | 238 |

All six classes are preserved in all three splits. Deviation from per-class
targets: min -2, max +2, maximum absolute 2, sum of absolute deviations 20.
Accepted filepath strings (`data/raw/extracted\...` with backslashes) are
preserved exactly.

## 4. Group Integrity, Coverage, and Leakage Comparison

| Metric | Current seed-42 | Proposed |
|---|---:|---:|
| Verified leaf groups crossing splits | 1,320 | 0 |
| All atomic groups crossing splits | 1,320 | 0 |
| Images assigned exactly once | 9,350 | 9,350 |
| Missing / extra / duplicate assignments | 0 / 0 / 0 | 0 / 0 / 0 |
| Exact SHA-256 hashes crossing splits | 0 | 0 |
| Near-duplicate pairs crossing splits | 4,252 | 4,121 |
| Near-duplicate pairs same split | 4,670 | 4,801 |
| Near-duplicate same-class cross-split pairs | 3,038 | 2,943 |
| Near-duplicate cross-class cross-split pairs | 1,214 | 1,178 |
| Near-dup train↔validation pairs | 1,913 | 1,883 |
| Near-dup train↔test pairs | 1,898 | 1,866 |
| Near-dup validation↔test pairs | 441 | 372 |

- Near-duplicate total pairs unchanged at 8,922 (average-hash 8×8, threshold 3);
  cross-split pairs decreased by 131 (-3.08%).
- Exact-hash leakage was already zero under the accepted split (all 14 exact
  duplicate groups were intact) and remains zero under the proposal.
- Near-duplicate leakage is **not eliminated**: 4,121 cross-split near-duplicate
  pairs remain, including 2,943 same-class cross-split pairs. Near-duplicates
  were reported for comparison only and were not merged into groups.
- All 4,089 atomic groups are single-class and each lies entirely within one
  proposed split.

## 5. Unresolved and Ambiguous Images

- 2,353 images (25.17%) lack a reliable source-map leaf identity and remain
  explicitly identified as `biological_identity_status: unresolved` with
  `resolved_leaf_id: null` in `leaf_groups.json` (group bases
  `unresolved_exact_hash` or `unresolved_singleton`).
- Unresolved by class: Late_blight 989, Septoria_leaf_spot 771, healthy 592,
  Early_blight 1; Bacterial_spot 0, Leaf_Mold 0.
- Fallback IDs are traceability tags only, not biological leaf identities:
  2,339 distinct fallback IDs; 14 shared fallback IDs (all same class and same
  current split; each corresponds to one of the 14 exact-SHA duplicate groups).
- Unresolved images are grouped only by exact SHA-256: 14 two-image groups
  (28 images) plus 2,325 singleton groups; no distinct unresolved images were
  merged using fallback IDs.
- Ambiguous multi-suggestion lookup rows: 321 were mapped because each had
  exactly one suggestion matching the archive class token; 0 multi-suggestion
  lookups were unresolved for lack of a class match.
- Unresolved images were not reassigned biological identity; the proposal does
  not claim all biological leakage is eliminated.

## 6. Tests and Reproducibility

- Focused B1 tests:
  `python -X utf8 -m pytest -q ai_training/tests/test_leaf_aware_split.py`
  → **10 passed in 11.56s**.
- Full test suite: `python -X utf8 -m pytest -q`
  → **149 passed in 70.19s**.
- Focused coverage includes pinned snapshot/source validation, accepted-input
  hash preservation, mapping/class/metadata validation, exact loader rules,
  cross-split group identification, group integrity, exact-hash/unresolved
  handling, split coverage and backslash path preservation, six-class
  preservation and balance, exact/near-duplicate leakage recomputation, and
  deterministic byte-identical regeneration of all five generated proposal
  files.
- Regeneration command:
  `python -X utf8 ai_training/proposals/leaf_aware_split/propose_leaf_aware_split.py`
  (writes to the isolated proposal directory by default; refuses any output
  path inside `ai_training/dataset/`). Regenerated bytes matched stored
  artifacts exactly in tests.
- Post-test unchanged evidence: `data/raw/data.zip` SHA-256
  `fba30c6a7965e49be94b47a62f8aff6cfb1c35c27f475f22092b56db41745e84`;
  `manifest.json` `76c4ff28f243296f518e84c19114658f8863ff8a2de618f70263f1a0e4b5be94`;
  `split_manifest.json` `8271a17418134b8575d033f20b3be8017130f582b23f959dbcdaf3075a3c775e`;
  `near_duplicate_pairs.json` `e5d7083a08ed9293e0c36d0af166200d3562d2464a30277096f94fecc16bdff7`;
  extracted image count 9,350.

## 7. New Files and Full Git Status

New B1 files (all isolated except the focused test file):

- `ai_training/proposals/leaf_aware_split/propose_leaf_aware_split.py` (67,664 bytes)
- `ai_training/proposals/leaf_aware_split/leaf_map_snapshot.json` (2,429,879 bytes; SHA-256 `3b4b253683c6911744959a3870a92509b1faa1ee34e9f8585e21d0fe6337a25b`)
- `ai_training/proposals/leaf_aware_split/proposed_split_manifest.json` (981,395 bytes; SHA-256 `bc950e7f6c58b155b6b0f3087fe3aafcc0478d6dcd7444c41e7e72ed280bd9d8`)
- `ai_training/proposals/leaf_aware_split/leaf_groups.json` (3,301,826 bytes; SHA-256 `4f158bb7a8301b81b27c5b5f1c196b6afeafdd2895006b5acf34cf87b551ef0c`)
- `ai_training/proposals/leaf_aware_split/cross_split_verified_leaf_groups.json` (1,193,963 bytes; SHA-256 `1fb1d23366c1e9c0907d974c6b4a71e715f79422f51c4aba60d7debb215d401d`)
- `ai_training/proposals/leaf_aware_split/comparison_report.json` (30,201 bytes; SHA-256 `f3af1e0fec73fd4cffb0e1da39b839d98be82ce847c5258a80d607a0b0a999a0`)
- `ai_training/proposals/leaf_aware_split/comparison_report.md` (5,043 bytes; SHA-256 `ea851282f40dcf913bacf27805d6b5f65538f638a0b861abe6cbe4c69ebc636a`)
- `ai_training/proposals/leaf_aware_split/B1_report.md` (this report)
- `ai_training/tests/test_leaf_aware_split.py` (31,950 bytes)

Full `git status --short` after B1 work:

```text
 M README.md
 M backend/tests/test_config.py
 M data-and-model.md
 M development-roadmap.md
 M testing-and-acceptance.md
?? .gitignore
?? ai_training/
?? gitlog.txt
?? phase-5-dataset-preparation.md
?? verify_pairs_final.py
?? verify_phase5_audit.py
?? verify_phase5_final.py
```

The tracked modifications and pre-existing untracked/protected files
(`development-roadmap.md`, `gitlog.txt`, `.gitignore`,
`backend/tests/test_config.py`, docs, verification scripts) were not changed by
B1. No stage, commit, push, merge, reset, clean, or branch switch was
performed.

## 8. Owner Recommendation

Recommend **keeping the proposal isolated and not applying it yet**. The
proposal achieves its stated mechanical goal — zero verified leaf groups
crossing splits, all 4,089 groups intact, all six classes preserved, 9,350
images covered once, and exact/near-duplicate leakage measured — but it remains
a proposal with material limitations:

1. 2,353 images (25.17%) have no reliable source leaf-map identity and are
   unresolved; biological leakage from those images cannot be ruled out.
2. Near-duplicate leakage remains (4,121 cross-split pairs), and the source
   leaf-map identity is metadata-based rather than independently visually
   verified.
3. Prior documentation records that dataset licensing (CC BY-SA 3.0) and
   redistribution/ShareAlike/model-weight interpretation still require owner
   and legal review before any broader acceptance or distribution.

**Requested owner decision:** explicitly approve or reject this proposal. If
approved, authorize a separate follow-up to apply the split, rerun the full
preparation and validation pipeline, refresh the comparison/audit records, and
resolve the pending Phase 5 acceptance and licensing questions. Until then,
leave `ai_training/dataset/` and the accepted `split_manifest.json` untouched.
