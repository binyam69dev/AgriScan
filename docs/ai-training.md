# AgriScan — AI Model Training and Evaluation (Phase 6)

**Canonical Phase 6 reference for development and AI team members**

| Attribute | Recorded Value |
|---|---|
| Repository | `D:\PROJECTS\AgriScan` |
| Branch | `backup/pre-flutter-development` |
| HEAD at Phase 6 closure | `88b656f5fceb8a1db99fef83a0eacedaac6284fd` |
| Phase 6 closure date | 2026-12-27 |
| Status | **Completed — research baseline accepted with documented deviations** |

> **Scope note:** This document consolidates the former `phase-6-model-training-and-evaluation.md` and `FINAL_PHASE_6_DECISION_PACKAGE.md` into one team-wide Phase 6 record. It preserves the approved decisions, measured results, technical evidence, deviations, limitations, and unresolved matters from those documents. Where current repository verification updates an earlier closure statement, the update is explicitly labeled.

---

## 1. Purpose and Key Outcome

Phase 6 performed CPU training of a MobileNetV2 model (`alpha=1.0`, backbone frozen) for six-class tomato leaf classification on the accepted seed-42 PlantVillage split. The training configuration was approved under M-1, the first controlled training run was authorized under D-09, and acceptance was evaluated against owner-approved provisional M-4 criteria.

**Key outcome:**

- The first controlled training run completed 50/50 epochs with random seed 42.
- The checkpoint `models/best_model.keras` is accepted as an **AgriScan Phase 6 research baseline with documented deviations**.
- All owner-approved provisional M-4 acceptance thresholds pass on all three evaluation tiers.
- The baseline is **not field-ready, not production-ready, and not fully compliant with the originally approved training protocol**. In particular, the configured data augmentation was not implemented.
- D-09 authorized only the first controlled training run. Any additional training requires a separate explicit owner decision.

---

## 2. Owner Decisions and Approval Status

| Decision | ID | Responsible Reviewer | Status | Scope / Effect | Remaining Limitation or Blocker |
|---|---|---|---|---|---|
| Phase 6 training authorization | D-09 | Project owner | **Completed** — first controlled training run authorized and executed | First controlled MobileNetV2 production training run only | No further training without separate explicit owner approval |
| Training configuration | M-1 | Project owner / ML lead | **Approved** | MobileNetV2 architecture and training configuration authorized for the first controlled run | Configuration validator enhanced; implementation deviations remain documented in Section 9 |
| Dependency versions | M-2 | Project owner | **Approved** — TensorFlow 2.15.1 verified working | TensorFlow 2.15.1 tested and approved for the training environment | Exact `tensorflow-cpu==2.15.0` was never tested |
| Acceptance criteria | M-4 | Project owner / ML lead | **Approved** — provisional thresholds | Model acceptance review criteria | Thresholds remain provisional and subject to documented limitations |
| Reproducibility protocol | M-5 | Project owner / ML lead | **Approved** | Four-run reproducibility protocol documented and approved | Full MobileNetV2 four-run protocol has not been executed |
| Curator review | D-05 | Data curator / source owner | **Pending** in owner decision register; D-05 disposition is **accepted with documented limitations** | Near-duplicate/curator evidence prepared | Curator/source-owner disposition not completed; 216 pair records and 297 unique images remain unresolved; label confidence not fully resolved |
| Source-map confirmation | D-06 | Source-map owner / curator | **Accepted with documented limitation** | Single-image identity evidence documented | Source-map owner confirmation not performed; `RS_Erly.B 6341` and all 2,353 unresolved biological identities remain unresolved |
| Legal / ShareAlike review | D-07 | Owner + legal | **Approved — internal-use-only** | Internal dataset use, model training, and internal model retention permitted subject to license conditions | No redistribution of dataset, pretrained weights, or trained model weights without separate legal review; pretrained-weight license unverified |

**Note on D-05:** The source closure package records D-05 as *Pending* in its owner decision register and as *Accepted with documented limitations* in its disposition section. Curator confirmation has not been performed. Treat curator confirmation as unresolved.

---

## 3. Approved Training Configuration (M-1)

| Parameter | Approved Value |
|---|---|
| Architecture | MobileNetV2 `alpha=1.0` |
| Input shape | 224×224×3 RGB |
| Backbone trainable | `false` (frozen) |
| Classification head | `GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax)` |
| Total parameters | 2,265,670 |
| Trainable parameters | 7,686 |
| Non-trainable parameters | 2,257,984 |
| Optimizer | Adam, learning rate `1e-4` |
| Loss function | Categorical cross-entropy |
| Batch size | 32 |
| Max epochs | 50 |
| Early stopping | `val_loss`, patience 10, `restore_best_weights=true` |
| Learning-rate schedule | `ReduceLROnPlateau` (`factor=0.5`, `patience=5`, `min_lr=1e-7`, monitor `val_loss`) |
| Random seed | 42 |
| Deterministic operations | `tf.config.experimental.enable_op_determinism()` enabled |
| Data usage | Accepted seed-42 split only: train 6,546 / validation 1,401 / test 1,403 |
| B1 proposal | **NOT USED** — isolated proposal only |
| Checkpoint strategy | Save best by validation loss |
| Configured class weights | `Bacterial_spot` 0.7182, `Early_blight` 1.5974, `Late_blight` 0.8203, `Leaf_Mold` 1.6431, `Septoria_leaf_spot` 0.8652, `healthy` 1.0018 |
| Configured data augmentation | Horizontal flip, rotation ±15°, zoom ±10%, width shift ±10%, height shift ±10% — **configured but NOT applied in the executed run** (Deviation D1) |
| Preprocessing implementation | RGB resize to 224×224, cast to `float32`, `/255.0` to `[0,1]` in both training and inference |
| Current config preprocessing stage 2 | `tf.keras.layers.Rescaling` with `scale=1.0`, `offset=0.0`, `output_range=[0.0, 1.0]` (aligned with the implementation; see Deviation D2) |

**Class weights:** computed from the accepted training counts using the inverse-frequency weighting implemented in `train_phase6.py`. The values above are the approved configuration values.

---

## 4. Dataset, Splits, and Data Quality

### 4.1 Accepted Seed-42 Split

| Split | Images |
|---|---:|
| Train | 6,546 |
| Validation | 1,401 |
| Test | 1,403 |
| **Total** | **9,350** |

| Integrity Check | Result |
|---|---|
| Train / validation overlap | 0 |
| Train / test overlap | 0 |
| Validation / test overlap | 0 |
| B1 proposal applied | No — isolated, unapplied, unauthorized |

**B1 status:** B1 proposed split is separate, unapplied, and unauthorized (`applied: false`, `proposal_only: true`). It was not used in any training or evaluation configuration.

### 4.2 Class Definitions and Split Distribution

The six classes are, in model class-index order:

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
5. `Septoria_leaf_spot`
6. `healthy`

| Class | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| `Bacterial_spot` | 1,519 | 296 | 312 | 2,127 |
| `Early_blight` | 683 | 160 | 157 | 1,000 |
| `Late_blight` | 1,330 | 288 | 291 | 1,909 |
| `Leaf_Mold` | 664 | 141 | 147 | 952 |
| `Septoria_leaf_spot` | 1,261 | 260 | 250 | 1,771 |
| `healthy` | 1,089 | 256 | 246 | 1,591 |
| **Total** | **6,546** | **1,401** | **1,403** | **9,350** |

**Class imbalance risk:** `Leaf_Mold` is the smallest training class (664 images) and highest risk; `Early_blight` is the next highest risk (683 images). `healthy` is medium risk (1,089); `Septoria_leaf_spot` is medium risk (1,261); `Late_blight` is medium-low risk (1,330); `Bacterial_spot` is lowest risk (1,519).

### 4.3 Near-Duplicate Pair Analysis and Leakage

The source artifact `near_duplicate_pairs.json` contains 8,922 pair records using the accepted seed-42 split mapping. All 8,922 pairs are preserved; none were removed, merged, relabeled, or excluded.

**Cross-split pairs — 4,252 total (accepted seed-42 split, authoritative):**

| Hamming Distance | Same-Class | Cross-Class | Total |
|---|---:|---:|---:|
| d=0 | 22 | 0 | 22 |
| d=1 | 157 | 37 | 194 |
| d=2 | 709 | 203 | 912 |
| d=3 | 2,150 | 974 | 3,124 |
| **Total** | **3,038** | **1,214** | **4,252** |

**Cross-split pairs by split combination:**

| Split Combination | Count |
|---|---:|
| train + test | 1,898 |
| train + validation | 1,913 |
| validation + test | 441 |
| **Total** | **4,252** |

**Same-split pairs — 4,670 total:**

| Hamming Distance | Same-Class | Cross-Class | Total |
|---|---:|---:|---:|
| d=0 | 37 | 5 | 42 |
| d=1 | 173 | 44 | 217 |
| d=2 | 756 | 275 | 1,031 |
| d=3 | 2,334 | 1,046 | 3,380 |
| **Total** | **3,300** | **1,370** | **4,670** |

**Authoritative pair summary:**

| Category | Count |
|---|---:|
| Total near-duplicate pairs | 8,922 |
| Same-split pairs | 4,670 |
| Cross-split pairs | 4,252 |
| Same-class pairs (all) | 6,338 |
| Cross-class pairs (all) | 2,584 |
| Same-class cross-split pairs | 3,038 |
| Cross-class cross-split pairs | 1,214 |
| Exact-hash (`d=0`) cross-split pairs | 22 |
| Cross-class exact-hash (`d=0`) cross-split pairs | 0 |

**Discrepancy resolution:** The curator register in `proposed_evaluation_audit.json` reports different `d=0`/`d=1` counts because it was computed using **B1 proposed split mappings**, not the accepted seed-42 split. There is no data error. The original pair artifact was preserved unchanged.

| Metric | Accepted Seed-42 Split (Authoritative) | Curator Register (B1-Based) | Reason for Difference |
|---|---:|---:|---|
| Same-class d0 cross-split | 22 | 19 | Different split assignment |
| Same-class d1 cross-split | 157 | 162 | Different split assignment |
| Cross-class d0 cross-split | 0 | 3 | Different split assignment |
| Cross-class d1 cross-split | 37 | 81 | Different split assignment |

**Leakage sources and impact:**

| Leakage Type | Count | Impact |
|---|---:|---|
| Exact-hash duplicates crossing splits | 0 | None |
| Near-duplicate pairs crossing splits | 4,252 | Potential optimistic bias |
| Same-class cross-split near-duplicates | 3,038 | Highest risk |
| Cross-class cross-split near-duplicates | 1,214 | Medium risk |
| Verified mapped leaf groups crossing splits | 1,320 | High — same biological leaf in multiple splits |
| Images in crossing leaf groups | 5,278 | 56.4% of all images |
| Unresolved biological identities | 2,353 | 25.17% of all images; leaf independence cannot be verified |

**Prohibited claims:** Biological-leaf-independent, unseen-leaf, or field-level performance **cannot** be claimed without appropriate independent evaluation. Tier 2 and Tier 3 reduce but do not eliminate leakage.

### 4.4 Biological Identity Status (D-06)

| Class | Total Images | Mapped | Unresolved | % Unresolved |
|---|---:|---:|---:|---:|
| `Bacterial_spot` | 2,127 | 2,127 | 0 | 0.0% |
| `Early_blight` | 1,000 | 999 | 1 | 0.1% |
| `Late_blight` | 1,909 | 920 | 989 | 51.8% |
| `Leaf_Mold` | 952 | 952 | 0 | 0.0% |
| `Septoria_leaf_spot` | 1,771 | 1,000 | 771 | 43.5% |
| `healthy` | 1,591 | 999 | 592 | 37.2% |
| **Total** | **9,350** | **6,997** | **2,353** | **25.2%** |

| Test-Set Identity Category | Count | Percentage of Test Set |
|---|---:|---:|
| Test images with verified leaf identity | 1,028 | 73.3% |
| Test images with unresolved biological identity | 375 | 26.7% |
| **Total test images** | **1,403** | **100.0%** |
| Distinct verified leaf IDs among test images | 816 | — |

Unresolved biological identities may introduce label noise. No biological identity was invented and no fallback ID was treated as a biological leaf ID.

**D-06 single unresolved image — `RS_Erly.B 6341`:**

| Attribute | Value |
|---|---|
| File path | `data/raw/extracted\Early_blight\75128610-8633-4000-8f74-17b6cff222d7___RS_Erly.B 6341.JPG` |
| Class | `Early_blight` |
| Proposed split | `train` |
| Biological identity status | `unresolved` |
| Resolved leaf ID | `None` |
| Filename identifier key | `RS_Erly.B 6341` |
| Exact key present | `False` |
| Matching keys | `[]` |
| Conflict-copy keys | `[]` |
| Conflict-copy values | `{}` |
| Auto-mapping performed | `False` |
| Disposition | Retain unresolved — source-map owner confirmation not performed |

**D-06 evidence constraints:** No biological identity invented; no source-map entries created in `leaf_map_snapshot.json`; no labels changed; no dataset membership changed; all 9,350 images retained in the accepted split; `RS_Erly.B 6341` remains unresolved (`resolved_leaf_id` remains `None`).

**D-06 status:** Accepted with documented limitation. `RS_Erly.B 6341` and all 2,353 unresolved biological identities remain unresolved. No source-map confirmation, mapping change, label change, dataset change, or split change was performed or authorized.

### 4.5 Curator Review Register (D-05)

| Item Category | Count | Description |
|---|---:|---|
| Same-class d0 cross-split pairs | 22 | Exact visual duplicates across train/test and train/validation splits |
| Same-class d1 cross-split pairs | 157 | Near-duplicate images across splits, same class |
| Cross-class d1 cross-split pairs | 37 | Different classes flagged as near-duplicates across splits |
| `GH_HL Leaf 170` | Included in 157 d1 pairs | Already counted in same-class d1 cross-split pairs |
| `GH_HL Leaf 173` | Included in 157 d1 pairs | Already counted in same-class d1 cross-split pairs |
| `RS_Erly.B 6341` | 1 | `Early_blight` unresolved source-map conflicted copy; not in any near-duplicate pair |
| **Total unique pair records** | **216** | All verified pair records requiring curator disposition |
| **Total unique images in pairs** | **296** | Distinct images appearing in the 216 pair records |
| **Total unique images involved in unresolved cases** | **297** | 296 unique images in pairs + `RS_Erly.B 6341` (not in any pair) |

**Notes:**

- `GH_HL Leaf 173` appears in one same-class d1 cross-split pair and is already counted in the 157 d1 pairs.
- `GH_HL Leaf 170` does not appear in any same-class d0/d1 cross-split pair.
- `RS_Erly.B 6341` does not appear in any pair.
- All 216 unique pair records and 297 unique images remain unresolved; no labels, images, dataset memberships, or splits were modified.

**Curator disposition categories requested:**

| Disposition | Meaning |
|---|---|
| Acceptable variation | Near-duplicate across splits is acceptable; no action needed |
| Potential leakage | Pair represents data-leakage risk; recommend exclusion or sensitivity analysis |
| Label conflict | Images may be mislabeled; recommend ground-truth review |
| Unresolved | Insufficient evidence; retain as unresolved |

**D-05 constraint confirmation:** No labels modified; no images deleted or merged; no dataset membership changes; accepted seed-42 split unchanged; B1 proposal not applied; no automated curation decisions.

**D-05 status:** Accepted with documented limitations — curator/source-owner confirmation was not pursued at this time. The decision register separately records D-05 as pending curator disposition. Curator confirmation remains unresolved.

---

## 5. Model Architecture, Training Workflow, and Execution

### 5.1 Architecture and Parameter Accounting

`MobileNetV2(input_shape=(224,224,3), alpha=1.0, include_top=False, weights='imagenet')` was instantiated, `backbone.trainable = False` was set, and the full model was built with:

```text
MobileNetV2 backbone (frozen)
  → GlobalAveragePooling2D
  → Dropout(0.2)
  → Dense(6, softmax)
```

**Independently measured parameter counts after freeze:**

| Component | Verified Value | Previous `config.json` Value | Status |
|---|---:|---:|---|
| Backbone total parameters | 2,257,984 | Not stated | Verified |
| Backbone trainable parameters | 0 | 2,223,872 | Corrected |
| Backbone non-trainable parameters | 2,257,984 | 34,112 | Corrected |
| Head trainable parameters | 7,686 | 7,686 | Verified |
| Head non-trainable parameters | 0 | Not stated | Added |
| Full model total parameters | 2,265,670 | 2,265,670 | Verified |
| Full model trainable parameters | 7,686 | 2,231,558 | Corrected |
| Full model non-trainable parameters | 2,257,984 | 34,112 | Corrected |

**Arithmetic consistency — all verified:**

- Backbone trainable (0) + backbone non-trainable (2,257,984) = backbone total (2,257,984)
- Backbone total (2,257,984) + head trainable (7,686) + head non-trainable (0) = full total (2,265,670)
- Full trainable (7,686) + full non-trainable (2,257,984) = full total (2,265,670)
- Backbone trainable (0) + head trainable (7,686) = full trainable (7,686)
- Backbone non-trainable (2,257,984) + head non-trainable (0) = full non-trainable (2,257,984)

**Config correction applied:** `ai_training/training/config.json` had the incorrect field `backbone_frozen_parameters: 2,250,298` removed and the parameter-count fields above added/corrected. `ai_training/training/validate_config.py` was enhanced with `REQUIRED_MODEL_FIELDS` for all eight parameter-count fields and cross-field arithmetic checks. Validation result: `CONFIG VALID: All required fields present with correct types`.

### 5.2 Training Workflow

The implemented training flow in `ai_training/training/train_phase6.py`:

1. Set determinism controls: `TF_ENABLE_ONEDNN_OPTS=0`, random seed 42 via `tf.keras.utils.set_random_seed(seed)` and `np.random.seed(seed)`, and `tf.config.experimental.enable_op_determinism()`.
2. Load the accepted seed-42 split manifest from `ai_training/dataset/split_manifest.json`.
3. Build a lazy `tf.data.Dataset` over the training and validation file lists. The per-image map operation in `_load_and_preprocess_image()` reads the file, decodes JPEG as 3-channel RGB, resizes to 224×224, casts to `float32`, divides by `255.0`, and one-hot encodes the label.
4. Compute class weights from training-label counts.
5. Instantiate MobileNetV2 with ImageNet weights, freeze the backbone, add the classification head, and compile with Adam (`lr=1e-4`), categorical cross-entropy, and accuracy/precision/recall metrics. F1 is computed separately from predictions.
6. Fit for up to 50 epochs with batch size 32, `ReduceLROnPlateau`, early stopping on `val_loss` (patience 10, restore best weights), and best-by-validation-loss checkpointing.
7. Save `models/best_model.keras`, run acceptance evaluation, and write `models/training_results.json`.

**Important execution fact:** No augmentation layers, preprocessing layers, or augmentation transforms are called by the training script. The configured `data_augmentation` block is not applied; see Deviation D1 in Section 9.

### 5.3 Training Execution Summary

| Item | Value |
|---|---|
| Epochs completed | 50/50 |
| Early stopping triggered | No |
| Random seed | 42 |
| Training images | 6,546 |
| Validation images | 1,401 |
| Test images | 1,403 |
| Best validation loss | 0.26625 (epoch 50) |
| Best validation accuracy | 0.9122 |
| Deterministic operations | Enabled |
| Data augmentation | **NOT implemented** (Deviation D1) |

### 5.4 Training Evidence Completeness

| Evidence Item | Status |
|---|---|
| Model checkpoint (`.keras`) with SHA-256 | Present |
| Training history (per-epoch loss/metrics) | Not persisted (null in results) |
| Configuration used | Recorded |
| Random seed and determinism settings | Recorded |
| Hardware/environment information | Not recorded |
| Class weights and augmentation parameters | Partial — class weights recorded; augmentation not implemented |
| Evaluation results | Recorded |
| Bootstrap component accounting | Not recorded in results |
| Near-duplicate pair analysis | Not recorded in results |

**Historical results note:** `models/training_results.json` contains null values for `train_time_seconds`, `final_train_loss`, and `final_train_acc`. Training time and final training loss/accuracy were computed in code but not persisted to that historical results artifact. These nulls are not missing training evidence; they are missing post-processing. No measured runtime is reported, and no runtime value should be invented.

### 5.5 Dependency Compatibility Audit (M-2)

| Component | Installed Version | Proposed Version | Tested? | Status |
|---|---|---|---|---|
| TensorFlow | 2.15.1 | 2.15.1 | **Yes** — 2.15.1 tested and verified | Compatible — MobileNetV2 instantiated, forward pass verified, parameter counts confirmed |
| Keras | 2.15.0 | Integrated in TensorFlow 2.15 | Yes | Compatible |
| NumPy | 1.26.4 | `< 2.0` required | Yes | Compatible |
| Python | 3.11.9 | — | Yes | Compatible |
| Pillow | Used in scripts | — | Yes | Compatible |
| MobileNetV2 weights | Verified, then deleted | SHA-256 `f8aff695...` | Yes | Compatible |

**Key finding:** Exact `tensorflow-cpu==2.15.0` was never tested. The actual installed and tested version is **TensorFlow 2.15.1**. All verification (MobileNetV2 instantiation, forward pass, parameter counting, CPU benchmark training) was performed with TensorFlow 2.15.1 installed.

**Dependency compatibility evidence:**

| Compatibility Check | Result |
|---|---|
| MobileNetV2 `include_top=False, weights='imagenet'` instantiation | Successful with TensorFlow 2.15.1 |
| Backbone freeze (`backbone.trainable = False`) | Verified: 0 trainable backbone parameters |
| Full model construction (backbone + GAP + Dropout + Dense(6)) | Verified: 2,265,670 total, 7,686 trainable |
| Forward pass (output sum = 1.0) | Verified |
| CPU training benchmark (small CNN, 96 images, 3 epochs) | Verified |
| Acceptance criteria evaluator tests | 21/21 passed at Phase 6 closure |
| Configuration validator (`validate_config.py`) | `CONFIG VALID` |

No dependency files were changed during the Phase 6 closure resolution.

---

## 6. Model Checkpoint and Baseline Acceptance

| Item | Value |
|---|---|
| Path | `models/best_model.keras` |
| SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| Size | 9,662,605 bytes |
| Architecture | MobileNetV2 `alpha=1.0`, backbone frozen |
| Classification head | `GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax)` |
| Total parameters | 2,265,670 |
| Trainable parameters | 7,686 |
| Non-trainable parameters | 2,257,984 |
| Input shape | `(None, 224, 224, 3)` |
| Output shape | `(None, 6)` |

**Checkpoint integrity checks passed at closure:**

- The `.keras` archive opens and loads successfully via `keras.models.load_model()`.
- Input shape verified as `(None, 224, 224, 3)`.
- Output shape verified as `(None, 6)`.
- Parameter counts verified: 2,265,670 total, 7,686 trainable, 2,257,984 non-trainable.
- Inference smoke test passed: output is finite, in `[0,1]`, and sums to approximately 1.
- Checkpoint corresponds to the best validation-loss epoch (epoch 50).
- No unintended optimizer, architecture, or preprocessing mismatch was detected by the closure checks.

**Baseline acceptance scope:** The existing checkpoint is accepted as an AgriScan Phase 6 **research baseline only** with documented deviations. It is **not** described as field-ready, production-ready, or fully compliant with the originally approved training protocol. Documented deviations remain unresolved as detailed in Section 9.

**Git provisioning note (P6-01):** Current repository verification confirms `models/best_model.keras` is not tracked in Git and is ignored by `.gitignore` (`models/**`). The local artifact exists and its SHA-256 matches the baseline value above. The checkpoint must be provisioned separately for local evaluation or inference and verified against the recorded SHA-256. No model redistribution is authorized (D-07).

---

## 7. Evaluation Results and Acceptance Criteria

All evaluation results were independently recomputed from the saved checkpoint on the held-out test set.

### 7.1 Owner-Approved Provisional Acceptance Criteria (M-4)

| Metric | Owner-Approved Provisional Threshold |
|---|---:|
| Macro F1 (held-out test) | ≥ 0.75 |
| Per-class F1 — `Leaf_Mold` | ≥ 0.60 |
| Per-class F1 — `Early_blight` | ≥ 0.65 |
| Per-class F1 — other four classes (each) | ≥ 0.70 |
| Overall accuracy | ≥ 0.78 |
| Brier score | ≤ 0.20 |

### 7.2 Stricter Proposed Evaluator Thresholds (NOT Owner-Approved)

`ai_training/training/acceptance_criteria.py` defines `PROPOSED_D4_TARGETS` with stricter values explicitly labeled **NOT owner-approved**:

| Metric | Proposed (Not Owner-Approved) |
|---|---:|
| Macro F1 | ≥ 0.80 |
| Per-class F1 (all classes) | ≥ 0.70 |
| Overall accuracy | ≥ 0.82 |
| Brier score | ≤ 0.15 |

At Phase 6 closure, the evaluator applied these stricter proposed thresholds by default without owner authorization. The model passes both the owner-approved M-4 set and the stricter proposed set; the deviation is procedural and had no impact on the pass/fail outcome. Current repository verification shows `evaluate_acceptance(targets=None)` now defaults to the M-4 values, but the `PROPOSED_D4_TARGETS` constant and unapproved fallback values remain in the file; see Deviation D3 in Section 9.

### 7.3 Three-Tier Evaluation Reporting Policy

| Tier | Name | Count | Description |
|---|---|---:|---|
| Tier 1 | Full accepted test set | 1,403 | All test images; includes leakage and unresolved identities |
| Tier 2 | Limited near-duplicate-controlled subset | 1,095 | Excludes test images with same-class train near-duplicate links at Hamming distance ≤ 3 (308 images excluded) |
| Tier 3 | Verified-identity subset | 1,028 | Only test images with verified source-map leaf identity (375 unresolved-identity images excluded) |

**Critical reporting constraint:** Each tier must be reported separately. Metrics from Tier 2 or Tier 3 must **never** be silently substituted for Tier 1, the accepted test set. If a model is evaluated on Tier 2 or Tier 3, that fact must be explicitly disclosed alongside the tier definition.

### 7.4 Evaluation Results by Tier

| Metric | M-4 Threshold | Tier 1 — Full Test Set (1,403) | Tier 2 — Near-Duplicate-Controlled (1,095) | Tier 3 — Verified-Identity (1,028) |
|---|---:|---:|---:|---:|
| Accuracy | ≥ 0.78 | 0.9145 ✅ | 0.8995 ✅ | 0.9027 ✅ |
| Macro F1 | ≥ 0.75 | 0.9056 ✅ | 0.8976 ✅ | 0.8983 ✅ |
| Brier score | ≤ 0.20 | 0.1376 ✅ | 0.1569 ✅ | 0.1567 ✅ |
| `Leaf_Mold` F1 | ≥ 0.60 | 0.9128 ✅ | 0.9038 ✅ | 0.9220 ✅ |
| `Early_blight` F1 | ≥ 0.65 | 0.7771 ✅ | 0.7846 ✅ | 0.7975 ✅ |
| `Bacterial_spot` F1 | ≥ 0.70 | 0.9387 ✅ | 0.8971 ✅ | 0.9387 ✅ |
| `Late_blight` F1 | ≥ 0.70 | 0.9193 ✅ | 0.9152 ✅ | 0.8603 ✅ |
| `Septoria_leaf_spot` F1 | ≥ 0.70 | 0.8961 ✅ | 0.8972 ✅ | 0.8826 ✅ |
| `healthy` F1 | ≥ 0.70 | 0.9899 ✅ | 0.9877 ✅ | 0.9888 ✅ |

**Acceptance summary:** All owner-approved provisional M-4 acceptance criteria pass on all three evaluation tiers. Each tier is reported separately, and Tier 2/Tier 3 metrics are not substituted for Tier 1.

### 7.5 Per-Class Results — Tier 1 (Full Test Set)

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| `Bacterial_spot` | 0.9448 | 0.9327 | 0.9387 | 312 |
| `Early_blight` | 0.7371 | 0.8217 | 0.7771 | 157 |
| `Late_blight` | 0.9391 | 0.9003 | 0.9193 | 291 |
| `Leaf_Mold` | 0.9007 | 0.9252 | 0.9128 | 147 |
| `Septoria_leaf_spot` | 0.9129 | 0.8800 | 0.8961 | 250 |
| `healthy` | 0.9839 | 0.9959 | 0.9899 | 246 |

### 7.6 Evaluator Verification

The evaluator is implemented in `ai_training/training/acceptance_criteria.py`:

- All seven metric functions are implemented with input validation.
- `compute_macro_f1` raises on an empty dict.
- `compute_overall_accuracy` raises on zero total.
- `compute_brier_score` validates probability range `[0,1]`, probability-vector class count consistency, true-label validity, and non-zero probability sums; it normalizes probability vectors before computing multiclass Brier score.
- Threshold check functions use fail-closed behavior.
- `evaluate_acceptance()` uses fail-closed exception handling so any check that raises is recorded as a failure rather than crashing the evaluator.
- `test_acceptance_criteria.py` passed **21/21 tests** at Phase 6 closure, including edge cases for empty dicts, invalid probabilities, mismatched lengths, threshold boundaries, missing classes, missing files, and wrong checksums.
- Artifact-integrity check verifies the checkpoint SHA-256; input-contract check verifies `(1, 224, 224, 3)`; class-coverage check ensures all six expected classes are reported.

### 7.7 Limitations of the Acceptance Thresholds

1. **Macro F1 ≥ 0.75:** Still assumes test labels are correct; unresolved identities may cause label noise that artificially lowers F1.
2. **Per-class F1 thresholds:** `Leaf_Mold` ≥ 0.60 may still be challenging given only 664 training images and zero unresolved biological identities in that class (all `Leaf_Mold` images are mapped, but near-duplicate leakage remains).
3. **Overall accuracy ≥ 0.78:** Masks per-class failures; a model could pass overall accuracy while failing on `Leaf_Mold`.
4. **Brier score ≤ 0.20:** Label noise from unresolved identities affects calibration; calibration scores may be artificially worse.
5. **Thresholds were extrapolations when defined:** No MobileNetV2 training had been performed at the time the thresholds were proposed. This was later superseded by the first controlled training run, but the thresholds remain provisional.

---

## 8. Reproducibility and Validation Guidance (M-5)

### 8.1 Approved Reproducibility Protocol

| Parameter | Approved Value | Status |
|---|---|---|
| Random seed | 42 | Configured |
| Deterministic operations | `tf.config.experimental.enable_op_determinism()` required | Required — verified in training setup and enabled for the first run |
| Fixed data shuffle | `true` | Approved |
| Fixed augmentation seed | `true` | Approved |
| Tolerance | ±0.02 macro-F1 | Approved |
| Retrain runs | 4 (1 original + 3 retrain) | Approved |
| Verification method | `max(F1) - min(F1) ≤ tolerance` across all runs | Approved — assessed after all four authorized runs |

**Scope:** The four-run protocol requires all four runs to be separately authorized. Only the first controlled run was authorized under D-09. The full MobileNetV2 four-run reproducibility assessment has not been executed.

### 8.2 Smoke-Test Evidence (Limited Scope — Not Production Evidence)

`ai_training/training/reproducibility_test.py` produced two smoke-test runs:

| Run | Seed | Val Loss | Val Acc | Model Hash |
|---|---:|---:|---:|---|
| Run 1 | 42 | 2.239378 | 0.125000 | `72dbf87d...` |
| Run 2 | 42 | 2.239378 | 0.125000 | `72dbf87d...` |

**Match:** All reported metrics were identical across both runs.

### 8.3 Critical Limitations of the Smoke Test

| Limitation | Detail |
|---|---|
| Model architecture mismatch | Smoke test uses a small CNN (406,950 parameters: 16→32 conv filters, 64-unit dense head). Production uses MobileNetV2 (2,265,670 parameters). Results do not transfer. |
| Dataset-size mismatch | Smoke test uses 96 images (20 per class × 6 classes). Production uses 6,546 training images. Results do not transfer. |
| Input-size mismatch | Smoke test uses 64×64 input. Production uses 224×224 input. Results do not transfer. |
| Insufficient runs | Only 2 runs were performed. The protocol specifies 4 runs (1 original + 3 retrain). |
| CPU only | No GPU/TPU variation was tested. |
| No MobileNetV2 reproducibility data | Zero production-model reproducibility evidence exists. |

**Scope limitation:** Four-run consistency on a single hardware configuration would provide **limited evidence only**. It would not establish hardware-independent reproducibility (different CPUs, GPUs, cloud instances), universal reproducibility (different library versions, operating systems, hardware), or production robustness (different data orderings, augmentation implementations, infrastructure).

### 8.4 Static Verification and What Requires an Authorized Experiment

**Verified statically / in code:**

| Item | Status |
|---|---|
| `tf.keras.utils.set_random_seed(seed)` called before each run | Present in `reproducibility_test.py` |
| `np.random.seed(seed)` called before each run | Present in `reproducibility_test.py` |
| Deterministic operations flag | Required by protocol; `train_phase6.py` calls `tf.config.experimental.enable_op_determinism()` |
| Fixed augmentation seed | Documented in config; augmentation itself was not implemented in the executed training run |
| Model-hash comparison | Implemented in `compute_model_hash()` using SHA-256 of weights |
| Metric comparison | Implemented for validation loss/accuracy using absolute difference `< 1e-4` |

**Requires separate owner-authorized training experiments:**

| Item | Requirement |
|---|---|
| MobileNetV2 reproducibility | Full training run on production architecture (2,265,670 parameters) |
| Full-dataset reproducibility | Training on 6,546 images, not 96 |
| Four-run protocol | 1 original + 3 retrain runs |
| Determinism verification | `enable_op_determinism()` tested in actual production training runs |
| Augmentation reproducibility | Implemented augmentation must be applied and its fixed seed verified in actual training code |

### 8.5 Validation Guidance for Team Members

- Treat thresholds as acceptance criteria, not as demonstrated field performance.
- Verify model artifact integrity against the recorded SHA-256 before evaluating or integrating a checkpoint.
- Verify input contract `(1, 224, 224, 3)` and output contract `(None, 6)` / finite probabilities summing to approximately 1.
- Report Tier 1, Tier 2, and Tier 3 separately; never substitute a filtered tier for the full accepted test set.
- Preserve the accepted seed-42 split, split manifest, labels, and dataset membership unchanged.
- Do not apply B1 without separate authorization.
- Do not claim biological-leaf-independent, unseen-leaf, field-level, or production performance from this baseline.
- Do not run additional training or fine-tuning without a separate explicit owner decision.
- Do not redistribute datasets, pretrained weights, trained model weights, or model artifacts without separate legal review (D-07).
- When reproducing validation, use the accepted split manifest and verify data/qc checks (no split overlap, expected class mapping, expected counts) before computing metrics.

---

## 9. Deviations, Current Status, and Open Follow-Ups

The Phase 6 closure package recorded five mandatory technical deviations and stated that none were corrected during that documentation-only task. Current repository verification during this consolidation is listed separately below so the team can distinguish the original closure record from the present working tree. No code, tests, configuration, data, or model artifacts were changed by this documentation consolidation.

| ID | Deviation / Issue | Original Closure Status | Current Repository Verification (Documentation Consolidation) |
|---|---|---|---|
| D1 | Data augmentation not implemented | Open — training does not faithfully represent approved configuration | **Still open.** `config.json` still defines `data_augmentation`; `train_phase6.py` `_load_and_preprocess_image()` still performs only read/decode/resize/`/255.0`; no augmentation applied. Requires code change and separately authorized training run. |
| D2 | Preprocessing configuration mismatch | Open at closure — config specified `[-1,1]` rescaling; implementation used `[0,1]` only; training/inference parity preserved | **Configuration aligned.** Current `config.json` stage 2 is `Rescaling(scale=1.0, offset=0.0, output_range=[0.0,1.0])`, matching the `/255.0` implementation in training and inference. The existing checkpoint remains a `[0,1]`-trained baseline; changing to `[-1,1]` would require retraining and is not authorized. |
| D3 | Unapproved stricter evaluator thresholds | Open at closure — `evaluate_acceptance()` defaulted to `PROPOSED_D4_TARGETS` without owner authorization | **Partially resolved; residual risk remains.** Current `evaluate_acceptance(targets=None)` defaults to owner-approved M-4 values (`0.75`, `0.70`, `0.78`, `0.20`). However `PROPOSED_D4_TARGETS` still exists in the file, and `targets.get(...)` fallbacks still use unapproved `0.80`/`0.82`/`0.15` if a caller passes a partial target dictionary. Stale comments also still describe thresholds as proposed. Requires owner decision/cleanup; no pass/fail impact because the model passes both sets. |
| D4 | Training evidence incompleteness in historical results | Open at closure — `models/training_results.json` has null `train_time_seconds`, `final_train_loss`, `final_train_acc` | **Code persistence present; historical artifact remains null.** Current `train_phase6.py` updates results with those three fields. Existing `models/training_results.json` is historical and still contains null values. Do not invent a runtime; re-running/backfilling would require separate authorization if desired. |
| D5 | Checkpoint test-fixture defect | Open at closure — `test_checkpoint_save_load()` referenced `tmp_path` without declaring it, causing `NameError` | **Resolved.** Current `test_training.py` declares `def test_checkpoint_save_load(tmp_path):`. The checkpoint artifact is unaffected. |
| P6-01 | Model artifact provisioning / Git tracking | Not tracked in Git; `models/**` is ignored by `.gitignore` | **Open operational/owner matter.** Local `models/best_model.keras` exists (9,662,605 bytes) and SHA-256 matches `d5e4cca1...5f86a`. Must be provisioned separately and verified by SHA-256 for local evaluation/inference; no public redistribution (D-07). |

### 9.1 Deviation D1 — Data Augmentation Not Implemented

**Approved requirement:** `config.json` specifies horizontal flip, rotation ±15°, zoom ±10%, width shift ±10%, and height shift ±10% under `data_augmentation`. The Phase 6 evaluation protocol also requires applying data augmentation.

**Actual implementation:** `train_phase6.py` `load_images()` / `_load_and_preprocess_image()` performs only file loading, JPEG decoding, resize to 224×224, and `/255.0` normalization. No augmentation layers, preprocessing layers, augmentation transforms, or augmentation callbacks are applied. The original docstring claimed "Data augmentation from config"; no augmentation code exists.

**Impact:** The model was trained without data augmentation, which may result in higher overfitting than intended. The checkpoint does not faithfully represent training under the approved configuration.

**Resolution required:** Technically requires code changes and a separately authorized training run. Not resolved.

### 9.2 Deviation D2 — Preprocessing Configuration Mismatch

**Original configuration:** `config.json` specified `stage1.normalization = "divide_by_255"` (`[0,1]`) followed by `stage2` `tf.keras.layers.Rescaling` with `scale=2.0`, `offset=-1.0`, `output_range=[-1.0,1.0]`.

**Original implementation:** Training (`train_phase6.py`) and inference (`ai_services/preprocessing/transforms.py`) both used `float32 / 255.0` → `[0,1]` only.

**Training/inference parity:** Preserved — both used `[0,1]` consistently.

**Original mismatch:** The config specified `[-1,1]` scaling while the implementation used `[0,1]`. MobileNetV2 pretrained weights expect `[-1,1]` inputs; training with `[0,1]` is a distribution shift.

**Current status:** `config.json` stage 2 has been aligned to `scale=1.0`, `offset=0.0`, `output_range=[0.0,1.0]`, matching the implementation. This is a configuration-only alignment; it did not change the executed training behavior. Changing inference to `[-1,1]` would break training/inference parity and would require retraining, which is not authorized.

### 9.3 Deviation D3 — Unapproved Stricter Evaluator Thresholds

**Original issue:** `acceptance_criteria.py` defined `PROPOSED_D4_TARGETS` with stricter values (`macro_f1 0.80`, per-class F1 `0.70` all classes, accuracy `0.82`, Brier `0.15`), explicitly labeled "NOT owner-approved." `evaluate_acceptance()` applied them by default without owner authorization.

**Impact on pass/fail:** None — the model passes both owner-approved M-4 thresholds and stricter proposed D4 thresholds. Procedural deviation only.

**Current status:** The default `targets=None` path now uses M-4 values, but the unapproved `PROPOSED_D4_TARGETS` constant and fallback values remain in the module, and stale comments still describe thresholds as proposed. Aligning/cleaning those remaining items requires owner decision and a future targeted correction; not applied here.

### 9.4 Deviation D4 — Training Evidence Incompleteness

**Historical result:** `models/training_results.json` contains:

- `"train_time_seconds": null` — computed in code but not persisted to the historical results file
- `"final_train_loss": null` — available from training history but not stored
- `"final_train_acc": null` — available from training history but not stored

**Distinction:** Missing documentation/post-processing, not missing training evidence. Training completed 50 epochs; validation and test metrics are recorded. Only training-side timing/loss/accuracy are null in the historical artifact.

**Current status:** `train_phase6.py` now contains `results.update()` persistence for `train_time_seconds`, `final_train_loss`, and `final_train_acc`. The existing historical JSON was not regenerated. Do not invent a measured runtime.

### 9.5 Deviation D5 — Checkpoint Test Fixture Defect

**Original defect:** `ai_training/training/test_training.py` `test_checkpoint_save_load()` referenced `tmp_path` without declaring it as a parameter, causing a `NameError` under pytest or via the `__main__` block.

**Impact on checkpoint:** None — test-code defect only; `models/best_model.keras` is unaffected and verified intact.

**Current status:** Resolved; the function now declares `tmp_path` as a parameter.

### 9.6 P6-01 — Model Artifact Provisioning / Git Tracking

`models/best_model.keras` is not tracked in Git and is excluded by `.gitignore` (`models/**`). The local artifact exists with the expected size and SHA-256. Because model artifacts are not redistributed or committed under D-07, team members must provision the file separately for local evaluation/inference and verify it against SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`.

**Status:** Open operational/owner matter. No Git operations, model replacement, or artifact modification were performed during this documentation consolidation.

---

## 10. Limitations, Restrictions, and Prohibited Claims

### 10.1 Generalization Limitations

- Evaluation uses PlantVillage data and does **not** establish real-world outdoor performance.
- Performance with different cameras, lighting, backgrounds, and field conditions is unverified.
- Tier 2 and Tier 3 reduce but do not eliminate leakage.
- 2,353 images (25.2% of the dataset) have unresolved biological leaf identity, which may introduce label noise.
- Verified mapped leaf groups cross splits (1,320 groups; 5,278 images, 56.4% of all images), creating high leakage risk.
- Biological-leaf-independent, unseen-leaf, or field-level performance cannot be claimed without appropriate independent evaluation.

### 10.2 Licensing, Attribution, and Redistribution Restrictions (D-07)

| Attribute | Value |
|---|---|
| Dataset license | CC BY-SA 3.0 ShareAlike |
| Attribution required | Yes |
| Attribution text | Hughes, David P., Salathé, Marcel, and Mohanty, Sharada P. PlantVillage Dataset. Digital Epidemiology Lab, EPFL. |
| Dataset source | `https://huggingface.co/datasets/mohanty/PlantVillage` |
| Dataset revision | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| Dataset redistribution status | **NOT APPROVED** — owner/legal review required |

**Pretrained MobileNetV2 weights:**

| Attribute | Value |
|---|---|
| Source URL | `https://storage.googleapis.com/tensorflow/keras-applications/mobilenet_v2/mobilenet_v2_weights_tf_dim_ordering_tf_kernels_1.0_224_no_top.h5` |
| File size | 9,406,464 bytes |
| SHA-256 | `f8aff69536bd77a692c594f559c798c19bf7f3f36668fc9fa00b21c6aab4797c` |
| License | **Unverified** — CC BY-SA 3.0 ShareAlike inferred from TensorFlow/Keras distribution, but no authoritative license evidence verified |
| Status | Downloaded temporarily, verified, then deleted — none retained |

**Licensing use cases:**

| Use Case | License Consideration | Current Status |
|---|---|---|
| Internal training (local model training) | Dataset used for model training; CC BY-SA 3.0 permits copying and distribution of the Work, including for commercial purposes, subject to Section 4 restrictions | Permitted internally |
| Redistribution of prepared dataset subsets | CC BY-SA 3.0 ShareAlike may apply to prepared subsets as Adaptations; redistribution requires legal review | **NOT APPROVED** |
| Redistribution of trained model weights | Whether trained weights are Adaptations/derivatives subject to ShareAlike is unresolved legal interpretation | **NOT APPROVED** |
| Internal model retention | Keeping trained weights internally for evaluation | Permitted internally |
| External model sharing | Sharing trained weights externally may trigger ShareAlike obligations | **NOT APPROVED** |

**Unresolved legal questions:**

1. Is AgriScan's filtered/grouped/split prepared dataset an Adaptation (triggering ShareAlike) or a Collection with images remaining under CC BY-SA 3.0?
2. Are trained MobileNetV2-based model weights derivative works subject to CC BY-SA 3.0 ShareAlike, or are they separate works?
3. What specific attribution must accompany any distributed model or dataset subset?

**D-07 status:** **Approved — internal-use-only.** Internal dataset use, model training, and internal model retention are permitted subject to applicable license conditions. **No redistribution** of datasets, pretrained weights, trained weights, or model artifacts is authorized without separate legal review and approval. Attribution is preserved. Pretrained-weight license remains **Unverified**. No legal clearance is claimed.

### 10.3 Deployment and Training Authorization Boundaries

- **Internal use only.**
- **No production deployment or field diagnosis claims are authorized.**
- **No model, dataset, pretrained-weight, or trained-weight export/redistribution is authorized.**
- D-09 authorized only the first controlled MobileNetV2 training run.
- That run has completed.
- **No additional training runs are authorized.**
- Any further training or fine-tuning requires a separate explicit owner decision.

---

## 11. Phase 6 Closure Status and Governance Notes

**Recorded closure status:** Phase 6 training is **completed and closed**. The first authorized MobileNetV2 run completed, the checkpoint was accepted as a research baseline with documented deviations, and all owner-approved provisional M-4 criteria passed on all three evaluation tiers.

**Recorded constraints at closure:**

| Constraint | Status |
|---|---|
| Training executed under D-09 authorization | First run only; no additional runs authorized |
| No dependencies changed | Yes |
| No dataset modifications | Yes |
| B1 applied | No |
| Labels modified | No |
| Accepted seed-42 split unchanged | Yes |
| `development-roadmap.md` untouched | Yes |
| `gitlog.txt` untouched | Yes |
| Pre-existing modifications preserved | Yes |
| Checkpoint not modified after creation | Yes |
| No Git operations performed during Phase 6 closure resolution | Yes |

**Governance notes preserved from the closure package:**

- The Phase 6 decision package states that a **separate read-only final closure audit is required before formal Phase 6 closure**. This consolidated document preserves that recorded governance requirement; it does not perform or replace that audit.
- At the time of the Phase 6 closure records, Phase 7 was recorded as **not authorized or started**. Later-phase work and status are documented separately in the relevant phase documentation.
- The source closure package recorded files modified/created during its resolution:
  - Modified: `ai_training/training/config.json` (parameter accounting), `ai_training/training/validate_config.py` (parameter-count validation), and Phase 6 closure documentation.
  - Created: `ai_training/evaluation/tier2_tier3_evaluate.py`, `ai_training/evaluation/tier2_tier3_evaluation_results.json`, and `ai_training/training/post_training_evaluate.py`.

---

## 12. Artifacts, Code References, and Validation Entry Points

| Artifact / File | Purpose | Recorded Integrity / Notes |
|---|---|---|
| `ai_training/training/config.json` | Approved Phase 6 training configuration; parameter counts corrected; stage 2 preprocessing aligned with `[0,1]` | Validated by `validate_config.py`; contains configured augmentation not implemented by training script |
| `ai_training/training/train_phase6.py` | Training script implementing the first controlled run | Uses frozen MobileNetV2, lazy image loading, deterministic setup, class weights; augmentation not applied |
| `ai_training/training/validate_config.py` | Configuration validator | Enhanced with required parameter fields and arithmetic consistency checks; validated `CONFIG VALID` |
| `ai_training/training/acceptance_criteria.py` | Executable acceptance-criteria evaluator | Fail-closed checks; artifact SHA, input contract, class coverage, threshold checks; residual unapproved D4 fallback values noted in D3 |
| `ai_training/training/post_training_evaluate.py` | Post-training acceptance evaluation script | Created during Phase 6 resolution |
| `ai_training/training/reproducibility_test.py` | Limited-scope reproducibility smoke test | Small CNN, 96 images, 64×64 input; not production evidence |
| `ai_training/evaluation/tier2_tier3_evaluate.py` | Tier 2/Tier 3 leakage-controlled evaluation script | Created during Phase 6 resolution |
| `ai_training/evaluation/tier2_tier3_evaluation_results.json` | Tier 1/2/3 evaluation results | SHA-256 `8ba235ab97efe05040419e4f243ec6e2cbace136360a9a441b83d5481fe65b25` |
| `models/training_results.json` | Historical training results artifact | SHA-256 `387bafd5f2c8f8d6792eef57cad91d00ea0ab62681bdba112395619db00ff07a`; historical `train_time_seconds`, `final_train_loss`, `final_train_acc` are null |
| `models/best_model.keras` | Trained model checkpoint | 9,662,605 bytes; SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`; not tracked in Git / ignored by `models/**`; provision separately (P6-01) |
| `ai_training/dataset/split_manifest.json` | Accepted seed-42 split manifest | Read-only dataset artifact; unchanged |
| `ai_training/dataset/provenance.json` | Dataset provenance/license evidence | Source of D-07 dataset license/revision details |

**Validation entry points and assertions:**

- Configuration validation: `validate_config.py` — required fields present with correct types and arithmetic consistency (`CONFIG VALID`).
- Acceptance evaluation: `acceptance_criteria.py` — verify artifact SHA-256, class coverage, input contract, and thresholds with fail-closed behavior.
- Checkpoint verification: confirm loadability, `(None, 224, 224, 3)` input shape, `(None, 6)` output shape, parameter counts, finite probability output in `[0,1]` summing to approximately 1.
- Evaluation reporting: use the accepted test set for Tier 1 and report Tier 2/Tier 3 separately; never substitute filtered subsets for Tier 1.
- Reproducibility: follow M-5 only under separate authorization; do not treat the limited smoke test as MobileNetV2 production reproducibility evidence.

### 12.5 Model Provisioning and SHA-256 Checksum Verification

**Scope:** Internal team reference for obtaining and verifying the trained model artifact. No model download system is created or maintained by this documentation. Model weights are internal-use-only under D-07 and must not be redistributed without separate legal review and owner approval.

| Attribute | Value |
|-----------|-------|
| Expected artifact path | `models/best_model.keras` |
| Expected file size | 9,662,605 bytes |
| Expected SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| Git tracking | Not tracked; `models/**` is ignored by `.gitignore` |
| Redistribution | NOT APPROVED — owner/legal review required (D-07) |

#### Obtaining the Model

Team members must obtain `models/best_model.keras` through an approved internal source (e.g., internal artifact store, shared drive, or direct transfer from the owner). The file must not be downloaded from public sources or redistributed outside the project.

#### Verifying the SHA-256 Checksum (Windows PowerShell)

After obtaining `models/best_model.keras`, verify its integrity before use:

```powershell
# Calculate SHA-256 of the local file
$hash = Get-FileHash -Path "models\best_model.keras" -Algorithm SHA256
$hash.Hash
```

Expected output:

```
D5E4CCA1B9F8FEDCE06E399C43AAC658C40ED7DF3D5CCDA058053995BBA5F86A
```

Compare the output against the expected SHA-256:

```
d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a
```

#### If the File Is Missing or Checksum Does Not Match

- **Missing file:** Do not proceed with evaluation or inference. Obtain the artifact from the approved internal source.
- **Checksum mismatch:** Do not use the artifact. The file may be corrupted, tampered with, or from a different version. Re-obtain from the approved internal source and re-verify.
- **Unverified artifact:** Never use a model artifact whose SHA-256 has not been verified against the expected value above.

#### Licensing Restrictions

- Model weights are **internal-use-only** under D-07.
- No redistribution of trained model weights without separate legal review and owner approval.
- No public export or sharing of model artifacts.

---

## 13. Earlier Resolution Pass — Pre-Closure Technical Record (HEAD `547e227...`)

> **Scope note:** The sections below preserve content from the earlier Phase 6 resolution pass, when the repository HEAD was `547e2275fe61be146988aabfaef816a94edff0a5` and Phase 6 was recorded as NOT READY with all owner decisions pending. This content is retained for historical traceability. It does not override the closure record in Sections 1–12, which documents the completed first controlled training run under HEAD `88b656f...`. No pending decision in this section is converted to approved status.

### 13.1 Technical Issue Resolutions (Earlier Resolution Pass)

Six technical issues were identified and resolved during the earlier resolution pass. Each is documented with root cause, correction, source files, before/after values, and verification evidence. No full training was started, no dataset artifacts were modified, and no owner approval gates were bypassed.

#### Issue 1: CPU Training-Time Calculation Errors — RESOLVED

**Root cause:** In `ai_training/training/cpu_benchmark.py`, the extrapolation arithmetic contained two compounding bugs:

1. **Double division by epochs:** `samples_per_second = len(X_train) * EPOCHS / train_time` already computes overall throughput (images/second across all epochs). Then `images_per_second_per_epoch = samples_per_second / EPOCHS` divided by EPOCHS again, artificially reducing throughput by 3×.
2. **Double multiplication by epochs:** `estimated_full_train_seconds = FULL_TRAIN_IMAGE_COUNT / images_per_second_per_epoch * FULL_TRAIN_EPOCHS` used the corrupted throughput and multiplied by epochs a second time.

**Correction applied** (`ai_training/training/cpu_benchmark.py`):

```python
steps_per_epoch = FULL_TRAIN_IMAGE_COUNT // BATCH_SIZE
training_throughput = len(X_train) * EPOCHS / train_time  # images/second
time_per_full_epoch = FULL_TRAIN_IMAGE_COUNT / training_throughput
estimated_full_train_seconds = time_per_full_epoch * FULL_TRAIN_EPOCHS
```

**Before/after values (independently verified):**

| Metric | Before (buggy) | After (corrected) |
|---|---|---|
| Training throughput | 28.2 images/sec | 69.5 images/sec |
| Steps per epoch (batch=32) | 204 | 204 |
| Est. time per full epoch | — | 94.2 seconds |
| Est. full training (50 epochs) | 11,618.3 sec (193.6 min) | 4,711.6 sec (78.5 min) |
| Alternative contradictory figure | 450 sec / 7.5 min | N/A (eliminated) |

**Verification:** Benchmark executed on 96 images (20/class × 6 classes), 3 epochs, batch 32. Measured training time: 4.15 seconds. Throughput = 96 × 3 / 4.15 = 69.5 images/sec. Extrapolated full training = 6,546 / 69.5 × 50 = 4,711.6 seconds (78.5 minutes). All figures are internally consistent and labeled as extrapolation from a small benchmark.

**Remaining limitation:** Extrapolation assumes linear scaling and ignores data loading overhead, hardware variation, and model architecture differences between the small benchmark CNN and MobileNetV2.

#### Issue 2: Bootstrap Component Accounting Bug — RESOLVED

**Root cause:** In `ai_training/training/reproducibility.py`, the singleton count computation used a set difference that was always empty because `build_connected_components` places every test image in exactly one component (size 1 for isolated images, size > 1 for connected groups).

**Correction applied** (`ai_training/training/reproducibility.py`):

```python
multi_components = [c for c in components if len(c) > 1]
singleton_components = [c for c in components if len(c) == 1]
n_singleton_test = len(singleton_components)
images_in_multi = sum(len(c) for c in multi_components)
total_accounted = images_in_multi + n_singleton_test
assert total_accounted == len(test_images)
```

**Before/after values (independently verified):**

| Metric | Before (buggy) | After (corrected) |
|---|---|---|
| Total components | 1,257 | 1,257 |
| Multi-image components | 48 | 48 |
| Singleton components | 0 (bug) | 1,209 |
| Images in multi-components | 194 | 194 |
| Total test images accounted | 194 (unverified) | 1,403 ✅ |
| Component size range | [2, 50] | [2, 50] |
| Mean component size | 4.0 | 4.0 |
| Bootstrap resamples | 200 | 200 |
| Mean unique images per resample | 887.9 | 887.9 |
| Bootstrap std | 31.6 | 31.6 |
| 95% CI for unique image count | [825.9, 938.0] | [825.9, 938.0] |

**Verification:** All 1,403 test images accounted for exactly once: 194 images in 48 multi-image components + 1,209 singleton components = 1,257 total components = 1,403 images. Assertion `total_accounted == len(test_images)` passes.

**Remaining limitation:** Component detection uses perceptual average-hash similarity (8×8 hash, Hamming distance ≤ 3), not verified biological leaf identity. Bootstrap CIs reflect sampling variability only, not biological leakage or label error.

#### Issue 3: Pair Accounting — 4,121 vs 4,252 Reconciliation — RESOLVED (No Discrepancy)

**Finding:** The two cross-split pair totals refer to **different splits**, not the same artifact:

| Split | Source artifact | Cross-split pairs | Status |
|---|---|---|---|
| Accepted seed-42 split | `ai_training/dataset/near_duplicate_pairs.json` | 4,252 | Accepted, verified |
| B1 proposed leaf-aware split | `ai_training/proposals/leaf_aware_split/comparison_report.json` | 4,121 | Proposed, not applied |

**Internal consistency verification:**
- Accepted: same_class_cross_split (3,038) + cross_class_cross_split (1,214) = 4,252 ✅
- Accepted breakdown: train_validation (1,913) + train_test (1,898) + validation_test (441) = 4,252 ✅
- B1 breakdown: train_test (1,866) + train_validation (1,883) + validation_test (372) = 4,121 ✅

**Conclusion:** No discrepancy exists. B1 remains an isolated, unapproved proposal (`proposal_only: true`, `applied: false`). It has not been applied to any dataset artifact.

#### Issue 4: Repository-State Consistency — RESOLVED

**Finding:** Earlier reports contained a contradiction: claiming "read-only investigation with no permanent modifications" while also listing files as "modified during this task."

**Resolution:** Git status confirmed:
- **3 pre-existing tracked modifications** (present before the resolution): `backend/tests/test_config.py`, `data-and-model.md`, `development-roadmap.md`
- Changes were within `ai_training/training/`, an untracked directory (not modifications to pre-existing tracked files)
- `development-roadmap.md` and `gitlog.txt` were untouched
- No Git operations performed (no commit, push, merge, rebase, stash, or reset)
- Temporary investigation scripts (`check_comparison.py`, `check_split.py`) were created and deleted during the session

#### Issue 5: Acceptance Evaluator Correctness — RESOLVED

**Root causes found and fixed:**

1. **`compute_brier_score` lacked input validation:** Did not validate that probabilities are in [0,1], vectors sum to 1, labels are valid class indices, or vectors have consistent length.
2. **`evaluate_acceptance` had no exception handling:** If any check function raised an exception, the entire evaluator would crash instead of reporting a failure.

**Corrections applied:**
1. Added comprehensive input validation to `compute_brier_score` (`ai_training/training/acceptance_criteria.py:43-96`): probability values in [0,1], vectors sum to 1.0 (tolerance 1e-6), valid class indices, consistent vector lengths.
2. Added fail-closed exception handling in `evaluate_acceptance` (`ai_training/training/acceptance_criteria.py:157-252`): each check wrapped in try/except, exceptions recorded as failures, evaluator never crashes on individual check failures.
3. Added regression test `test_brier_score_invalid_probabilities` covering: probability > 1, probability < 0, probabilities not summing to 1, label out of range, inconsistent vector lengths.
4. Fixed test data in `test_evaluate_acceptance_full` (probabilities now sum to 1.0).
5. Removed duplicate `test_empty_input_arrays` function body.

**Verification:** All 21 test functions in `test_acceptance_criteria.py` pass, including the new regression test.

#### Issue 6: Reproducibility Claims Review — VERIFIED (No Corrections Needed)

**Finding:** The reproducibility script (`ai_training/training/reproducibility.py`) correctly distinguishes small smoke-test determinism from production training reproducibility. All claims are properly labeled as proposed and unapproved.

**Documented limitations:**
- Smoke test uses 96 images (20/class × 6 classes), small model (16→32 conv filters, 64-unit dense head)
- Only 2 runs performed (not 4 as proposed)
- CPU only
- Tolerance ±0.02 macro-F1 proposed but not owner-approved
- No claim of production-level reproducibility

**Observed smoke test results (from prior verified execution):**

| Run | Val Loss | Val Acc | Model Hash |
|---|---|---|---|
| Run 1 (seed=42) | 2.239378 | 0.125000 | 72dbf87d... |
| Run 2 (seed=42) | 2.239378 | 0.125000 | 72dbf87d... |

- Val loss match: True (identical to 6 decimal places)
- Val acc match: True (identical to 6 decimal places)
- Model hash match: True (identical SHA-256)

**Why two identical smoke runs do not establish full production reproducibility:** Small model, small dataset, only 2 runs, CPU-only environment, and no production architecture (MobileNetV2) involved. Full reproducibility verification requires 4 runs on the production model with owner-approved tolerance.

---

### 13.2 Risk Register (R-01 through R-07)

| Risk ID | Title | Likelihood | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| R-01 | CPU training time extrapolation may be inaccurate | High | Medium | Treat 4,711.6 seconds (78.5 min) as planning estimate only; monitor actual epoch time during early training | Open |
| R-02 | Bootstrap component grouping does not reflect biological identity | Medium | Medium | Document limitation; use bootstrap CIs as sampling-variability bounds only; curator review (D-05) for high-confidence pairs | Open |
| R-03 | Test set leakage through tuning | Low | High | Strict test-set protection rules (zero tuning, single evaluation, no preprocessing fitting on test); documented audit trail | Open |
| R-04 | Unresolved curator issues affect label quality | Medium | Medium | Complete D-05 and D-06 before final evaluation; document all unresolved issues; sensitivity analysis | Open |
| R-05 | License incompatibility for redistribution | Medium | High | Complete D-07 legal review before any redistribution; treat all weights as internal-use-only until cleared | Open |
| R-06 | TensorFlow version mismatch (2.15.1 vs proposed 2.15.0) | Low | Medium | Approve exact versions (M-2); test training with approved versions; document version used | Open |
| R-07 | Small smoke test does not establish production reproducibility | High | Medium | Execute full reproducibility protocol (4 runs, production model) after M-5 approval; do not extrapolate smoke results | Open |

---

### 13.3 Future Training Verification Checklist

**Scope note:** This checklist is for **future** training execution after owner approvals (M-1, M-2, M-3, M-4, M-5, D-05, D-06, D-09) are granted. It does not authorize or require retraining now.

#### Pre-Training Verification

| # | Check | Expected | Source |
|---|---|---|---|
| 3.1.1 | Branch is `backup/pre-flutter-development` | `backup/pre-flutter-development` | `git rev-parse --abbrev-ref HEAD` |
| 3.1.2 | HEAD is `48429bbe588f2e0c524e96b21f6c4e9a18c4e7b9` | `48429bbe588f2e0c524e96b21f6c4e9a18c4e7b9` | `git rev-parse HEAD` |
| 3.1.3 | No staged changes | Zero staged changes | `git diff --cached` |
| 3.1.4 | `development-roadmap.md` untouched | Not modified | `git diff -- development-roadmap.md` |
| 3.1.5 | `gitlog.txt` untouched | Not modified | `git diff -- gitlog.txt` |
| 3.2.1 | Total images in manifest | 9,350 | `ai_training/dataset/manifest.json` |
| 3.2.2 | Train split size | 6,546 | `ai_training/dataset/split_manifest.json` |
| 3.2.3 | Validation split size | 1,401 | `ai_training/dataset/split_manifest.json` |
| 3.2.4 | Test split size | 1,403 | `ai_training/dataset/split_manifest.json` |
| 3.2.5 | Train/Validation overlap | 0 | Split integrity check |
| 3.2.6 | Train/Test overlap | 0 | Split integrity check |
| 3.2.7 | Validation/Test overlap | 0 | Split integrity check |
| 3.2.8 | Split seed | 42 | `ai_training/dataset/split_manifest.json` |
| 3.2.9 | Split ratios | 0.7 / 0.15 / 0.15 | `ai_training/dataset/split_manifest.json` |
| 3.2.10 | Group-based split | true | `ai_training/dataset/split_manifest.json` |
| 3.2.11 | B1 proposal NOT applied | `applied: false` | `ai_training/proposals/leaf_aware_split/proposed_split_manifest.json` |

**Verification command:** `python ai_training/training/reproducibility.py` — Expected: all split integrity checks PASS.

#### Class Count Verification

| Class | Train | Validation | Test | Total |
|---|---|---|---|---|
| Bacterial_spot | 1,519 | 296 | 312 | 2,127 |
| Early_blight | 683 | 160 | 157 | 1,000 |
| Late_blight | 1,330 | 288 | 291 | 1,909 |
| Leaf_Mold | 664 | 141 | 147 | 952 |
| Septoria_leaf_spot | 1,261 | 260 | 250 | 1,771 |
| healthy | 1,089 | 256 | 246 | 1,591 |
| **Total** | **6,546** | **1,401** | **1,403** | **9,350** |

**Verification command:** `python ai_training/training/validate_config.py` — Expected: `CONFIG VALID: All required fields present with correct types`.

#### Configuration Approval (Blocker — Do Not Proceed Without)

| # | Check | Required |
|---|---|---|
| 3.4.1 | Training configuration owner-approved | Signed off (M-1) |
| 3.4.2 | Dependency versions owner-approved | Signed off (M-2) |
| 3.4.3 | Acceptance criteria owner-approved | Signed off (M-4) |
| 3.4.4 | Reproducibility protocol owner-approved | Signed off (M-5) |
| 3.4.5 | D-09 Phase 6 training authorization granted | Explicit approval |

#### Training Execution Verification

| # | Check | Value |
|---|---|---|
| 4.1.1 | Architecture | MobileNetV2 alpha=1.0 |
| 4.1.2 | Input shape | [224, 224, 3] RGB |
| 4.1.3 | Backbone trainable | false (frozen) |
| 4.1.4 | Head architecture | GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax) |
| 4.1.5 | Optimizer | Adam, lr=1e-4 |
| 4.1.6 | LR schedule | ReduceLROnPlateau (factor=0.5, patience=5, min_lr=1e-7) |
| 4.1.7 | Batch size | 32 |
| 4.1.8 | Max epochs | 50 |
| 4.1.9 | Early stopping | val_loss, patience=10, restore_best_weights=true |
| 4.1.10 | Loss function | categorical_crossentropy |
| 4.1.11 | Data usage | Accepted seed-42 split only |
| 4.1.12 | B1 proposal | NOT USED |

#### Post-Training Evaluation Verification

**Test set protection:** Test set never used for training, tuning, model selection, or iteration. Preprocessing fitted on training data only. Test set evaluated once.

**Acceptance criteria (proposed, require M-4 approval):**

| # | Check | Proposed Target |
|---|---|---|
| 5.2.1 | Macro F1 | ≥ 0.80 |
| 5.2.2 | Per-class F1 (min) | ≥ 0.70 |
| 5.2.3 | Overall accuracy | ≥ 0.82 |
| 5.2.4 | Brier score | ≤ 0.15 |
| 5.2.5 | Class coverage | All 6 classes |
| 5.2.6 | Input contract | (1, 224, 224, 3) |
| 5.2.7 | Artifact integrity | SHA-256 matches |

**Note:** All targets above are PROPOSED and require owner approval (M-4). Do not treat them as pass/fail until approved.

#### Reproducibility Verification (Requires M-5 Approval)

| # | Check | Proposed Value |
|---|---|---|
| 6.1 | Random seed | 42 |
| 6.2 | Deterministic operations | `tf.config.experimental.enable_op_determinism()` |
| 6.3 | Number of runs | 4 (1 original + 3 retrain) |
| 6.4 | Tolerance | ±0.02 macro-F1 |
| 6.9 | max(F1) - min(F1) ≤ tolerance | Yes/No |

**Verification command:** `python ai_training/training/reproducibility_test.py` — CPU smoke test (96 images, small model). Full reproducibility requires 4 runs on production MobileNetV2 model.

#### Artifact and Evidence Checklist

| # | Artifact | Location | Required |
|---|---|---|---|
| 7.1 | Model artifact (.keras) | `models/` | Yes |
| 7.2 | Model SHA-256 checksum | Metadata file | Yes |
| 7.3 | Training history | Logs/metrics file | Yes |
| 7.4 | Configuration used | `config.json` (owner-approved) | Yes |
| 7.5 | Class weights | Metadata | Yes |
| 7.6 | Data augmentation parameters | Metadata | Yes |
| 7.7 | Hardware/environment info | Metadata | Yes |
| 7.8 | Random seed | Metadata | Yes |
| 7.9 | Evaluation results | Metrics report | Yes |
| 7.10 | Bootstrap results | Audit output | Yes |
| 7.11 | Failure analysis | Report (if applicable) | Yes |

#### Test Execution and Expected Results

**Acceptance criteria tests** (`ai_training/training/test_acceptance_criteria.py`):

**Command:** `python ai_training/training/test_acceptance_criteria.py`

**Expected output:** All 21 test functions PASS.

| # | Test Function | Expected Result |
|---|---|---|
| 1 | test_compute_macro_f1 | PASS |
| 2 | test_compute_overall_accuracy | PASS |
| 3 | test_compute_brier_score | PASS |
| 4 | test_brier_score_invalid_probabilities | PASS |
| 5 | test_check_macro_f1 | PASS |
| 6 | test_check_per_class_f1 | PASS |
| 7 | test_check_overall_accuracy | PASS |
| 8 | test_check_brier_score | PASS |
| 9 | test_check_class_coverage | PASS |
| 10 | test_check_input_contract | PASS |
| 11 | test_check_artifact_integrity | PASS |
| 12 | test_artifact_integrity_missing_file | PASS |
| 13 | test_wrong_checksum | PASS |
| 14 | test_evaluate_acceptance_full | PASS |
| 15 | test_evaluate_acceptance_failures | PASS |
| 16 | test_evaluate_acceptance_invalid_probabilities | PASS |
| 17 | test_proposed_d4_targets | PASS |
| 18 | test_invalid_probability_vectors | PASS |
| 19 | test_empty_input_arrays | PASS |
| 20 | test_class_order_validation | PASS |
| 21 | test_threshold_boundary | PASS |

**Reproducibility script** (`ai_training/training/reproducibility.py`):

**Command:** `python ai_training/training/reproducibility.py`

**Expected output:** All split integrity checks PASS; configuration valid; bootstrap accounting shows 1,403 images accounted.

**Configuration validator** (`ai_training/training/validate_config.py`):

**Command:** `python ai_training/training/validate_config.py`

**Expected output:** `CONFIG VALID: All required fields present with correct types`

**Commands to run:**

```bash
# From repository root D:\PROJECTS\AgriScan

# 1. Verify split integrity and bootstrap accounting
python ai_training/training/reproducibility.py

# 2. Validate training configuration
python ai_training/training/validate_config.py

# 3. Run acceptance criteria tests
python ai_training/training/test_acceptance_criteria.py

# 4. Run CPU benchmark (planning estimate only)
python ai_training/training/cpu_benchmark.py

# 5. Generate evaluation audit (proposal-only, does not approve B1)
python ai_training/evaluation/build_evaluation_audit.py
```

**Note:** Command 5 generates `proposed_evaluation_audit.json` but does not approve or apply B1. The audit remains `proposal_only: true`, `approved: false`.

#### Failure Handling

| Failure Type | Action |
|---|---|
| Split overlap detected | STOP. Do not proceed. Investigate split manifest. |
| Class count mismatch | STOP. Do not proceed. Verify manifest vs config. |
| Configuration validation fails | STOP. Fix config.json and re-validate. |
| Acceptance test fails | Document failure. Do not proceed to training until resolved. |
| Bootstrap accounting mismatch | STOP. Debug component algorithm. |
| Reproducibility tolerance exceeded | Document deviation. Investigate source of non-determinism. |
| Test set used for tuning | STOP. This invalidates evaluation. Restart with clean test set. |

#### Sign-Off Template

```
Verification Checklist Sign-Off

Repository: D:\PROJECTS\AgriScan
Branch: backup/pre-flutter-development
HEAD: 48429bbe588f2e0c524e96b21f6c4e9a18c4e7b9
Date: _______________

Section 3 (Pre-Training):  ☐ Complete  ☐ Incomplete
Section 4 (Training Execution):  ☐ Complete  ☐ Incomplete  ☐ Not started
Section 5 (Post-Training Evaluation):  ☐ Complete  ☐ Incomplete  ☐ Not started
Section 6 (Reproducibility):  ☐ Complete  ☐ Incomplete  ☐ Not started
Section 7 (Artifacts):  ☐ Complete  ☐ Incomplete  ☐ Not started

All tests passed:  ☐ Yes  ☐ No (document failures below)
All owner approvals obtained:  ☐ Yes  ☐ No

Failures/blockers:
________________________________________________
________________________________________________

Verified by: ________________________
Role: ________________________
Signature: ________________________
Date: ________________________

Note: Phase 6 remains NOT READY until D-09 is granted and all checklist sections are complete.
```

---

### 13.4 Review Cadence and Decision Records

| Review Type | Frequency | Participants |
|---|---|---|
| Decision register review | Weekly (or before any phase transition) | Project owner, ML lead, data curator |
| Risk assessment | Before each training run | ML lead |
| Curator review (D-05) | As needed, before final evaluation | Data curator, source owner |
| Legal review (D-07) | Before any redistribution | Owner, legal counsel |

**Decision Register Sign-Off Template:**

```
Decision Register Sign-Off

Repository: D:\PROJECTS\AgriScan
Branch: backup/pre-flutter-development
HEAD: 48429bbe588f2e0c524e96b21f6c4e9a18c4e7b9
Date: _______________

The following decisions have been reviewed:

D-05 Curator review:  ☐ Approved  ☐ Pending  ☐ Not applicable
D-06 Source-map confirmation:  ☐ Approved  ☐ Pending  ☐ Not applicable
D-07 Legal/ShareAlike review:  ☐ Approved  ☐ Pending  ☐ Not applicable
D-09 Phase 6 training authorization:  ☐ Approved  ☐ Pending  ☐ Not applicable
M-1 Training configuration:  ☐ Approved  ☐ Pending  ☐ Not applicable
M-2 Dependency versions:  ☐ Approved  ☐ Pending  ☐ Not applicable
M-3 Legal/licensing:  ☐ Approved  ☐ Pending  ☐ Not applicable
M-4 Acceptance criteria:  ☐ Approved  ☐ Pending  ☐ Not applicable
M-5 Reproducibility protocol:  ☐ Approved  ☐ Pending  ☐ Not applicable

Authorized by: ________________________
Role: ________________________
Signature: ________________________
Date: ________________________

Note: No training may begin until D-09 is marked Approved.
```

---

### 13.5 Complete Source Artifact SHA-256 and Size Inventory

| Artifact | Path | SHA-256 | Size (bytes) |
|---|---|---|---|
| Manifest | `ai_training/dataset/manifest.json` | `76c4ff28f243296f518e84c19114658f8863ff8a2de618f70263f1a0e4b5be94` | 4,929,276 |
| Split manifest | `ai_training/dataset/split_manifest.json` | `8271a17418134b8575d033f20b3be8017130f582b23f959dbcdaf3075a3c775e` | 988,612 |
| Near-duplicate pairs | `ai_training/dataset/near_duplicate_pairs.json` | `e5d7083a08ed9293e0c36d0af166200d3562d2464a30277096f94fecc16bdff7` | 4,131,624 |
| Near-duplicate report | `ai_training/dataset/near_duplicate_report.json` | `deea5700b1bcf4860c105be57deec10db20671010390b2cc001096cb847b4a09` | 2,772 |
| Duplicate report | `ai_training/dataset/duplicate_report.json` | `7bab25caf2fce715c011f4c4388ddbcc472f7bd17b77ef293e4a2a8726cbd19b` | 10,211 |
| Proposed split manifest (B1) | `ai_training/proposals/leaf_aware_split/proposed_split_manifest.json` | `bc950e7f6c58b155b6b0f3087fe3aafcc0478d6dcd7444c41e7e72ed280bd9d8` | 981,395 |
| Leaf groups (B1) | `ai_training/proposals/leaf_aware_split/leaf_groups.json` | `4f158bb7a8301b81b27c5b5f1c196b6afeafdd2895006b5acf34cf87b551ef0c` | 3,301,826 |
| Cross-split groups (B1) | `ai_training/proposals/leaf_aware_split/cross_split_verified_leaf_groups.json` | `1fb1d23366c1e9c0907d974c6b4a71e715f79422f51c4aba60d7debb215d401d` | 1,193,963 |
| Leaf map snapshot (B1) | `ai_training/proposals/leaf_aware_split/leaf_map_snapshot.json` | `3b4b253683c6911744959a3870a92509b1faa1ee34e9f8585e21d0fe6337a25b` | 2,429,879 |
| Comparison report (B1) | `ai_training/proposals/leaf_aware_split/comparison_report.json` | `f3af1e0fec73fd4cffb0e1da39b839d98be82ce847c5258a80d607a0b0a999a0` | 30,201 |
| B1 report | `ai_training/proposals/leaf_aware_split/B1_report.md` | `60da3c04508ec9928d4f82d191a2eb230a5144363aa1f01a167e41b98461601a` | 12,328 |

**Evaluation artifacts:**

| Artifact | Path | Status |
|---|---|---|
| Proposed evaluation policy | `ai_training/evaluation/proposed_evaluation_policy.json` | `approved: false`, `proposal_only: true` |
| Proposed evaluation audit | `ai_training/evaluation/proposed_evaluation_audit.json` | `approved: false`, `proposal_only: true` |
| Tier 2/3 evaluation results | `ai_training/evaluation/tier2_tier3_evaluation_results.json` | `8ba235ab97efe05040419e4f243ec6e2cbace136360a9a441b83d5481fe65b25`, 8,632 bytes |
| Training results | `models/training_results.json` | `387bafd5f2c8f8d6792eef57cad91d00ea0ab62681bdba112395619db00ff07a`, 1,612 bytes |
| Model checkpoint | `models/best_model.keras` | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`, 9,662,605 bytes |

---

### 13.6 Training Execution Workflow (11 Steps)

1. Load `config.json` (owner-approved version)
2. Initialize MobileNetV2 backbone with pretrained weights (if licensed and approved)
3. Freeze backbone (`trainable=False`)
4. Add classification head: GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax)
5. Compile with Adam optimizer, lr=1e-4, categorical crossentropy loss
6. Set up ReduceLROnPlateau and early stopping callbacks
7. Compute class weights from accepted training counts
8. Apply data augmentation (horizontal flip, rotation ±15°, zoom ±10%, shift ±10%) — **Note: augmentation configured in config.json but not yet implemented in training script (Deviation D1)**
9. Train for up to 50 epochs with early stopping
10. Save best checkpoint by validation loss
11. Export final model artifact with metadata, checksum, and provenance

---

### 13.7 Validation and Test-Set Protection Rules

**Validation set (1,401 images) may be used for:**
- Model selection (choosing best epoch via early stopping)
- Hyperparameter tuning (learning rate, batch size, augmentation parameters)
- Class weight calibration
- Decision threshold exploration

**Constraint:** Any validation-set usage must be documented. The validation set is not held-out; it is part of the model development loop.

**Test set (1,403 images) protection rules:**

| Rule | Description |
|---|---|
| No training | Test images never used for model training |
| No tuning | Test images never used for hyperparameter tuning |
| No model selection | Test images never used to choose between models |
| No iteration | No test-set-based iteration that could leak information |
| Single evaluation | Test set evaluated once, after training and validation are complete |
| No preprocessing fitting | Preprocessing statistics fitted on training data only |

**Zero-overlap guarantee:** Verified that test set has zero overlap with train and validation sets (from `split_manifest.json`).

---

### 13.8 Mandatory, Recommended, and Pending Requirement Classifications

**Mandatory (must be done before training):**

1. Owner approval of training configuration (M-1)
2. Dependency version approval (M-2)
3. Legal/licensing review (M-3)
4. Acceptance criteria approval (M-4)
5. Reproducibility protocol approval (M-5)
6. Phase 6 training authorization (D-09)
7. Test set protection (zero overlap, no tuning)
8. Fail-closed acceptance evaluation
9. Artifact checksum preservation

**Recommended (best practice, not mandatory):**

1. Component-level bootstrap for test-set coverage analysis
2. Companion evaluation reports per `proposed_evaluation_policy.json`
3. Per-class confidence intervals
4. Failure analysis on misclassified images
5. Multiple training runs for reproducibility

**Pending owner decisions (cannot proceed without):**

| Decision | ID | Responsible | Blocks |
|---|---|---|---|
| Phase 6 training authorization | D-09 | Project owner | All training |
| Legal/ShareAlike review | D-07 | Owner + legal | Weight redistribution |
| Curator review of pairs/conflicts | D-05 | Data curator | Label confidence |
| Source-map confirmation RS_Erly.B 6341 | D-06 | Source-map owner | Single image impact |
| Training configuration approval | M-1 | Owner / ML lead | Training implementation |
| Acceptance criteria approval | M-4 | Owner / ML lead | Model acceptance review |
| Reproducibility tolerance approval | M-5 | Owner / ML lead | Reproducibility verification |
| Dependency version approval | M-2 | Project owner | Training implementation |
| Pretrained weight source approval | — | Project owner | Model training |

---

---

*This document is the consolidated Phase 6 reference. It records the completed first controlled MobileNetV2 training run, owner-approved decisions, checkpoint acceptance as a research baseline with documented deviations, evaluation results, licensing restrictions, reproducibility guidance, and open follow-ups. Sections 13.1–13.8 preserve the earlier pre-closure resolution record (HEAD `547e227...`) for historical traceability; no pending decision in those sections is converted to approved status. No code, tests, configuration, dependencies, data, splits, models, or Git state were changed during this documentation consolidation.*
