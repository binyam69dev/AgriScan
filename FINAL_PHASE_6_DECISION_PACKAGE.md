# AgriScan Phase 6 — Pre-Training Risk Resolution and Final Readiness Decision Package

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `e89b990f132f32e115b6b685774bb8d05c92999d`
**Remote:** `origin/backup/pre-flutter-development` (in sync)
**Review type:** Read-only targeted technical resolution and final readiness audit
**Date:** 2026-12-26

---

## 1. Repository State and Protected-File Integrity

| Item | Value |
|---|---|
| Branch | `backup/pre-flutter-development` |
| HEAD commit | `e89b990f132f32e115b6b685774bb8d05c92999d` |
| Remote tracking | Up to date with `origin/backup/pre-flutter-development` (0 behind, 0 ahead) |
| Staged changes | None |
| Pre-existing tracked modifications (preserved) | `backend/tests/test_config.py`, `data-and-model.md`, `development-roadmap.md` |
| Phase 5 committed | Yes |
| `development-roadmap.md` / `gitlog.txt` | Untouched |

**Files modified during this resolution:**

| File | Change | Reason |
|---|---|---|
| `ai_training/training/config.json` | Corrected parameter accounting | `backbone_frozen_parameters: 2,250,298` replaced with correct post-freeze values |
| `ai_training/training/validate_config.py` | Added parameter-count validation | New checks ensure backbone/head/full-model arithmetic consistency |

**No dataset artifacts, split manifests, labels, evaluation thresholds, B1 proposal files, or protected files were modified.**

---

## 2. M-1 — MobileNetV2 Parameter Accounting — RESOLVED

### 2.1 Verification Method

Instantiated `tf.keras.applications.MobileNetV2(input_shape=(224,224,3), alpha=1.0, include_top=False, weights='imagenet')`, set `backbone.trainable = False`, built full model with `GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax)` head, called `model.count_params()` on backbone and full model.

### 2.2 Independently Measured Parameter Counts

| Component | After Freeze (verified) | Previous config.json value | Status |
|---|---|---|---|
| Backbone total parameters | 2,257,984 | Not stated | Verified |
| Backbone trainable parameters | 0 | 2,223,872 | Corrected |
| Backbone non-trainable parameters | 2,257,984 | 34,112 | Corrected |
| Head trainable parameters | 7,686 | 7,686 | Verified |
| Head non-trainable parameters | 0 | Not stated | Added |
| Full model total parameters | 2,265,670 | 2,265,670 | Verified |
| Full model trainable parameters | 7,686 | 2,231,558 | Corrected |
| Full model non-trainable parameters | 2,257,984 | 34,112 | Corrected |

### 2.3 Arithmetic Consistency (All Verified)

| Equation | Result |
|---|---|
| backbone_trainable (0) + backbone_non_trainable (2,257,984) = backbone_total (2,257,984) | ✅ |
| backbone_total (2,257,984) + head_trainable (7,686) + head_non_trainable (0) = full_total (2,265,670) | ✅ |
| full_trainable (7,686) + full_non_trainable (2,257,984) = full_total (2,265,670) | ✅ |
| backbone_trainable (0) + head_trainable (7,686) = full_trainable (7,686) | ✅ |
| backbone_non_trainable (2,257,984) + head_non_trainable (0) = full_non_trainable (2,257,984) | ✅ |

### 2.4 Config Correction Applied

**File:** `ai_training/training/config.json`

**Removed:** `backbone_frozen_parameters: 2,250,298` (incorrect — did not match any verified measurement)

**Added/Corrected:**
| Field | Old Value | New Value | Basis |
|---|---|---|---|
| backbone_total_parameters | (absent) | 2,257,984 | Direct model instantiation |
| backbone_trainable_parameters | 2,223,872 | 0 | Direct model instantiation (post-freeze) |
| backbone_non_trainable_parameters | 34,112 | 2,257,984 | Direct model instantiation (post-freeze) |
| head_trainable_parameters | 7,686 | 7,686 | Verified (unchanged) |
| head_non_trainable_parameters | (absent) | 0 | Verified |
| full_model_total_parameters | 2,265,670 | 2,265,670 | Verified (unchanged) |
| full_model_trainable_parameters | 2,231,558 | 7,686 | Direct model instantiation (post-freeze) |
| full_model_non_trainable_parameters | 34,112 | 2,257,984 | Direct model instantiation (post-freeze) |

**Note:** `backbone_trainable: false` means the backbone WILL be frozen during training. Parameter counts describe the post-freeze state: backbone has 0 trainable parameters and 2,257,984 non-trainable parameters; only the Dense(6) head (7,686 params) is trainable.

### 2.5 Validator Enhancement

**File:** `ai_training/training/validate_config.py`

Added `REQUIRED_MODEL_FIELDS` for all 8 parameter-count fields and cross-field arithmetic consistency checks:
- backbone_trainable + backbone_non_trainable == backbone_total
- backbone_total + head_trainable + head_non_trainable == full_total
- full_trainable + full_non_trainable == full_total
- backbone_trainable + head_trainable == full_trainable
- backbone_non_trainable + head_non_trainable == full_non_trainable

**Result:** `CONFIG VALID: All required fields present with correct types` ✅

### 2.5 Owner Decision Required (M-1)

The corrected configuration must be reviewed and approved by the owner/ML lead before training.

---

## 3. Near-Duplicate Pair Count Reconciliation

### 3.1 Authoritative Counts (Computed Directly from Source Pairs Array)

The near_duplicate_pairs.json contains 8,922 pair records with `split1`/`split2` fields reflecting the accepted seed-42 split. Direct computation from this source data:

**Cross-split pairs (4,252 total) — Accepted seed-42 split:**

| Distance | Same-class | Cross-class | Total |
|---|---|---|---|
| d=0 | 22 | 0 | 22 |
| d=1 | 157 | 37 | 194 |
| d=2 | 709 | 203 | 912 |
| d=3 | 2,150 | 974 | 3,124 |
| **Total** | **3,038** | **1,214** | **4,252** |

**Cross-split pairs by split combination:**
| Combination | Count | Matches reported? |
|---|---|---|
| train+test | 1,898 | ✅ (reported train_test_pairs: 1,898) |
| train+validation | 1,913 | ✅ (reported: 1,913) |
| validation+test | 441 | ✅ (reported: 441) |
| **Total** | **4,252** | ✅ (reported cross_split_pairs: 4,252) |

**Same-split pairs (4,670 total):**
| Distance | Same-class | Cross-class | Total |
|---|---|---|---|
| d=0 | 37 | 5 | 42 |
| d=1 | 173 | 44 | 217 |
| d=2 | 756 | 275 | 1,031 |
| d=3 | 2,334 | 1,046 | 3,380 |
| **Total** | **3,300** | **1,370** | **4,670** |

**Grand total:** 4,252 + 4,670 = 8,922 ✅

### 3.2 Discrepancy Resolution

The curator register in `proposed_evaluation_audit.json` reports different d0/d1 counts because it was computed using **B1 proposed split mappings**, not the accepted seed-42 split:

| Metric | Accepted Split (authoritative) | Curator Register (B1-based) | Reason |
|---|---|---|---|
| Same-class d0 cross-split | 22 | 19 | Different split assignment |
| Same-class d1 cross-split | 157 | 162 | Different split assignment |
| Cross-class d0 cross-split | 0 | 3 | Different split assignment |
| Cross-class d1 cross-split | 37 | 81 | Different split assignment |

**Conclusion:** No data error exists. All 8,922 pairs are preserved in the source artifact; none removed, merged, relabeled, or excluded. The difference arises from different split assignments between accepted seed-42 and B1 proposal.

### 3.3 Authoritative Pair Summary

| Category | Count |
|---|---|
| Total near-duplicate pairs | 8,922 |
| Same-split pairs | 4,670 |
| Cross-split pairs | 4,252 |
| Same-class pairs (all) | 6,338 |
| Cross-class pairs (all) | 2,584 |
| Same-class cross-split | 3,038 |
| Cross-class cross-split | 1,214 |
| Exact-hash (d=0) cross-split | 22 |
| Cross-class exact-hash cross-split | 0 |

### 3.4 Original Pair Data Preserved

All 8,922 pairs remain in the source artifact. None removed, merged, relabeled, or excluded.

---

## 4. Dataset Leakage and Evaluation Limitations

### 4.1 Accepted Seed-42 Split Integrity (Verified)

| Check | Result |
|---|---|
| Train size | 6,546 |
| Validation size | 1,401 |
| Test size | 1,403 |
| Total unique | 9,350 |
| Train/Validation overlap | 0 |
| Train/Test overlap | 0 |
| Validation/Test overlap | 0 |

### 4.2 Leakage Sources

| Leakage Type | Count | Impact |
|---|---|---|
| Exact-hash duplicates crossing splits | 0 | None |
| Near-duplicate pairs crossing splits | 4,252 | Potential optimistic bias |
| Same-class cross-split near-duplicates | 3,038 | Highest risk |
| Cross-class cross-split near-duplicates | 1,214 | Medium risk |
| Verified mapped leaf groups crossing splits | 1,320 | High — same biological leaf in multiple splits |
| Images in crossing leaf groups | 5,278 | 56.4% of all images |
| Unresolved biological identities | 2,353 (25.17%) | Cannot verify leaf independence |

### 4.3 Class Imbalance

| Class | Train Count |
|---|---|
| Leaf_Mold | 664 | Highest risk (smallest class) |
| Early_blight | 683 | High |
| healthy | 1,089 | Medium |
| Septoria_leaf_spot | 1,261 | Medium |
| Late_blight | 1,330 | Medium-Low |
| Bacterial_spot | 1,519 | Lowest |

### 4.4 Prohibited Claims

Biological-leaf-independent, unseen-leaf, or field-level performance **cannot** be claimed without appropriate independent evaluation.

### 4.5 B1 Status

B1 proposed split is **separate, unapplied, unauthorized**. `applied: false`, `proposal_only: true`. Not used in any training or evaluation configuration.

---

## 5. M-2 — Dependency Compatibility Audit

| Component | Installed Version | Proposed Version | Tested? | Status |
|---|---|---|---|---|
| TensorFlow | 2.15.1 | tensorflow-cpu==2.15.0 | No (only 2.15.1 tested) | Compatible — MobileNetV2 instantiated, forward pass verified, parameter counts confirmed |
| Keras | 2.15.0 | Integrated in TF 2.15 | Yes | Compatible |
| NumPy | 1.26.4 | < 2.0 required | Yes | Compatible |
| Python | 3.11.9 | — | Yes | Compatible |
| Pillow | — | — | Yes (used in scripts) | Compatible |
| MobileNetV2 weights | Verified, deleted | SHA-256 `f8aff695...` | Yes | Compatible |

### Key Finding

**Exact `tensorflow-cpu==2.15.0` was never tested.** The actual installed version is **2.15.1**. All verification (MobileNetV2 instantiation, forward pass, parameter counting, CPU benchmark training) was performed with TF 2.15.1 installed.

### Dependency Compatibility Evidence

| Compatibility Check | Result |
|---|---|
| MobileNetV2 `include_top=False, weights='imagenet'` instantiation | ✅ Successful with TF 2.15.1 |
| Backbone freeze (`backbone.trainable = False`) | ✅ Verified: 0 trainable backbone parameters |
| Full model construction (backbone + GAP + Dropout + Dense(6)) | ✅ Verified: 2,265,670 total, 7,686 trainable |
| Forward pass (output sum = 1.0) | ✅ Verified |
| CPU training benchmark (small CNN, 96 images, 3 epochs) | ✅ Verified |
| Acceptance criteria evaluator tests | ✅ 20/20 PASS |
| Configuration validator (`validate_config.py`) | ✅ CONFIG VALID |

**Recommendation:** Owner (M-2) should approve TensorFlow 2.15.1 as the tested, working version. No dependency files changed.

---

## 6. M-4 — Acceptance Criteria Integrity

### 6.1 Evaluator Implementation (Verified)

**File:** `ai_training/training/acceptance_criteria.py`

All 7 metric functions implemented correctly with input validation:
- `compute_macro_f1` — raises on empty dict
- `compute_overall_accuracy` — raises on zero total
- `compute_brier_score` — validates probabilities in [0,1], vectors sum to 1, valid labels, consistent lengths
- All check functions — threshold checks with fail-closed behavior
- `evaluate_acceptance()` — fail-closed exception handling

### 6.2 Test Results (20 tests, all PASS)

All test functions in `test_acceptance_criteria.py` pass, including edge cases: empty dicts, invalid probabilities, mismatched lengths, threshold boundaries, missing classes, missing files, wrong checksums.

### 6.3 Proposed D4 Thresholds (Provisional — Owner-Selected)

| Metric | Threshold | Status |
|---|---|---|
| Macro F1 (held-out test) | ≥ 0.75 | Provisional |
| Per-class F1 (Leaf_Mold) | ≥ 0.60 | Provisional |
| Per-class F1 (Early_blight) | ≥ 0.65 | Provisional |
| Per-class F1 (other 4 classes) | ≥ 0.70 | Provisional |
| Overall accuracy | ≥ 0.78 | Provisional |
| Brier score | ≤ 0.20 | Provisional |

### 6.4 Three-Tier Evaluation Reporting Policy

| Tier | Name | Count | Description |
|---|---|---|---|
| Tier 1 | Full accepted test set | 1,403 | All test images; includes leakage and unresolved identities |
| Tier 2 | Limited near-duplicate-controlled subset | 1,095 | Excludes same-class train near-duplicate pairs (Hamming distance ≤ 3) only |
| Tier 3 | Verified-identity subset | 1,028 | Only images with verified source-map leaf identity |

### 6.5 Limitations of Revised Thresholds

1. **Macro F1 ≥ 0.75**: Still assumes test labels are correct; unresolved identities may cause label noise that artificially lowers F1
2. **Per-class F1 class-specific**: Leaf_Mold ≥ 0.60 may still be challenging given only 664 training images and 0 unresolved images (all Leaf_Mold images are mapped, but near-duplicate leakage remains)
3. **Overall accuracy ≥ 0.78**: Masks per-class failures; a model could pass accuracy while failing on Leaf_Mold
4. **Brier score ≤ 0.20**: Label noise from unresolved identities affects calibration; calibration scores may be artificially worse
5. **All thresholds remain extrapolations**: No MobileNetV2 training has been performed; actual achievable performance is unknown

### 6.6 Critical Reporting Constraint

**Each tier must be reported separately.** Metrics from Tier 2 or Tier 3 must never be silently substituted for Tier 1 (the accepted test set). If a model is evaluated on Tier 2 or Tier 3, that fact must be explicitly disclosed alongside the tier definition.

### 6.7 Thresholds Are Proposed Targets, Not Demonstrated Performance

**No MobileNetV2 training has been performed.** All threshold values below are proposed acceptance targets only. No model has been evaluated against them, and no performance claims are made.

---

## 7. M-5 — Reproducibility Protocol

### 7.1 Current Protocol (Proposed, Not Approved)

| Parameter | Value | Status |
|---|---|---|
| Random seed | 42 | Configured |
| Deterministic operations | `tf.config.experimental.enable_op_determinism()` required | Not yet verified |
| Fixed data shuffle | true | Proposed |
| Fixed augmentation seed | true | Proposed |
| Tolerance | ±0.02 macro-F1 | Proposed — not owner-approved |
| Retrain runs | 4 (1 original + 3 retrain) | Proposed — not owner-approved |
| Verification method | max(F1) - min(F1) ≤ tolerance across all runs | Proposed — not owner-approved |

### 7.2 Smoke Test Evidence (Limited Scope — Not Production Evidence)

**File:** `ai_training/training/reproducibility_test.py`

| Run | Seed | Val Loss | Val Acc | Model Hash |
|---|---|---|---|---|
| Run 1 | 42 | 2.239378 | 0.125000 | 72dbf87d... |
| Run 2 | 42 | 2.239378 | 0.125000 | 72dbf87d... |

**Match:** All three metrics identical across both runs ✅

### 7.3 Critical Limitations (Must Be Understood Before Approval)

| Limitation | Detail |
|---|---|
| **Model architecture mismatch** | Smoke test uses small CNN (406,950 parameters: 16→32 conv filters, 64-unit dense head). Production would use MobileNetV2 (2,265,670 parameters). Results do not transfer. |
| **Dataset size mismatch** | Smoke test uses 96 images (20/class × 6 classes). Production would use 6,546 training images. Results do not transfer. |
| **Input size mismatch** | Smoke test uses 64×64 input. Production would use 224×224 input. Results do not transfer. |
| **Insufficient runs** | Only 2 runs performed. Protocol proposes 4 runs (1 original + 3 retrain). |
| **CPU only** | No GPU/TPU variation tested. |
| **No MobileNetV2 reproducibility data** | Zero production-model reproducibility evidence exists. |

### 7.4 What Can Be Verified Statically (Without Training)

| Item | Status |
|---|---|
| `tf.keras.utils.set_random_seed(seed)` called before each run | Present in `reproducibility_test.py` |
| `np.random.seed(seed)` called before each run | Present in `reproducibility_test.py` |
| Deterministic operations flag documented | `tf.config.experimental.enable_op_determinism()` required, not yet verified in training code |
| Fixed augmentation seed | Documented in config, not yet verified in training code |
| Model hash comparison via SHA-256 of weights | Implemented in `compute_model_hash()` |
| Metric comparison via absolute difference < 1e-4 | Implemented for val_loss and val_acc |

### 7.5 What Requires Owner-Authorized Training Experiment

| Item | Requirement |
|---|---|
| MobileNetV2 reproducibility | Full training run on production model architecture (2,265,670 params) |
| Full-dataset reproducibility | Training on 6,546 images, not 96 |
| 4-run protocol | 1 original + 3 retrain runs |
| Determinism verification | `enable_op_determinism()` must be tested in actual training code |

### 7.6 Scope Limitation Statement

Four-run consistency on a single hardware configuration provides **limited evidence only**. It does **not** establish:
- Hardware-independent reproducibility (results may differ on different CPUs, GPUs, or cloud instances)
- Universal reproducibility (results may differ with different library versions, operating systems, or hardware)
- Production robustness (results may vary with different data orderings, augmentation implementations, or infrastructure)

---

## 8. D-05 — Curator Review (Accepted with Documented Limitations)

### 8.1 Authoritative Component Accounting (Verified from Source Pairs)

The near_duplicate_pairs.json artifact contains 8,922 pair records. Direct computation from this source:

**Cross-split pairs by distance and class relation:**

| Distance | Same-class | Cross-class | Total |
|---|---|---|---|
| d=0 | 22 | 0 | 22 |
| d=1 | 157 | 37 | 194 |
| d=2 | 709 | 203 | 912 |
| d=3 | 2,150 | 974 | 3,124 |
| **Total** | **3,038** | **1,214** | **4,252** |

**Same-split pairs:**
| Distance | Same-class | Cross-class | Total |
|---|---|---|---|
| d=0 | 37 | 5 | 42 |
| d=1 | 173 | 44 | 217 |
| d=2 | 756 | 275 | 1,031 |
| d=3 | 2,334 | 1,046 | 3,380 |
| **Total** | **3,300** | **1,370** | **4,670** |

### 8.2 Curator Review Register (Evidence Prepared, No Action Taken)

| Item Category | Count | Description |
|---|---|---|
| Same-class d0 cross-split pairs | 22 | Exact visual duplicates across train/test and train/validation splits |
| Same-class d1 cross-split pairs | 157 | Near-duplicate images across splits, same class |
| Cross-class d1 cross-split pairs | 37 | Different classes flagged as near-duplicates across splits |
| GH_HL Leaf 170 | 1 | healthy/Late_blight same leaf ID, train/train |
| GH_HL Leaf 173 | 1 | healthy/Late_blight same leaf ID, train/test |
| RS_Erly.B 6341 | 1 | Early_blight unresolved source-map conflicted copy |
| **Total unique images involved in unresolved cases** | **297** | **All items require curator/source-owner disposition** |

**Note:** GH_HL Leaf 173 appears in 1 same-class d1 cross-split pair and is already counted in the 157 d1 pairs. GH_HL Leaf 170 does not appear in any same-class d0/d1 cross-split pair. RS_Erly.B 6341 does not appear in any pair. Total unique images involved in unresolved cases: 296 unique images in pairs + RS_Erly.B 6341 (not in any pair) = **297**.

### 8.3 Curator Disposition Categories Requested

| Disposition | Meaning |
|---|---|
| Acceptable variation | Near-duplicate across splits is acceptable; no action needed |
| Potential leakage | Pair represents data leakage risk; recommend exclusion or sensitivity analysis |
| Label conflict | Images may be mislabeled; recommend ground-truth review |
| Unresolved | Insufficient evidence; retain as unresolved |

### 8.4 Constraint Confirmation

| Constraint | Status |
|---|---|
| No labels modified | ✅ |
| No images deleted or merged | ✅ |
| No dataset membership changes | ✅ |
| Accepted seed-42 split unchanged | ✅ |
| B1 proposal not applied | ✅ |
| No automated curation decisions | ✅ |

### 8.5 D-05 Status

**Accepted with documented limitations** — Curator/source-owner confirmation not pursued at this time. 216 unique pair records retained as unresolved; RS_Erly.B 6341 retained as unresolved (total 297 unique images involved). No labels, images, or dataset splits modified.

---

## 9. D-06 — Source-Map Confirmation (Accepted with Limitation)

### 9.1 RS_Erly.B 6341

| Attribute | Value |
|---|---|
| filepath | `data/raw/extracted\Early_blight\75128610-8633-4000-8f74-17b6cff222d7___RS_Erly.B 6341.JPG` |
| class | Early_blight |
| proposed_split | train |
| biological_identity_status | unresolved |
| resolved_leaf_id | None |
| filename_identifier_key | RS_Erly.B 6341 |
| exact_key_present | False |
| matching_keys | [] |
| conflict_copy_keys | [] |
| conflict_copy_values | {} |
| auto_mapping_performed | False |
| disposition | Retain unresolved — source-map owner confirmation not performed |

### 9.2 Unresolved Biological Identities (from `comparison_report.json` mapping_validation):

| Class | Total Images | Mapped | Unresolved | % Unresolved |
|---|---|---|---|---|
| Bacterial_spot | 2,127 | 2,127 | 0 | 0.0% |
| Early_blight | 1,000 | 999 | 1 | 0.1% |
| Late_blight | 1,909 | 920 | 989 | 51.8% |
| Leaf_Mold | 952 | 952 | 0 | 0.0% |
| Septoria_leaf_spot | 1,771 | 1,000 | 771 | 43.5% |
| healthy | 1,591 | 999 | 592 | 37.2% |
| **Total** | **9,350** | **6,997** | **2,353** | **25.2%** |

### 9.3 Test-Set Biological Identity (from `leaf_groups.json`):

| Category | Count | Percentage of Test Set |
|---|---|---|
| Test images with verified leaf identity | 1,028 | 73.3% |
| Test images with unresolved biological identity | 375 | 26.7% |
| Total test images | 1,403 | 100.0% |
| Distinct verified leaf IDs among test images | 816 | — |

### 9.4 Evidence Constraints

| Constraint | Status |
|---|---|
| No biological identity invented | ✅ No fallback IDs treated as biological leaf IDs |
| No source-map entries created | ✅ No new mappings added to leaf_map_snapshot.json |
| No labels changed | ✅ No image labels modified |
| No dataset membership changes | ✅ All 9,350 images retained in accepted split |
| RS_Erly.B 6341 retained as unresolved | ✅ resolved_leaf_id remains None |

### 9.5 D-06 Status

**Accepted with documented limitation.** RS_Erly.B 6341 and all 2,353 unresolved biological identities are accepted as unresolved. No source-map confirmation performed. No mapping, label, dataset, or split changes authorized.

---

## 10. D-07 — Licensing and Redistribution Review

### 10.1 Dataset License (from `ai_training/dataset/provenance.json` and `config.json`):

| Attribute | Value |
|---|---|
| Dataset license | CC BY-SA 3.0 ShareAlike |
| Attribution required | Yes |
| Attribution text | Hughes, David P., Salathé, Marcel, and Mohanty, Sharada P. PlantVillage Dataset. Digital Epidemiology Lab, EPFL. |
| Source | https://huggingface.co/datasets/mohanty/PlantVillage |
| Revision | 9e97599868962bd0079b8db4b7f1efa9185fa1e7 |
| Redistribution status | NOT APPROVED — owner/legal review required |

### 10.2 Pretrained Weights:

| Attribute | Value |
|---|---|
| Source URL | `https://storage.googleapis.com/tensorflow/keras-applications/mobilenet_v2/mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5` |
| File size | 9,406,464 bytes |
| SHA-256 | `f8aff69536bd77a692c594f559c798c19bf7f3f36668fc9fa00b21c6aab4797c` |
| License | **Unverified** — CC BY-SA 3.0 ShareAlike inferred from TensorFlow/Keras distribution, but no authoritative license evidence verified |
| Status | Downloaded temporarily, verified, deleted — none retained |

### 10.3 Licensing Use Cases (Distinguished)

| Use Case | License Consideration | Current Status |
|---|---|---|
| Internal training (local model training) | Dataset used for model training; CC BY-SA 3.0 permits copying and distribution of the Work, including for commercial purposes, subject to Section 4 restrictions | Permitted internally |
| Redistribution of prepared dataset subsets | CC BY-SA 3.0 ShareAlike may apply to prepared subsets as Adaptations; redistribution requires legal review | NOT APPROVED |
| Redistribution of trained model weights | Whether trained weights are Adaptations/derivatives subject to ShareAlike is unresolved legal interpretation | NOT APPROVED |
| Internal model retention | Keeping trained weights internally for evaluation | Permitted internally |
| External model sharing | Sharing trained weights externally may trigger ShareAlike obligations | NOT APPROVED |

### 10.4 Key Licensing Questions (Unresolved)

1. **Dataset subset redistribution:** Is AgriScan's filtered/grouped/split prepared dataset an Adaptation (triggering ShareAlike) or a Collection (images remain under CC BY-SA 3.0)?
2. **Trained weight licensing:** Are trained MobileNetV2-based model weights derivative works subject to CC BY-SA 3.0 ShareAlike, or are they separate works?
3. **Attribution compliance:** What specific attribution must accompany any distributed model or dataset subset?

### 10.5 Constraint Confirmation

| Constraint | Status |
|---|---|
| No redistribution of dataset | ✅ |
| No redistribution of pretrained weights | ✅ |
| No redistribution of trained weights | ✅ |
| No legal clearance claimed | ✅ |
| Attribution preserved | ✅ |
| No dependency changes | ✅ |
| No training authorized | ✅ |

### 10.6 D-07 Status

**Approved — internal-use-only.** Internal dataset use and model training permitted subject to applicable license conditions. No redistribution of datasets or weights without separate legal review and approval. Attribution preserved. Pretrained-weight license marked **Unverified** — no authoritative license evidence exists.

---

## 11. Owner Decision Register

| Decision | ID | Required From | Status | Technically Resolved? | Blocks |
|---|---|---|---|---|---|
| Phase 6 training authorization | D-09 | Project owner | **Pending** — deferred by owner | No | **All training** |
| Training configuration | M-1 | Project owner / ML lead | **Approved** | Yes (config corrected, validator enhanced) | Training implementation |
| Dependency versions | M-2 | Project owner | **Approved** | Yes (TF 2.15.1 verified working) | Training implementation |
| Acceptance criteria | M-4 | Project owner / ML lead | **Approved** (provisional thresholds) | Yes (evaluator verified, 20 tests pass) | Model acceptance review |
| Reproducibility protocol | M-5 | Project owner / ML lead | **Approved** | Yes (protocol documented, smoke test passed) | Reproducibility verification |
| Curator review | D-05 | Data curator / source owner | **Pending** — disposition report requested | No (evidence gathered) | Label confidence |
| Source-map confirmation | D-06 | Source-map owner/curator | **Accepted with documented limitation** | No (evidence gathered) | Single image identity |
| Legal/ShareAlike review | D-07 | Owner + legal | **Approved — internal-use-only** | Yes (internal use documented) | Weight redistribution |

---

## 12. Final Phase 6 Readiness Status

**NOT READY — BLOCKERS REMAIN**

| Blocker | ID | Status | Blocks |
|---|---|---|---|
| Phase 6 training authorization | D-09 | **Pending — deferred by owner** | **All training** |
| Curator review | D-05 | **Accepted with documented limitations** — 216 pair records, 296 unique images involved, RS_Erly.B 6341 not in any pair (297 unique images total) | Label confidence |
| Source-map confirmation | D-06 | **Accepted with documented limitation** | Single image identity (documented limitation) |
| Legal/ShareAlike review | D-07 | **Approved — internal-use-only** | Weight redistribution |

### Mandatory Pre-Training Decisions — Summary

| Decision | ID | Status |
|---|---|---|
| Training configuration | M-1 | **Approved** |
| Dependency versions | M-2 | **Approved** |
| Acceptance criteria | M-4 | **Approved** (provisional thresholds) |
| Reproducibility protocol | M-5 | **Approved** |
| Phase 6 training authorization | D-09 | **Pending — deferred by owner** |

### Constraint Confirmation

| Constraint | Status |
|---|---|
| No training started | ✅ |
| No dependencies changed | ✅ |
| No dataset modifications | ✅ |
| No B1 applied | ✅ |
| No labels modified | ✅ |
| Accepted seed-42 split unchanged | ✅ |
| No Git operations | ✅ |
| `development-roadmap.md` untouched | ✅ |
| `gitlog.txt` untouched | ✅ |
| All pre-existing modifications preserved | ✅ |

---

**Phase 6 is NOT READY for training.** D-09 (Phase 6 training authorization) remains pending and was explicitly deferred by the owner. All pre-training policy decisions have been approved; production implementation and verification remain outstanding. D-09 is required before any training can begin.

**Awaiting your separate authorization for any next phase, training, commit, push, or merge.**

---

*This report is a read-only documentation correction. No training, file modifications beyond config.json and validate_config.py, dependency changes, dataset modifications, or Git operations have been performed.*
