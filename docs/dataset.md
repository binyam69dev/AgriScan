# AgriScan — Dataset Preparation (Phase 5)

**Canonical dataset documentation for development and AI team members**

**Repository:** `D:\PROJECTS\AgriScan`  
**Branch:** `backup/pre-flutter-development`  
**HEAD at consolidation:** `2886bb42a6677846a6acb7ff99ac9512cf88c122`

---

## Status

**Implementation and preparation complete; B1 investigation complete (isolated proposal only); owner acceptance pending.**
The PlantVillage tomato leaf dataset has been extracted, validated, deduplicated, grouped, and split into training, validation, and test sets. The accepted Phase 5 artifacts remain stored under `ai_training/dataset/`, with source images under `data/raw/extracted/`. The completed B1 leaf-aware split investigation is stored separately under `ai_training/proposals/leaf_aware_split/` as a **proposal only**; it has not been applied to the accepted dataset or split and requires explicit owner approval before any adoption. Phase 5 remains unaccepted and uncommitted; see Sections 5, 7, 9, and 10 for the distinction between the accepted baseline, the isolated proposal, remaining limitations, and decisions.

---

## 1. Purpose

This document records the Phase 5 dataset preparation process, decisions, results, limitations, and acceptance criteria for the AgriScan tomato leaf disease classification project.

Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6. Real-model integration belongs to Phase 7.

The B1 leaf-aware split investigation and its isolated proposal are documented here and in `ai_training/proposals/leaf_aware_split/`. They do not change the accepted dataset preparation or split.

---

## 2. Dataset Source and Scope

### Approved Dataset Baseline

| Attribute | Value |
|---|---|
| Dataset | PlantVillage tomato leaf images |
| Source repository | `mohanty/PlantVillage` on Hugging Face |
| Source URL | https://huggingface.co/datasets/mohanty/PlantVillage |
| Approved revision | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| Archive | `data.zip` |
| Archive size | 2,184,723,441 bytes (~2.03 GB) |
| Archive SHA-256 | `fba30c6a7965e49be94b47a62f8aff6cfb1c35c27f475f22092b56db41745e84` |
| Archive checksum verification | Matches Hugging Face LFS `data.zip` SHA-256 OID at the pinned revision |
| Archive location | `data/raw/data.zip` |
| Extracted location | `data/raw/extracted/` |
| Declared license | CC BY-SA 3.0 (see §8) |

### Six Canonical Classes (Retained)

| Archive class name | Canonical class name | Image count |
|---|---|---|
| `Tomato___Bacterial_spot` | `Bacterial_spot` | 2,127 |
| `Tomato___Early_blight` | `Early_blight` | 1,000 |
| `Tomato___Late_blight` | `Late_blight` | 1,909 |
| `Tomato___Leaf_Mold` | `Leaf_Mold` | 952 |
| `Tomato___Septoria_leaf_spot` | `Septoria_leaf_spot` | 1,771 |
| `Tomato___healthy` | `healthy` | 1,591 |
| **Total** | | **9,350** |

### Excluded Classes

| Archive class name | Image count (color variant) | Reason |
|---|---|---|
| `Tomato___Target_Spot` | 1,404 | Outside six-class scope |
| `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | 5,357 | Outside six-class scope |
| `Tomato___Tomato_mosaic_virus` | 373 | Outside six-class scope |
| `Tomato___Spider_mites Two-spotted_spider_mite` | 1,676 | Outside six-class scope |
| **Total excluded tomato classes** | **8,810** | |
| Non-tomato crop classes (28 classes) | 36,145 color images (144,756 across all three variants) | Outside six-class scope |

The documented baseline of 9,350 images matches the actual archive count for the six tomato classes exactly.

---

## 3. Extraction and Inventory

### Extraction Location

`data/raw/extracted/`

### Extraction Method

The archive `data/raw/data.zip` was extracted using Python's `zipfile` module with path-safety checks to prevent path traversal. Only the color-variant files for the six approved tomato classes (9,350 images) were extracted into canonical class directories; other variants and classes were left in the archive. The original archive was preserved unchanged. No standalone extraction script is stored in the repository.

A read-only audit streamed the selected archive members and compared them with `data/raw/extracted/` and `manifest.json`: 9,350 of 9,350 selected color images matched by byte size and SHA-256, with 0 missing, 0 extra, 0 size mismatches, and 0 hash mismatches.

### Integrity Verification

All 9,350 extracted images were verified:

| Check | Result |
|---|---|
| Total images extracted | 9,350 |
| Decodable images | 9,350 |
| Corrupt/undecodable images | 0 |
| Image format | JPEG (100%) |
| Color mode | RGB (100%) |
| SHA-256 hashes computed | 9,350 |
| Unique SHA-256 hashes | 9,336 |

No corrupt images were found. All images decode successfully with Pillow.

---

## 4. Duplicate Detection and Grouping

### Exact Duplicates (SHA-256)

| Metric | Value |
|---|---|
| Duplicate groups | 14 |
| Extra duplicate copies | 14 |
| Cross-class duplicate groups | 0 |
| All duplicate groups are within-class | Yes |

14 images have exact SHA-256 duplicates within the same class. These 14 duplicate groups (28 files total, 14 extra copies) were identified and documented. No exact duplicates appear across different classes.

### Near Duplicates (Perceptual Hash)

| Metric | Value |
|---|---|
| Method | Average hash (8×8 grayscale) |
| Threshold | Hamming distance ≤ 3 |
| Total near-duplicate pairs | 8,922 |
| Same-class pairs | 6,338 |
| Cross-class pairs | 2,584 |

### Grouping Methodology

Groups were built using exact SHA-256 duplicate relationships only:

- Each unique SHA-256 hash that appears more than once forms a group containing all files with that hash.
- Each unique SHA-256 hash that appears once forms a single-member group.
- Total groups: 9,336 (14 multi-member groups + 9,322 single-member groups).

The accepted dataset grouping above is unchanged. The isolated B1 proposal in §5 uses a separate leaf-aware grouping for proposal analysis only and has not been applied.

### Limitations

- The local archive `data/raw/data.zip` contains only `raw/` image entries (163,034 entries including directories; 162,916 files; no metadata files) and therefore does **not** contain `leaf_grouping/leaf-map.json`. The source Hugging Face repository at the same pinned revision does provide `leaf_grouping/leaf-map.json` and original `splits/*.txt` files as separate sibling files, outside `data.zip` (see §9).
- Grouping for the current split is based on exact SHA-256 duplicate relationships only. Biological leaf identity was not used to create or modify groups or splits.
- Near-duplicate candidates (8,922 pairs, including 2,584 cross-class pairs) are **reported but not merged into groups**. Cross-class near-duplicates may represent genuinely different leaves that happen to look similar, or mislabeled data. Without verified leaf identity coverage, automatically merging near-duplicates across classes risks incorrect grouping.
- No `leaf_id` values were fabricated. Duplicate groups do not claim to represent biological leaves.

---

## 5. Dataset Split

The split currently stored in `ai_training/dataset/split_manifest.json` is the accepted baseline described in this section. It groups by exact SHA-256 duplicate relationships only. The isolated B1 leaf-aware proposal is described separately below and is **not applied**.

### Accepted Split Configuration (Applied Baseline)

| Attribute | Value |
|---|---|
| Split strategy | Group-based 70/15/15 |
| Random seed | 42 |
| Groups kept intact | Yes (exact-SHA-256 groups) |
| No hash crosses splits | Yes (verified) |
| No exact-hash group crosses splits | Yes (verified) |

### Accepted Split Results (Applied Baseline)

| Split | Image count | Percentage |
|---|---|---|
| Train | 6,546 | 70.0% |
| Validation | 1,401 | 15.0% |
| Test | 1,403 | 15.0% |
| **Total** | **9,350** | **100.0%** |

### Accepted Class Distribution by Split

| Class | Train | Validation | Test | Total |
|---|---|---|---|---|
| Bacterial_spot | 1,519 | 296 | 312 | 2,127 |
| Early_blight | 683 | 160 | 157 | 1,000 |
| Late_blight | 1,330 | 288 | 291 | 1,909 |
| Leaf_Mold | 664 | 141 | 147 | 952 |
| Septoria_leaf_spot | 1,261 | 260 | 250 | 1,771 |
| healthy | 1,089 | 256 | 246 | 1,591 |

### Reproducibility

Running the split again with the same seed (42) produces identical results. All group assignments, split memberships, and class distributions are reproducible.

- Targeted near-duplicate regeneration against the saved manifest and split manifest is byte-identical across controlled reruns (`near_duplicate_pairs.json` SHA-256 `e5d7083a08ed9293e0c36d0af166200d3562d2464a30277096f94fecc16bdff7`, `near_duplicate_report.json` SHA-256 `deea5700b1bcf4860c105be57deec10db20671010390b2cc001096cb847b4a09`).
- An isolated full preparation/grouping/split rerun was executed against the existing `data/raw/extracted/` inputs read-only with `PreparationConfig.output_dir` redirected to a new temporary directory. It generated all 13 artifacts with the same artifact names. Twelve artifacts were byte-identical to the accepted artifacts (including `manifest.json` `76c4ff28f243296f518e84c19114658f8863ff8a2de618f70263f1a0e4b5be94` and `split_manifest.json` `8271a17418134b8575d033f20b3be8017130f582b23f959dbcdaf3075a3c775e`); `provenance.json` was semantically identical except for the wall-clock `preparation_date` (`2026-12-25T18:00:56.065568+00:00` accepted versus `2026-12-25T18:18:53.418644+00:00` rerun). Pre/post checks confirmed that all accepted artifacts, `data/raw/data.zip`, and `data/raw/extracted/` were unchanged (9,350 extracted files; tree digest `a4885127680d35039af8c0c49b9d33a3fe2fb731b71294f8ae98492e5e8f2480`), and no lock or temporary leftovers remained in the rerun directory.
- The repository contains no standalone archive-extraction script. Consequently, archive-to-extracted extraction automation cannot be rerun from repository code; instead, a read-only audit verified that all 9,350 selected color images in `data/raw/data.zip` match the extracted files and `manifest.json` by size and SHA-256 (0 missing, 0 extra, 0 mismatches). The isolated rerun therefore establishes reproducibility of the preparation pipeline from the verified extracted inputs, not of an automated extraction step.

### Isolated B1 Leaf-Aware Split Proposal (Not Applied)

The B1 investigation is **completed**, but its output is a **proposal only**. It has not been applied to the accepted dataset or split. The accepted `ai_training/dataset/split_manifest.json` remains unchanged (SHA-256 `8271a17418134b8575d033f20b3be8017130f582b23f959dbcdaf3075a3c775e`).

- **Current accepted split:** 1,320 of 1,750 verified source-map leaf groups span more than one split, covering 5,278 images; 430 verified groups remain within one split.
- **Proposed split:** **zero verified mapped leaf groups span splits** (and zero atomic groups span splits). All 4,089 atomic groups remain intact within one split, all 9,350 images are assigned exactly once, all six classes are preserved in every split, and accepted filepath strings are preserved.
- **Strategy:** deterministic stratified group-aware split (seed 42). Atomic groups are 1,750 verified source-map leaf groups (6,997 images), 14 unresolved exact-hash groups (28 images), and 2,325 unresolved singleton groups. Within each class, groups are ordered by `SHA-256("<seed>|<group_id>")`; per-class 70/15/15 targets use Hamilton largest remainder and each group is assigned to the split with the largest remaining deficit. Near-duplicates and fallback IDs are not used to invent biological identity or merge distinct unresolved images.
- **Proposed split counts:** train 6,545 (70.00%), validation 1,407 (15.05%), test 1,398 (14.95%); total 9,350. Proposed class counts (train / validation / test): Bacterial_spot 1,487 / 320 / 320; Early_blight 701 / 151 / 148; Late_blight 1,336 / 287 / 286; Leaf_Mold 664 / 144 / 144; Septoria_leaf_spot 1,241 / 267 / 263; healthy 1,116 / 238 / 237.
- **Remaining biological limitation:** 2,353 images (25.17%) remain biologically unresolved because the source map does not reliably map them; they are explicitly marked unresolved (`resolved_leaf_id: null`) and are grouped only by exact SHA-256 or as singletons. Fallback IDs are retained for traceability only and are never treated as biological leaf IDs. The proposal therefore does **not** claim all biological leakage is eliminated.
- **Leakage comparison:** near-duplicate cross-split pairs are reduced from 4,252 to 4,121 (-131, -3.08%), but near-duplicate leakage remains (4,121 cross-split pairs, including 2,943 same-class pairs). Exact SHA-256 leakage is zero in both the accepted split and the proposal. Near-duplicates were not merged into proposal groups.
- **Proposal and report paths:** all B1 outputs live under `ai_training/proposals/leaf_aware_split/`, including `proposed_split_manifest.json`, `comparison_report.md`, `comparison_report.json`, `B1_report.md`, `leaf_groups.json`, `cross_split_verified_leaf_groups.json`, `leaf_map_snapshot.json`, and `propose_leaf_aware_split.py`. Focused tests are at `ai_training/tests/test_leaf_aware_split.py`.
- **Verification:** B1 focused tests: **10 passed**; full test suite: **149 passed**. Proposal regeneration is deterministic and matches stored proposal artifacts.
- **Status:** the proposal is not approved or applied. **Owner approval is required before applying the proposal** to the accepted dataset or split. Doing so would require a separate authorized follow-up to apply the split, rerun preparation and validation, and refresh records. Licensing and redistribution decisions in §8 remain pending owner/legal review and are not changed by this proposal.

---

## 6. Exact-Hash Leakage Verification

| Check | Result |
|---|---|
| No SHA-256 hash in multiple splits | Verified |
| No exact-SHA-256 group in multiple splits | Verified |
| Train/validation overlap | 0 hashes |
| Train/test overlap | 0 hashes |
| Validation/test overlap | 0 hashes |
| Exact-hash leakage-free | **Yes** |

This verification covers exact-SHA-256 duplicate groups only. Section 9 records separate source leaf-map evidence of 1,320 mapped leaf IDs whose images span more than one split. The accepted split also has 4,252 cross-split near-duplicate pairs (perceptual hash, reported but not grouped); the isolated B1 proposal reduces this to 4,121 pairs, but near-duplicate leakage remains. Neither finding changes the exact-hash verification above.

---

## 7. Artifacts Generated

All artifacts are stored under `ai_training/dataset/`:

| File | Description |
|---|---|
| `manifest.json` | Full dataset manifest with all image records |
| `class_counts.json` | Class counts |
| `group_counts.json` | Group counts and size distribution |
| `integrity_report.json` | Image integrity and decoding results |
| `sha256_manifest.json` | SHA-256 hashes for all images |
| `duplicate_report.json` | Exact duplicate groups |
| `near_duplicate_pairs.json` | Full persisted near-duplicate pair records (8,922) |
| `near_duplicate_report.json` | Summary report derived strictly from the pair records |
| `exclusion_report.json` | Excluded classes and reasons |
| `split_manifest.json` | Train/validation/test split |
| `leakage_report.json` | Exact-hash leakage verification results |
| `reproducibility_report.json` | Reproducibility verification |
| `provenance.json` | Dataset provenance, revision, license, attribution |

Source images remain under `data/raw/extracted/` and are tracked by filepath in all manifests. The original archive `data/raw/data.zip` is preserved unchanged.

### Isolated B1 Proposal Artifacts (Not Accepted Dataset Artifacts)

The completed B1 investigation adds a separate, isolated proposal bundle under `ai_training/proposals/leaf_aware_split/`. These files are proposal and report artifacts only; they are **not** inputs to, or replacements for, the accepted dataset artifacts listed above.

| File | Description |
|---|---|
| `proposed_split_manifest.json` | Proposed seed-42 leaf-aware split manifest (not applied; SHA-256 `bc950e7f6c58b155b6b0f3087fe3aafcc0478d6dcd7444c41e7e72ed280bd9d8`) |
| `comparison_report.md` / `comparison_report.json` | Current-vs-proposed split counts, group integrity, coverage, and leakage comparison |
| `leaf_groups.json` | 4,089 proposal atomic groups with current/proposed split membership and explicit unresolved status |
| `cross_split_verified_leaf_groups.json` | Details for all 1,320 verified leaf groups crossing the accepted split |
| `leaf_map_snapshot.json` | Pinned source leaf-map snapshot used by the proposal |
| `propose_leaf_aware_split.py` | Deterministic proposal generator; refuses output paths inside `ai_training/dataset/` |
| `B1_report.md` | Final B1 investigation and owner-decision report |

Focused B1 tests are at `ai_training/tests/test_leaf_aware_split.py` (outside the proposal directory). No accepted dataset artifact is modified by these files.

---

## 8. Licensing and Attribution

| Attribute | Value |
|---|---|
| Declared license | CC BY-SA 3.0 |
| License canonical URL | https://creativecommons.org/licenses/by-sa/3.0/ |
| Attribution | Hughes, David P., Salathé, Marcel, and Mohanty, Sharada P. PlantVillage Dataset. Digital Epidemiology Lab, EPFL. |
| Citation | Mohanty, S. P., Hughes, D. P., & Salathé, M. (2016). Using deep learning for image-based plant disease detection. *Frontiers in Plant Science*, 7, 1419. https://doi.org/10.3389/fpls.2016.01419 |
| Source | https://huggingface.co/datasets/mohanty/PlantVillage |
| Revision | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |

### Verified License Terms (CC BY-SA 3.0)

Verified against the Creative Commons Attribution-ShareAlike 3.0 Unported legal code (`legalcode.en`) and deed, the Hugging Face source metadata and `README.md` at the pinned revision, and `plant_village.py`:

- The Hugging Face dataset API metadata carries `license:cc-by-sa-3.0`; the repository `README.md` front matter declares `license: cc-by-sa-3.0`; and `plant_village.py` declares `_LICENSE = "CC BY-SA 3.0"` with the cautionary comment `"Assuming generic open license, verify if possible"`.
- The CC BY-SA 3.0 grant permits copying, distribution, and public performance of the Work, and creation and distribution of Adaptations, including for commercial purposes, subject to the restrictions in Section 4 of the legal code.
- **License and notice obligations (Section 4(a)):** include a copy of, or URI for, the license with distributed copies; do not impose additional terms or technological measures that restrict recipients' license rights; do not sublicense; and keep intact copyright, license, and warranty notices.
- **Attribution (Section 4(c)):** credit the Original Author or designated Attribution Parties, give the title if supplied, provide the source URI if reasonably practicable, and for an Adaptation include a credit identifying use of the Work. Do not imply endorsement by the licensor or original author.
- **ShareAlike (Section 4(b)):** distribute an Adaptation only under CC BY-SA 3.0, a later version with the same license elements, a Creative Commons jurisdiction license with the same license elements, or a Creative Commons Compatible License, and comply with the applicable license copy/URI and intact-notice requirements. Section 4(a) applies to the Work as incorporated in a Collection, but does not require the Collection apart from the Work itself to be made subject to the terms of this License.
- The original GitHub repository (`spMohanty/PlantVillage-Dataset`) currently reports no license in GitHub API metadata and its README does not state a license. Some secondary copies cite CC0 1.0; those claims do not automatically establish the license of the approved Hugging Face source.

### Redistribution and Model Licensing Status

- **Prepared dataset subsets:** The CC BY-SA 3.0 terms above are confirmed. Whether AgriScan's filtered, renamed, grouped, or split prepared subset is an Adaptation subject to ShareAlike, or a Collection in which the images remain under CC BY-SA 3.0, is a legal interpretation question requiring owner/legal review. No redistribution of raw or prepared images is approved by this document.
- **Trained model weights:** Whether trained model weights are an Adaptation, derivative, or Collection subject to dataset license obligations is unresolved legal interpretation. Trained weights must not be publicly redistributed without explicit owner approval and legal review.
- **Separate tracks:** Dataset licensing, trained-model licensing, and AgriScan application/source-code licensing should be reviewed and documented separately; no license file or model-weight license decision is established in this Phase 5 record.
- Keep attribution, source URL, pinned revision, modifications, and license notices with any future approved distribution. This document does not constitute legal advice.
- **B1 proposal status:** The isolated B1 proposal, comparison reports, and tests do not change any licensing or redistribution decision. Dataset licensing, prepared-subset ShareAlike interpretation, and trained-model-weight licensing remain pending owner/legal review; no redistribution is approved.

---

## 9. Limitations

### Leaf identity metadata

The local `data.zip` archive contains 163,034 entries (162,916 files) under `raw/` and no metadata files. The pinned source Hugging Face repository separately provides `leaf_grouping/leaf-map.json` (2,429,879 bytes; 40,328 entries) and `splits/*.txt` as sibling files outside `data.zip`.

### Exact loader mapping

The source `plant_village.py` derives the lookup key from the filename by removing `_final_masked`, taking the suffix after `___` if present, splitting at `copy`, stripping `.jpg`/`.JPG`/`.png`/`.PNG`, trimming whitespace, and lowercasing. It accepts a single map suggestion; for multiple suggestions it selects the first suggestion containing the archive class name; otherwise it assigns `fallback_<image_identifier>`. The source `README.md` describes `leaf_id` as the unique identifier for the physical leaf and warns that separating images of the same leaf across splits causes leakage.

### Coverage and reliability

Applying that exact loader logic read-only to the 9,350 prepared images mapped **6,997 images (74.8%)** to **1,750 distinct source leaf IDs** (6,676 single-suggestion matches plus 321 two-suggestion matches each having exactly one class match; 0 class-prefix mismatches). **2,353 images (25.2%)** are unresolved fallback identifiers: Early_blight 1, Late_blight 989, Septoria_leaf_spot 771, healthy 592. All 1,750 mapped leaf IDs contain 3 or 4 images (1,747 with 4, 3 with 3) and none span multiple classes. These are source-map filename matches, not independently verified physical leaf identity; the map is incomplete and heuristic. The B1 proposal keeps these 2,353 images explicitly unresolved and does not assign them biological identity.

### Source-map cross-split identity evidence

Of the 1,750 mapped leaf IDs, **1,320 leaf IDs spanning 5,278 images** have members in more than one current split: train+validation 504 IDs, train+test 480, validation+test 13, and all three splits 323. The remaining 430 mapped IDs stay within one split. This is potential biological-leaf leakage under the published source mapping, distinct from visual near-duplicate similarity. It does not alter the zero exact-SHA-256 leakage result. The accepted split was not changed by this mapping; the isolated B1 proposal groups by these mapped leaf IDs and has zero verified mapped leaf groups crossing proposed splits, but it remains un-applied and does not resolve the 2,353 unresolved images.

### Fallback images

The 2,353 unresolved images produce 2,339 distinct fallback IDs; 14 fallback IDs are shared by two images each, all within the same class and split. Those 14 shared fallback IDs correspond to the 14 exact-SHA-256 duplicate groups, and 0 fallback groups cross splits. The B1 proposal groups unresolved images only by exact SHA-256 (14 pairs) or as singletons (2,325 groups); fallback IDs are not used as biological identity.

### The published `color_train.txt` / `color_test.txt` leaf-grouped splits cover all 9,350 prepared images (7,485 / 1,865). Adopting them or re-splitting by source leaf ID would change the accepted seed-42 split and requires owner approval; no such change was made. B1 prepared an isolated leaf-aware re-split proposal but did not apply it.

### Near-duplicate candidates (8,922 pairs, including 2,584 cross-class pairs) are reported but not automatically merged into groups. The isolated B1 proposal reduces cross-split near-duplicate pairs from 4,252 to 4,121 but does not eliminate near-duplicate leakage (4,121 cross-split pairs remain, including 2,943 same-class pairs).

### Cross-class near-duplicates exist and may represent mislabeled data or genuinely different leaves that look similar.

### For the accepted split, group-based leakage prevention covers exact duplicate groups only. Biological-leaf leakage across splits cannot be ruled out with the accepted exact-duplicate grouping. The isolated B1 proposal keeps all 1,750 verified mapped leaf groups intact and achieves zero verified mapped cross-split groups in the proposal, but 2,353 images remain biologically unresolved and near-duplicate leakage remains. Applying the proposal requires explicit owner approval and a separate authorized follow-up; it is not approved or applied by this document.

### Phase 5 prepares the dataset for training; it does not perform training or model evaluation. Those belong to Phase 6.

---

## 10. Acceptance Criteria

| Criterion | Status |
|---|---|
| Dataset source and revision verified | ✅ |
| Six canonical classes retained | ✅ |
| Four prohibited classes excluded | ✅ |
| All 28 non-tomato classes excluded | ✅ |
| Image decoding verified for all images | ✅ (9,350/9,350) |
| SHA-256 hashes computed for all images | ✅ |
| Exact duplicates detected and reported | ✅ (14 groups) |
| Near-duplicates detected and reported | ✅ (8,922 pairs) |
| Accepted group-based 70/15/15 exact-hash split created | ✅ |
| No hash or exact-SHA-256 group crosses accepted split boundaries | ✅ |
| Split reproducibility verified | ✅ (seed 42; isolated rerun byte-identical) |
| Preparation/grouping/split pipeline reproducibility verified | ✅ Isolated rerun from extracted inputs: 12/13 artifacts byte-identical; `provenance.json` differs only in `preparation_date` |
| Archive-to-extracted extraction automation verified | ⚠️ No extraction script in repository; read-only audit confirms all 9,350 extracted files match archive and manifest by size/SHA-256 |
| Accepted artifacts generated | ✅ (13/13) |
| Licensing and attribution documented | ⚠️ Documented; redistribution/ShareAlike and model-weight obligations require owner/legal review |
| Biological leaf identity verified | ❌ Not fully verified for the accepted split: local archive lacks metadata; remote source map is incomplete/heuristic, 1,320 verified mapped leaf IDs span current splits, and 2,353 images remain unresolved; the B1 proposal is not applied |
| B1 leaf-aware split proposal prepared (isolated; not applied) | ⚠️ Proposal only: 0 verified mapped leaf groups cross proposed splits, all 9,350 images and six classes preserved; 2,353 images remain biologically unresolved and near-duplicate leakage remains (4,121 cross-split pairs); owner approval required before applying |

### 10.1 Exceptions to Acceptance Criteria (Owner-Approved)

The following acceptance criteria are not fully satisfied. Each exception is documented below with owner-approved justification and is not a waiver of the underlying requirement:

| Criterion | Exception | Owner-Approved Justification | Residual Obligation |
|---|---|---|---|
| Licensing and attribution documented (§10, row 14) | Internal-use-only project policy adopted (D-07). Redistribution/ShareAlike and model-weight obligations remain pending legal review. | Owner approved internal-use-only policy with required attribution (Hughes/Salathé/Mohanty, EPFL; source URL; pinned revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7`; CC BY-SA 3.0). No redistribution of raw images, prepared subsets, or trained weights without appropriate licensing clearance and owner approval. | Legal review remains pending. No redistribution of raw images, prepared subsets, or trained model weights approved. |
| Biological leaf identity verified (§10, row 15) | Owner accepts unresolved biological identity as documented limitation (D-05, D-06). 2,353 images (25.17%) remain biologically unresolved. | Owner explicitly accepts known biological-identity limitation. All flagged near-duplicate pairs (19 d0, 162 d1 same-class; 5 d0, 81 d1 cross-class) and label conflicts (GH_HL Leaf 170/173) are preserved without merging, relabeling, or deletion. RS_Erly.B 6341 retained as unresolved; conflicted-copy mapping not assigned. | External curator/source-owner review remains pending (D-05). External source-map confirmation remains pending (D-06). Acceptance does not establish biological identity verification. |
| B1 leaf-aware split proposal prepared (§10, row 16) | B1 remains proposal-only and unapplied (D-02). Accepted seed-42 split remains the official split. | Owner approved B1 as preferred proposed split only; B1 has NOT been applied to the accepted dataset or split. A separate application workflow and authorization are required before B1 adoption. | B1 application requires separate owner approval and authorized follow-up. |

Phase 5 preparation artifacts are ready for owner review. Phase 5 is accepted with documented limitations. The accepted seed-42 split remains the official split. B1 remains proposal-only and unapplied. Licensing/redistribution and model-weight decisions remain pending owner/legal review. Phase 6 (model training) and Phase 7 (model integration) remain planned and are not authorized by this document.

---

## 11. Consolidated Problem Register and Final Findings

This section consolidates all outstanding Phase 5 dataset preparation, split-leakage, near-duplicate, biological-identity, label/provenance, evaluation-policy, reproducibility, and documentation problems into one authoritative register. It is the basis for owner review and acceptance.

### 11.1 Problem Register

| ID | Problem | Evidence / affected artifact | Severity | Evaluation impact | Resolvable with existing evidence? | Required decision | Blocks acceptance? |
|---|---|---|---|---|---|---|---|
| P5-01 | 2,353 images lack verified biological leaf identities | `leaf_groups.json`, `comparison_report.json`, B1 report §1, §5: 6,997 mapped / 2,353 unresolved (Late_blight 989, Septoria_leaf_spot 771, healthy 592, Early_blight 1) | High | 25.17% of images; cannot claim leaf-aware leakage prevention | No — requires source-owner/curator metadata or explicit owner acceptance of limitation | Keep unresolved; owner disposition | Blocks biological leaf-identity acceptance criterion |
| P5-02 | Unverified filename-based grouping and potential biological leakage | Prior investigation: `.N` suffix + `Day N` crossing candidate clusters (174 clusters / 501 images / 227 eval images); filename semantics undocumented | High | Residual biological leakage concentrated in Late_blight/healthy | No — requires source metadata or curator review | Document as hypothesis; do not merge/split by filename | Limits biological claims; not a blocker to exact-hash artifact acceptance if disclosed |
| P5-03 | 1,320 verified mapped leaf groups cross the accepted seed-42 split | `cross_split_verified_leaf_groups.json`, B1 report §2: 1,320 groups / 5,278 images (train+test 480, train+validation 504, all three 323, val+test 13) | High | Accepted split is exact-hash-safe but not leaf-aware; potential biological leakage | No for root cause; yes for disclosure | Owner accepts documented limitation or approves B1 remediation | Blocks claim that accepted split is biologically leakage-controlled |
| P5-04 | B1 proposal remains unapproved and isolated | `proposed_split_manifest.json` (`proposal_only=true`, `status=proposed_pending_owner_approval`); `B1_report.md` | Medium governance / High if treated as active | B1 achieves zero mapped leaf-group crossings but still has unresolved identity and near-duplicate risk | N/A | Owner approves/rejects B1; separate application required | Blocks applying B1; not blocker to accepting baseline |
| P5-05 | B1 residual near-duplicate leakage: 4,121 cross-split pairs | `comparison_report.json`, B1 report §4: 4,121 cross-split = 2,943 same-class + 1,178 cross-class; 567 held-out images have same-class train link, 756 any-class | High | Full B1 evaluation overstates generalization | Quantifiable, not resolvable without data changes | Owner decision on evaluation controls; pairs not merged | Limits evaluation claims |
| P5-06 | Priority same-class distance-0 and distance-1 pairs: 19 + 162 | `near_duplicate_pairs.json` under B1: 19 d0 and 162 d1 cross-split same-class; 104 held-out images train-linked at d≤1 | High | Strongest candidate visual duplicates; may indicate source-map limitation or label/provenance issue | No (cause unresolved); review required | Curator/source-owner review; flag, do not merge or relabel | Limits full-split evaluation and label claims |
| P5-07 | Cross-class near-duplicates: 5 d0 and 81 d1 | Pair audit: 5 cross-class d0 (3 cross-split), 81 cross-class d1 (33 cross-split); cross-class total 2,584 | High/Medium | Could be lookalike leaves, hash collisions, or mislabeled data | No; review required | Curator/source-owner review; do not merge/relabel/delete silently | Limits label-quality claims |
| P5-08 | GH_HL Leaf 170 and Leaf 173 label conflicts | `GH_HL Leaf 170` (Late_blight train ↔ healthy train, d0) and `GH_HL Leaf 173` (Late_blight test ↔ healthy train, d2, shared filename base) | High | Cross-class train/test conflict candidate; label provenance risk | No; source/curator confirmation required | Flag for label/provenance review; no auto-correction | Blocks clean provenance for affected images |
| P5-09 | RS_Erly.B 6341 source-map mismatch | `leaf_map_snapshot.json`: exact key `rs_erly.b 6341` absent; conflict-copy key `"rs_erly.b 6341 (kelsee baranowski's conflicted copy 2015-10-06)"` maps to `Tomato:::Early_blight:::2.0`; one Early_blight image unresolved | Medium | One image lacks authoritative source-map lookup | No; source-map owner/curator confirmation required | Retain unresolved; do not auto-map | Limits complete identity accounting |
| P5-10 | Validation–test near-duplicate exposure | B1: 372 val–test pairs = 278 same-class + 94 cross-class; primary subset retains 8 same-class + 8 cross-class val–test pairs | Medium | Test independence from validation/model selection weakened | Quantifiable | Report pairs; companion test metrics excluding val–test-flagged images | Limits generalization claims |
| P5-11 | Primary evaluation protocol not approved or implemented | Prior proposal: mapped-only + same-class train near-dup-controlled primary subset: 1,718 images (873 val / 845 test); no implementation existed before this task | High governance | No approved evaluation protocol; proposed subset exhibits selection bias | Partially — implementation audited, not approved | Owner approval of policy and implementation | Blocks evaluation protocol adoption and Phase 6 evaluation |
| P5-12 | Primary subset selection bias and residual cross-class similarity | Primary subset excludes 723 unresolved + 364 mapped same-class train-linked images; retains 151 images with cross-class train links / 402 cross-class pairs | Medium | Headline primary metrics alone misrepresent performance | Documented; reporting design required | Mandatory companion reports; anti-hidden-exclusion rules | Limits claims; not blocker |
| P5-13 | Missing evaluation-subset tooling, exclusion records, mandatory reporting tests | No evaluation-subset/exclusion/reporting implementation before this task | Medium/High | Excluded images could be hidden; denominators inconsistent | Yes — audited tooling added (see §11.3) | Owner approval to keep/use tooling | Blocks evaluation protocol implementation |
| P5-14 | Licensing, ShareAlike, redistribution, model-weight obligations unresolved | `provenance.json`, §8: CC BY-SA 3.0 confirmed; prepared-subset ShareAlike vs Collection and trained-weight licensing unresolved | High legal | Public redistribution of images/model weights may create obligations | No | Owner/legal review | Blocks redistribution and final acceptance gate |
| P5-15 | Phase 5 acceptance status and criteria gaps | `phase-5-dataset-preparation.md` §10: biological identity ❌; licensing ⚠️; B1 not applied; evaluation policy not approved | High governance | Phase 5 cannot be declared accepted | Documentation now consolidated (§11) | Owner explicit acceptance decision | Blocks Phase 5 acceptance now |
| P5-16 | Phase 6 training authorization pending | Roadmap/testing docs: Phase 6 depends on Phase 5; no training code present | High gate | Training before acceptance violates phase boundaries | N/A | Owner separate authorization | Blocks Phase 6 start |

### 11.2 Problems Resolved in This Pass

- **Artifact integrity verified:** All accepted dataset artifacts, B1 proposal artifacts, and `data/raw/data.zip` SHA-256 hashes verified and match documented values. No accepted artifact, B1 artifact, image, label, archive, or user file was modified.
- **Accepted seed-42 split integrity verified:** 9,350 unique assignments, no overlap, sizes 6,546 train / 1,401 validation / 1,403 test; per-class distribution reconciles with manifest.
- **Exact-hash duplicate accounting verified:** 14 duplicate groups / 28 extra copies, all same-class, zero cross-split exact-hash leakage.
- **Near-duplicate pair artifact valid:** 8,922 unique unordered pairs, no self-pairs, deterministic ordering, class and split metadata consistent with manifest; `average_hash` 8×8 threshold 3.
- **Counts recalculated from underlying records, not manually adjusted:** Full B1 held-out exposure, primary strategy counts (1,718 = 873 val / 845 test), exclusion cascade (723 unresolved + 364 mapped same-class train-linked), per-class counts, validation/test denominators, and val–test pair exposure all independently recomputed and reconciled.
- **Existing test suite:** 149 passed (26.43s; verified in the prior technical resolution pass).
- **Evaluation audit tooling implemented (proposal-only):** `ai_training/evaluation/build_evaluation_audit.py`, `ai_training/evaluation/proposed_evaluation_policy.json`, and `ai_training/evaluation/proposed_evaluation_audit.json` produce deterministic, read-only derived audit artifacts from frozen accepted artifacts and the isolated B1 proposal. These write only to isolated evaluation paths and refuse to write into `ai_training/dataset/` or `ai_training/proposals/leaf_aware_split/`.
- **Documentation consolidated:** This Section 11 plus new Sections 12–16 record the problem register, decision gates, evaluation-policy status, and acceptance readiness.

### 11.3 Problems Reduced but Not Fully Resolved

- Biological identity remains unverified for 2,353 images; documentation now explicitly records the limitation and required decision rather than inventing identities.
- B1 residual near-duplicate leakage (4,121 cross-split pairs) remains; evaluation-control tooling quantifies it but does not remove it from the data.
- Priority same-class d0/d1 pairs (19 + 162) and cross-class pairs (5 d0 + 81 d1) are flagged for curator review; no merges, relabels, or deletions performed.
- GH_HL Leaf 170/173 and RS_Erly.B 6341 are documented as evidence-supported conflicts requiring source-owner/curator confirmation.
- Phase 5 accepted with documented limitations; readiness statement is in Section 14.

### 11.4 New Audit Artifacts Added (Evaluation Only)

| File | Purpose |
|---|---|
| `ai_training/evaluation/__init__.py` | Package exports |
| `ai_training/evaluation/build_evaluation_audit.py` | Builds proposal-only evaluation audit; read-only to accepted/B1 artifacts; refuses protected output paths |
| `ai_training/evaluation/proposed_evaluation_policy.json` | Frozen proposed evaluation policy and companion-report requirements; `approved: false` |
| `ai_training/evaluation/proposed_evaluation_audit.json` | Generated audit: source-hash verification, pair audit, priority/conflict sections, strategy denominators, exclusion cascade, held-out records |

---

## 12. Owner, Curator, and Legal Decision Register

| Decision ID | Decision required | Available evidence | Recommended disposition | Responsible reviewer | Approval status |
|---|---|---|---|---|---|
| D-01 | Accept Phase 5 baseline with documented limitations (exact-hash split, not biological-leaf-aware), or require B1 remediation | §11 register, §10 acceptance criteria | Accept with documented limitations; Phase 5 stays NOT READY until D-01–D-09 resolved | Project owner | Approved |
| D-02 | Approve, reject, or keep B1 isolated | `proposed_split_manifest.json`, `B1_report.md` | Approved as the preferred proposed split only; B1 has NOT been applied to the accepted dataset or split. A separate application workflow and authorization are required. | Project owner | Approved |
| D-03 | Approve, modify, or reject proposed evaluation policy | `proposed_evaluation_policy.json`, `proposed_evaluation_audit.json` | Approved: `mapped_same_class_d_le_3` as primary evaluation protocol (1,718 images: 873 val / 845 test). Requires all mandatory companion reports (full B1 held-out, unresolved-only sensitivity, high-risk d≤1 sensitivity, any-class conservative, validation–test exposure, exclusion waterfall, per-class denominators and confidence intervals, artifact-hash traceability). Anti-hidden-exclusion rules preserved. Primary subset never presented alone as complete test set. Residual cross-class links and validation–test exposure documented. Authorization covers evaluation reporting only; does not authorize training or model selection. | Project owner / research lead | Approved |
| D-04 | Authorize keeping evaluation-subset tooling/audit artifacts | §11.4 | Approved — audit/reporting use only: retain existing `ai_training/evaluation/` tooling and audit artifacts; permit use for reproducible audit and evaluation reporting. Do not authorize training or model-selection use. Do not expand or redesign the tooling. | Project owner | Approved |
| D-05 | Curator/source-owner review of priority pairs and label conflicts | P5-06 through P5-09 evidence | Approved as documented limitation: preserve all flagged near-duplicate pairs (19 d0, 162 d1 same-class; 5 d0, 81 d1 cross-class) and label conflicts (GH_HL Leaf 170/173). No merging, relabeling, or deletion. External curator/source-owner review remains pending. | Data curator / source owner | Approved as documented limitation; external review pending |
| D-06 | Confirm/reject conflicted-copy mapping for `RS_Erly.B 6341` | `leaf_map_snapshot.json`, conflict-copy key evidence | Approved: retain RS_Erly.B 6341 as unresolved (resolved_leaf_id: null, fallback_RS_Erly.B 6341). Do not assign the conflicted-copy mapping. External source-map owner/curator confirmation remains pending. | Source-map owner/curator | Approved as documented limitation; external confirmation pending |
| D-07 | Legal review: CC BY-SA 3.0 ShareAlike, prepared-subset redistribution, trained-weight licensing | §8, `provenance.json` | Approved: adopt internal-use-only project policy with required attribution (Hughes/Salathé/Mohanty, EPFL; source URL; pinned revision 9e97599868962bd0079b8db4b7f1efa9185fa1e7; CC BY-SA 3.0). No redistribution of raw images, prepared subsets, or trained weights without appropriate licensing clearance and owner approval. Legal review remains pending. | Project owner + legal | Approved internal-use-only policy; legal review pending |
| D-08 | Explicit acceptance of remaining limitations in acceptance record | §10, §11, §15 | Approved: Phase 5 accepted with documented limitations. Owner explicitly accepts known biological-identity, split-leakage, near-duplicate, label-conflict, and evaluation-selection limitations. Acceptance does not establish biological identity verification, external curator approval, source-map confirmation, or legal clearance. | Project owner | Approved — Phase 5 accepted with documented limitations |
| D-09 | Separate Phase 6 training authorization | Roadmap, testing-and-acceptance.md | **Completed** — Phase 6 controlled training run executed and committed as `2886bb42a6677846a6acb7ff99ac9512cf88c122`. Additional training requires separate explicit owner authorization. | Project owner | Completed |

---

## 13. Evaluation Policy Status

The primary evaluation protocol is **approved for evaluation reporting only**:

- **Name:** Source-map-verified, same-class near-duplicate-controlled evaluation subset.
- **Primary subset:** `mapped_same_class_d_le_3` = 1,718 images (873 validation / 845 test), all six classes represented, zero verified source-map leaf groups crossing B1 splits, zero retained same-class train–evaluation near-duplicate pairs at the frozen average-hash threshold ≤3.
- **Status:** Approved for evaluation reporting; `approved: true`; `authorized_for_training_or_model_selection: false`.
- **Authorization scope:** Evaluation reporting only. Does not authorize training or model selection.
- **Residual risks explicitly retained:** 151 primary-subset images still have cross-class train near-duplicate links (402 cross-class pairs); 8 same-class + 8 cross-class validation–test pairs retained; all six classes remain but with shifted class representation (selection bias).
- **Mandatory companion reports:** Full B1 held-out (2,805), unresolved-only sensitivity (723 full / 520 strict), high-risk d≤1 sensitivity (full 2,701 / mapped 2,028), any-class conservative (full 2,049 / mapped 1,567), validation–test exposure, exclusion waterfall, per-class denominators with confidence intervals, artifact-hash traceability.
- **Anti-hidden-exclusion rules:** Never report the primary subset as "the test set" without full-split companion metrics and exclusion counts; never label unresolved images as leaf-aware; never omit per-class counts/denominators; never treat cross-class near-duplicates as confirmed label errors or merge them as leaves; every excluded image gets a reproducible reason code.
- **Implementation:** Audited tooling added under `ai_training/evaluation/`; no accepted dataset artifact or B1 proposal file modified; no split applied; no policy selected for use.
- **Decision distinction:** D-03 approves the proposed evaluation protocol for reporting purposes. D-04 is a separate decision concerning authorization to retain or use the proposal-only evaluation tooling. Neither D-03 nor D-04 automatically authorizes implementation changes, tests, training, or model selection. D-09 remains the separate Phase 6 training authorization gate.

---

## 14. Final Acceptance Readiness Statement

**Phase 5 acceptance readiness: READY WITH DOCUMENTED LIMITATIONS.**

Phase 5 is accepted with documented limitations. The owner explicitly accepts the following known limitations:

1. Biological leaf identity verified for only 74.83% (6,997/9,350) of images; 2,353 unresolved (criterion P5-01, §10 status ❌ with owner-approved exception).
2. Accepted seed-42 split still has 1,320 verified mapped leaf groups crossing partitions covering 5,278 images (P5-03).
3. B1 remains proposal-only and unapplied; it does not eliminate unresolved identity or near-duplicate leakage (P5-04, P5-05).
4. Priority same-class d0/d1 pairs and cross-class label conflicts require curator/source-owner review (P5-06 through P5-09); external review remains pending.
5. Evaluation protocol approved for reporting only; evaluation-selection limitations retained with mandatory companion reports (P5-11, P5-13).
6. Licensing/ShareAlike/redistribution/model-weight obligations require owner/legal review (P5-14); internal-use-only policy adopted pending legal clearance.

Acceptance does not establish:

- Biological identity verification for the 2,353 unresolved images;
- External curator approval of flagged near-duplicate pairs and label conflicts;
- Source-map confirmation of the RS_Erly.B 6341 conflicted-copy mapping; or
- Legal clearance for redistribution of dataset subsets or trained model weights.

Phase 6 training remains unauthorized pending separate explicit owner authorization (D-09).

---

## 15. Phase 6 Training Authorization Statement

Phase 6 (model training and evaluation) is **not authorized** by this document or by Phase 5 completion alone. Separate explicit owner authorization is required, and only after:

- Phase 5 acceptance decision (D-01/D-08) with documented limitations, and
- Evaluation protocol approval (D-03) and split decision (D-02), and
- Legal/licensing disposition (D-07), and
- Explicit Phase 6 authorization (D-09).

**Phase 6 completion record:** The first controlled Phase 6 training run was authorized and executed under D-09, and committed as `2886bb42a6677846a6acb7ff99ac9512cf88c122`. No additional training runs are authorized without a separate explicit owner decision.

No model training was performed during this documentation task, and none should begin without that separate authorization.

---

## 16. Files Modified in This Pass

| File | Action | Reason |
|---|---|---|
| `docs/dataset.md` | Created | New universal dataset documentation consolidating `phase-5-dataset-preparation.md` |
| `phase-5-dataset-preparation.md` | Deleted | Superseded by `docs/dataset.md` |
| `README.md` | Modified | Phase 5 documentation link updated from `phase-5-dataset-preparation.md` to `docs/dataset.md` |
| `testing-and-acceptance.md` | Modified | Dataset documentation reference updated from `phase-5-dataset-preparation.md` to `docs/dataset.md` |
| `verify_phase5_audit.py` | Modified | Untracked file inventory reference updated from `phase-5-dataset-preparation.md` to `docs/dataset.md` |
| `verify_phase5_final.py` | Modified | Untracked file inventory reference updated from `phase-5-dataset-preparation.md` to `docs/dataset.md` |

No accepted dataset artifact under `ai_training/dataset/`, no B1 proposal artifact under `ai_training/proposals/leaf_aware_split/`, no image, label, archive, test, or pre-existing user-modified file was changed. No split was applied or regenerated. Phase 6 training was not started.

---
