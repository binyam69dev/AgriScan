# AgriScan Phase 6 — Model Training and Evaluation

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `88b656f5fceb8a1db99fef83a0eacedaac6284fd`
**Date:** 2026-12-27
**Status:** Completed — research baseline accepted with documented deviations

---

## 1. Overview

Phase 6 performed CPU training of a MobileNetV2 model (alpha=1.0, backbone frozen) for six-class tomato leaf classification on the accepted seed-42 PlantVillage split. The training configuration was owner-approved (M-1), the training run was owner-authorized (D-09), and acceptance was evaluated against owner-approved provisional M-4 criteria.

The resulting checkpoint is accepted as a **research baseline with documented deviations**. It is **not** field-ready, not production-ready, and not fully compliant with the originally approved training protocol. Formal closure decisions are recorded separately in `FINAL_PHASE_6_DECISION_PACKAGE.md`.

---

## 2. Owner Decisions

### 2.1 D-09 — Training Authorization

| Attribute | Value |
|---|---|
| Decision ID | D-09 |
| Title | Phase 6 training authorization |
| Responsible reviewer | Project owner |
| Status | **Completed** — first controlled training run explicitly authorized by owner and executed |
| Scope | First controlled MobileNetV2 production training run only |
| Boundary | Any additional training requires separate explicit owner approval |

### 2.2 M-1 — Training Configuration Approval

| Attribute | Value |
|---|---|
| Decision ID | M-1 |
| Title | Training configuration approval |
| Responsible reviewer | Project owner / ML lead |
| Status | **Approved** |

### 2.3 M-4 — Acceptance Criteria Approval (Provisional)

| Attribute | Value |
|---|---|
| Decision ID | M-4 |
| Title | Model acceptance criteria |
| Responsible reviewer | Project owner / ML lead |
| Status | **Approved** (provisional thresholds) |

---

## 3. Approved Training Configuration

| Parameter | Approved Value |
|---|---|
| Architecture | MobileNetV2 alpha=1.0 |
| Input shape | 224×224×3 RGB |
| Backbone trainable | false (frozen) |
| Head architecture | GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax) |
| Total parameters | 2,265,670 |
| Trainable parameters | 7,686 |
| Non-trainable parameters | 2,257,984 |
| Optimizer | Adam, learning rate 1e-4 |
| Loss function | Categorical cross-entropy |
| Batch size | 32 |
| Max epochs | 50 |
| Early stopping | val_loss, patience=10, restore_best_weights=true |
| Learning rate schedule | ReduceLROnPlateau (factor=0.5, patience=5, min_lr=1e-7) |
| Random seed | 42 |
| Data usage | Accepted seed-42 split only (train 6,546 / val 1,401 / test 1,403) |
| B1 proposal | NOT USED — isolated proposal only |
| Deterministic operations | `tf.config.experimental.enable_op_determinism()` enabled |

---

## 4. Dataset and Split

### 4.1 Accepted Seed-42 Split Integrity

| Split | Images |
|---|---|
| Train | 6,546 |
| Validation | 1,401 |
| Test | 1,403 |
| Total | 9,350 |

| Check | Result |
|---|---|
| Train/Validation overlap | 0 |
| Train/Test overlap | 0 |
| Validation/Test overlap | 0 |
| B1 proposal applied | No (isolated, unauthorized) |

### 4.2 Class Distribution — Training Set

| Class | Train Count |
|---|---|
| Bacterial_spot | 1,519 |
| Early_blight | 683 |
| Late_blight | 1,330 |
| Leaf_Mold | 664 |
| Septoria_leaf_spot | 1,261 |
| healthy | 1,089 |

### 4.3 Near-Duplicate Pair Analysis

| Category | Count |
|---|---|
| Total near-duplicate pairs | 8,922 |
| Cross-split pairs | 4,252 |
| Same-class cross-split pairs | 3,038 |
| Cross-class cross-split pairs | 1,214 |
| Same-split pairs | 4,670 |

### 4.4 Biological Identity Status (Test Set)

| Category | Count | Percentage |
|---|---|---|
| Test images with verified leaf identity | 1,028 | 73.3% |
| Test images with unresolved biological identity | 375 | 26.7% |
| Total test images | 1,403 | 100.0% |

Unresolved biological identities: 2,353 images (25.2% of full dataset). These may introduce label noise.

---

## 5. Training Execution Summary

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
| Data augmentation | **NOT implemented** (see Deviation 1) |

### Training Evidence Completeness

| Evidence Item | Status |
|---|---|
| Model checkpoint (.keras) with SHA-256 | Present |
| Training history (per-epoch loss/metrics) | Not persisted (null in results) |
| Configuration used | Recorded |
| Random seed and determinism settings | Recorded |
| Hardware/environment information | Not recorded |
| Class weights and augmentation parameters | Partial (augmentation not implemented) |
| Evaluation results | Recorded |
| Bootstrap component accounting | Not recorded in results |
| Near-duplicate pair analysis | Not recorded in results |

**Note:** Training time and final training loss/accuracy were computed in code but not persisted to `models/training_results.json`. These are null values — no measured runtime is reported.

---

## 6. Model Checkpoint

| Item | Value |
|---|---|
| Path | `models/best_model.keras` |
| SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| Size | 9,662,605 bytes |
| Architecture | MobileNetV2 alpha=1.0, backbone frozen |
| Classification head | GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax) |
| Total parameters | 2,265,670 |
| Trainable parameters | 7,686 |
| Non-trainable parameters | 2,257,984 |
| Input shape | (None, 224, 224, 3) |
| Output shape | (None, 6) |

### Checkpoint Integrity

- `.keras` archive opens and loads successfully via `keras.models.load_model()`
- Input shape verified: (None, 224, 224, 3)
- Output shape verified: (None, 6)
- Parameter counts verified: 2,265,670 total, 7,686 trainable, 2,257,984 non-trainable
- Inference smoke test passed: output finite, in [0,1], sums to approximately 1
- Checkpoint checkpoint corresponds to best validation-loss epoch (epoch 50)
- No unintended optimizer, architecture, or preprocessing mismatch detected

---

## 7. Evaluation Results by Tier

All results independently recomputed from the saved checkpoint on the held-out test set.

### 7.1 Tier 1 — Full Accepted Test Set (1,403 images)

| Metric | Value | M-4 Threshold | Pass? |
|---|---|---|---|
| Accuracy | 0.9145 | ≥ 0.78 | ✅ |
| Macro F1 | 0.9056 | ≥ 0.75 | ✅ |
| Brier score | 0.1376 | ≤ 0.20 | ✅ |
| Leaf_Mold F1 | 0.9128 | ≥ 0.60 | ✅ |
| Early_blight F1 | 0.7771 | ≥ 0.65 | ✅ |
| Bacterial_spot F1 | 0.9387 | ≥ 0.70 | ✅ |
| Late_blight F1 | 0.9193 | ≥ 0.70 | ✅ |
| Septoria_leaf_spot F1 | 0.8961 | ≥ 0.70 | ✅ |
| healthy F1 | 0.9899 | ≥ 0.70 | ✅ |

### 7.2 Tier 2 — Near-Duplicate-Controlled Subset (1,095 images)

Excludes test images with same-class train near-duplicate links at Hamming distance ≤ 3 (308 images excluded).

| Metric | Value | M-4 Threshold | Pass? |
|---|---|---|---|
| Accuracy | 0.8995 | ≥ 0.78 | ✅ |
| Macro F1 | 0.8976 | ≥ 0.75 | ✅ |
| Brier score | 0.1569 | ≤ 0.20 | ✅ |
| Leaf_Mold F1 | 0.9038 | ≥ 0.60 | ✅ |
| Early_blight F1 | 0.7846 | ≥ 0.65 | ✅ |
| Bacterial_spot F1 | 0.8971 | ≥ 0.70 | ✅ |
| Late_blight F1 | 0.9152 | ≥ 0.70 | ✅ |
| Septoria_leaf_spot F1 | 0.8972 | ≥ 0.70 | ✅ |
| healthy F1 | 0.9877 | ≥ 0.70 | ✅ |

### 7.3 Tier 3 — Verified-Identity Subset (1,028 images)

Only test images with verified source-map leaf identity (375 unresolved-identity images excluded).

| Metric | Value | M-4 Threshold | Pass? |
|---|---|---|---|
| Accuracy | 0.9027 | ≥ 0.78 | ✅ |
| Macro F1 | 0.8983 | ≥ 0.75 | ✅ |
| Brier score | 0.1567 | ≤ 0.20 | ✅ |
| Leaf_Mold F1 | 0.9220 | ≥ 0.60 | ✅ |
| Early_blight F1 | 0.7975 | ≥ 0.65 | ✅ |
| Bacterial_spot F1 | 0.9387 | ≥ 0.70 | ✅ |
| Late_blight F1 | 0.8603 | ≥ 0.70 | ✅ |
| Septoria_leaf_spot F1 | 0.8826 | ≥ 0.70 | ✅ |
| healthy F1 | 0.9888 | ≥ 0.70 | ✅ |

### 7.4 Per-Class Results — Tier 1

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Bacterial_spot | 0.9448 | 0.9327 | 0.9387 | 312 |
| Early_blight | 0.7371 | 0.8217 | 0.7771 | 157 |
| Late_blight | 0.9391 | 0.9003 | 0.9193 | 291 |
| Leaf_Mold | 0.9007 | 0.9252 | 0.9128 | 147 |
| Septoria_leaf_spot | 0.9129 | 0.8800 | 0.8961 | 250 |
| healthy | 0.9839 | 0.9959 | 0.9899 | 246 |

### 7.5 Acceptance Summary

**All owner-approved M-4 acceptance criteria pass on all three evaluation tiers.**

Each tier is reported separately. Metrics from Tier 2 or Tier 3 are not substituted for Tier 1.

---

## 8. Acceptance Criteria

### 8.1 Owner-Approved Provisional Thresholds (M-4)

| Metric | Threshold | Status |
|---|---|---|
| Macro F1 (held-out test) | ≥ 0.75 | Approved (provisional) |
| Overall accuracy | ≥ 0.78 | Approved (provisional) |
| Brier score | ≤ 0.20 | Approved (provisional) |
| Leaf_Mold F1 | ≥ 0.60 | Approved (provisional) |
| Early_blight F1 | ≥ 0.65 | Approved (provisional) |
| Other four classes F1 (each) | ≥ 0.70 | Approved (provisional) |

### 8.2 Stricter Proposed Evaluator Thresholds (NOT Owner-Approved)

The evaluator file `ai_training/training/acceptance_criteria.py` defines `PROPOSED_D4_TARGETS` with stricter values:
- Macro F1 ≥ 0.80
- Per-class F1 ≥ 0.70 (all classes)
- Overall accuracy ≥ 0.82
- Brier score ≤ 0.15

These are explicitly labeled "NOT owner-approved" in source code. They were applied by default in the evaluation orchestrator but are distinct from the owner-approved M-4 thresholds. The model passes both threshold sets. This is a procedural deviation only — no practical impact on the pass/fail outcome.

---

## 9. Deviations (Mandatory Register)

All five technical deviations are documented below. None were corrected during this documentation-only task.

### Deviation 1 — Data Augmentation Not Implemented

**Approved requirement:** `config.json` specifies horizontal flip, rotation ±15°, zoom ±10%, width shift ±10%, height shift ±10%.

**Actual implementation:** No augmentation layers, preprocessing layers, or augmentation transforms are applied in `train_phase6.py`. The docstring claims augmentation from config, but no augmentation code exists.

**Impact:** The model was trained without data augmentation, which may result in higher overfitting than intended. The checkpoint does not faithfully represent training under the approved configuration.

**Resolution:** Technically requires code changes and a separately authorized training run.

### Deviation 2 — Preprocessing Configuration Mismatch

**Configuration:** `config.json` specifies `divide_by_255` stage 1 ([0,1]) followed by `Rescaling` stage 2 (scale=2.0, offset=-1.0, output_range [-1,1]).

**Actual implementation:** Training and inference both use `/255.0` ([0,1]) only.

**Training/inference parity:** Preserved — both use [0,1] consistently.

**Configuration vs. implementation mismatch:** Config specifies [-1,1] rescaling; implementation uses [0,1]. MobileNetV2 pretrained weights expect [-1,1] inputs; training with [0,1] is a distribution shift.

**Resolution:** Correcting `config.json` alone would not change the model's actual training behavior. Changing inference to [-1,1] would break parity.

### Deviation 3 — Unapproved Stricter Evaluator Thresholds

The evaluator `acceptance_criteria.py` applies stricter proposed D4 targets by default (Macro F1 ≥ 0.80, per-class F1 ≥ 0.70 all classes, accuracy ≥ 0.82, Brier score ≤ 0.15) without owner authorization.

**Impact:** None on pass/fail — the model passes both owner-approved M-4 and stricter proposed thresholds. Procedural deviation only.

### Deviation 4 — Training Evidence Incompleteness

`models/training_results.json` contains null values for:
- `train_time_seconds` — computed in code but not persisted
- `final_train_loss` — available from training history but not stored
- `final_train_acc` — available from training history but not stored

**Distinction:** Missing documentation/post-processing, not missing training evidence. Training completed 50 epochs; validation and test metrics are recorded. No measured runtime is reported.

### Deviation 5 — Checkpoint Test Fixture Defect

`test_training.py` function `test_checkpoint_save_load()` references `tmp_path` without declaring it as a parameter, causing a `NameError`. This is a test-code defect only; the checkpoint is unaffected and verified intact.

---

## 10. Limitations and Restrictions

### Generalization Limitations

- Evaluation uses PlantVillage data and does **not** establish real-world outdoor performance
- Performance with different cameras, lighting, backgrounds, and field conditions is unverified
- Tier 2 and Tier 3 reduce but do not eliminate leakage
- 2,353 images (25.2% of dataset) have unresolved biological leaf identity, which may introduce label noise

### Licensing and Deployment Restrictions

- Dataset license: CC BY-SA 3.0 ShareAlike. Attribution required.
- Pretrained weights license: Unverified — CC BY-SA 3.0 ShareAlike inferred but no authoritative evidence
- **No redistribution** of datasets, trained weights, or model artifacts is authorized without separate legal review (D-07)
- Internal use only
- No production deployment or field diagnosis claims are authorized
- No model, dataset, or weights export/redistribution is authorized

### Training Authorization Boundaries

- D-09 authorized only the first controlled MobileNetV2 training run
- That run has completed
- No additional training runs are authorized
- Any further training requires a separate explicit owner decision

---

## 10. Related Documents

| Document | Purpose |
|---|---|
| `FINAL_PHASE_6_DECISION_PACKAGE.md` | Formal owner decision record and closure record |
| `ai_training/training/config.json` | Approved training configuration |
| `ai_training/training/train_phase6.py` | Training script (source) |
| `ai_training/training/acceptance_criteria.py` | Acceptance criteria evaluator |
| `ai_training/evaluation/tier2_tier3_evaluation_results.json` | Tier 1/2/3 evaluation results |
| `models/training_results.json` | Training results artifact |
| `models/best_model.keras` | Trained model checkpoint |

---

## 11. Phase 6 Closure Status

Phase 6 training is **closed**. The first authorized run completed and the checkpoint is accepted as a research baseline with documented deviations. **No additional training runs are authorized without a separate explicit owner decision.** Phase 7 is **not** authorized or started.

---

*This document records the completed first controlled MobileNetV2 training run, owner-approved decisions, checkpoint acceptance as a research baseline with documented deviations, and evaluation results. All deviations and limitations are explicitly documented. No code, tests, configuration, dependencies, data, splits, models, or Git state were changed during the creation of this document.*