# AgriScan — Dataset Preparation, Training, and Evaluation

## 1. Purpose

This document records the dataset provenance, preparation, model training workflow, evaluation results, known deviations, licensing, and limitations for the AgriScan tomato leaf disease classification project.

Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6. Real-model integration belongs to Phase 7.

## 2. Dataset Source and Scope

### Approved Dataset Baseline

| Attribute | Value |
|-----------|-------|
| Dataset | PlantVillage tomato leaf images |
| Source repository | `mohanty/PlantVillage` on Hugging Face |
| Source URL | https://huggingface.co/datasets/mohanty/PlantVillage |
| Approved revision | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |
| Archive | `data.zip` |
| Archive size | 2,184,723,441 bytes (~2.03 GB) |
| Archive SHA-256 | `fba30c6a7965e49be94b47a62f8aff6cfb1c35c27f475f22092b56db41745e84` |
| Archive location | `data/raw/data.zip` |
| Extracted location | `data/raw/extracted/` |
| Declared license | CC BY-SA 3.0 |

### Six Canonical Classes (Retained)

| Archive class name | Canonical class name | Image count |
|-------------------|---------------------|-------------|
| `Tomato___Bacterial_spot` | `Bacterial_spot` | 2,127 |
| `Tomato___Early_blight` | `Early_blight` | 1,000 |
| `Tomato___Late_blight` | `Late_blight` | 1,909 |
| `Tomato___Leaf_Mold` | `Leaf_Mold` | 952 |
| `Tomato___Septoria_leaf_spot` | `Septoria_leaf_spot` | 1,771 |
| `Tomato___healthy` | `healthy` | 1,591 |
| **Total** | | **9,350** |

### Excluded Classes

| Archive class name | Image count (color variant) | Reason |
|-------------------|----------------------------|--------|
| `Tomato___Target_Spot` | 1,404 | Outside six-class scope |
| `Tomato___Tomato_Yellow_Leaf_Curl_Virus` | 5,357 | Outside six-class scope |
| `Tomato___Tomato_mosaic_virus` | 373 | Outside six-class scope |
| `Tomato___Spider_mites Two-spotted_spider_mite` | 1,676 | Outside six-class scope |
| **Total excluded tomato classes** | **8,810** | |
| Non-tomato crop classes (28 classes) | 36,145 color images | Outside six-class scope |

Excluded classes must not be treated as supported model diagnoses.

## 3. Dataset Preparation (Phase 5)

### Extraction and Inventory

Source images are stored under `data/raw/extracted/`. The archive `data/raw/data.zip` was extracted using Python's `zipfile` module with path-safety checks. Only the color-variant files for the six approved tomato classes (9,350 images) were extracted into canonical class directories.

**Integrity verification:**

| Check | Result |
|-------|--------|
| Total images extracted | 9,350 |
| Decodable images | 9,350 |
| Corrupt/undecodable images | 0 |
| Image format | JPEG (100%) |
| Color mode | RGB (100%) |
| SHA-256 hashes computed | 9,350 |
| Unique SHA-256 hashes | 9,336 |

No corrupt images were found. All images decode successfully with Pillow.

### Exact Duplicates (SHA-256)

| Metric | Value |
|-------|-------|
| Duplicate groups | 14 |
| Extra duplicate copies | 14 |
| Cross-class duplicate groups | 0 |

14 images have exact SHA-256 duplicates within the same class (14 duplicate groups, 28 files total, 14 extra copies). No exact duplicates appear across different classes.

### Near Duplicates (Perceptual Hash)

| Metric | Value |
|-------|-------|
| Method | Average hash (8×8 grayscale) |
| Threshold | Hamming distance ≤ 3 |
| Total near-duplicate pairs | 8,922 |
| Same-class pairs | 6,338 |
| Cross-class pairs | 2,584 |

Near-duplicate candidates are reported but **not** merged into groups. Cross-class near-duplicates may represent genuinely different leaves that happen to look similar, or mislabeled data. Without verified leaf identity coverage, automatically merging near-duplicates across classes risks incorrect grouping.

### Grouping Methodology

Groups were built using exact SHA-256 duplicate relationships only:

- Each unique SHA-256 hash that appears more than once forms a group containing all files with that hash.
- Each unique SHA-256 hash that appears once forms a single-member group.
- Total groups: 9,336 (14 multi-member groups + 9,322 single-member groups).

### Dataset Split (Accepted Baseline)

| Attribute | Value |
|-----------|-------|
| Split strategy | Group-based 70/15/15 |
| Random seed | 42 |
| Groups kept intact | Yes (exact-SHA-256 groups) |
| No hash crosses splits | Yes (verified) |

| Split | Image count | Percentage |
|-------|-------------|------------|
| Train | 6,546 | 70.0% |
| Validation | 1,401 | 15.0% |
| Test | 1,403 | 15.0% |
| **Total** | **9,350** | **100.0%** |

| Class | Train | Validation | Test | Total |
|-------|-------|------------|------|-------|
| `Bacterial_spot` | 1,519 | 296 | 312 | 2,127 |
| `Early_blight` | 683 | 160 | 157 | 1,000 |
| `Late_blight` | 1,330 | 288 | 291 | 1,909 |
| `Leaf_Mold` | 664 | 141 | 147 | 952 |
| `Septoria_leaf_spot` | 1,261 | 260 | 250 | 1,771 |
| `healthy` | 1,089 | 256 | 246 | 1,591 |

Class imbalance risk: `Leaf_Mold` is the smallest training class (664 images) and highest risk; `Early_blight` is next highest (683 images).

### Isolated B1 Leaf-Aware Split Proposal (Not Applied)

The B1 investigation is completed but its output is a **proposal only**. It has not been applied to the accepted dataset or split. The accepted `ai_training/dataset/split_manifest.json` remains unchanged.

- **Current accepted split:** 1,320 of 1,750 verified source-map leaf groups span more than one split, covering 5,278 images.
- **Proposed split:** zero verified mapped leaf groups span splits; all 4,089 atomic groups remain intact within one split.
- **Remaining limitation:** 2,353 images (25.17%) remain biologically unresolved because the source map does not reliably map them.
- Owner approval is required before applying the proposal.

## 4. Model Architecture and Training (Phase 6)

### Model Architecture

| Attribute | Value |
|-----------|-------|
| Architecture | MobileNetV2 alpha=1.0 |
| Backbone trainable | `false` (frozen) |
| Classification head | `GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax)` |
| Total parameters | 2,265,670 |
| Trainable parameters | 7,686 |
| Non-trainable parameters | 2,257,984 |
| Input shape | `(None, 224, 224, 3)` |
| Output shape | `(None, 6)` |

### Training Configuration

| Parameter | Value |
|-----------|-------|
| Optimizer | Adam, learning rate `1e-4` |
| Loss function | Categorical cross-entropy |
| Batch size | 32 |
| Max epochs | 50 |
| Early stopping | `val_loss`, patience 10, `restore_best_weights=true` |
| Learning-rate schedule | `ReduceLROnPlateau` (`factor=0.5`, `patience=5`, `min_lr=1e-7`) |
| Random seed | 42 |
| Deterministic operations | `tf.config.experimental.enable_op_determinism()` enabled |
| Data usage | Accepted seed-42 split only: train 6,546 / validation 1,401 / test 1,403 |

Data augmentation was configured (horizontal flip, rotation ±15°, zoom ±10%, width shift ±10%, height shift ±10%) but **was not applied** in the executed training run (see Deviation D1 below).

### Training Execution Summary

| Item | Value |
|-------|-------|
| Epochs completed | 50/50 |
| Early stopping triggered | No |
| Best validation loss | 0.26625 (epoch 50) |
| Best validation accuracy | 0.9122 |
| Data augmentation | NOT implemented |

Training evidence completeness: `models/training_results.json` contains null values for `train_time_seconds`, `final_train_loss`, and `final_train_acc`. These were computed in code but not persisted to the historical results artifact.

### Model Artifact

| Attribute | Value |
|-----------|-------|
| Path | `models/best_model.keras` |
| Size | 9,662,605 bytes |
| SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| Architecture | MobileNetV2 alpha=1.0, backbone frozen |
| Classification head | `GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax)` |

The model artifact is **not** tracked in Git and is excluded by `.gitignore` (`models/**`). It must be provisioned separately for local evaluation/inference and verified against the recorded SHA-256. No model redistribution is authorized.

## 5. Evaluation Results and Acceptance Criteria

### Owner-Approved Provisional Acceptance Criteria (M-4)

| Metric | Threshold |
|--------|-----------|
| Macro F1 (held-out test) | ≥ 0.75 |
| Per-class F1 — `Leaf_Mold` | ≥ 0.60 |
| Per-class F1 — `Early_blight` | ≥ 0.65 |
| Per-class F1 — other four classes (each) | ≥ 0.70 |
| Overall accuracy | ≥ 0.78 |
| Brier score | ≤ 0.20 |

### Three-Tier Evaluation Reporting

| Tier | Name | Count | Description |
|------|------|-------|-------------|
| Tier 1 | Full accepted test set | 1,403 | All test images |
| Tier 2 | Near-duplicate-controlled subset | 1,095 | Excludes test images with same-class train near-duplicate links at d ≤ 3 |
| Tier 3 | Verified-identity subset | 1,028 | Only test images with verified source-map leaf identity |

Each tier must be reported separately. Metrics from Tier 2 or Tier 3 must never be silently substituted for Tier 1.

### Evaluation Results by Tier

| Metric | M-4 Threshold | Tier 1 | Tier 2 | Tier 3 |
|--------|--------------|--------|--------|--------|
| Accuracy | ≥ 0.78 | 0.9145 | 0.8995 | 0.9027 |
| Macro F1 | ≥ 0.75 | 0.9056 | 0.8976 | 0.8983 |
| Brier score | ≤ 0.20 | 0.1376 | 0.1569 | 0.1567 |
| `Leaf_Mold` F1 | ≥ 0.60 | 0.9128 | 0.9038 | 0.9220 |
| `Early_blight` F1 | ≥ 0.65 | 0.7771 | 0.7846 | 0.7975 |
| `Bacterial_spot` F1 | ≥ 0.70 | 0.9387 | 0.8971 | 0.9387 |
| `Late_blight` F1 | ≥ 0.70 | 0.9193 | 0.9152 | 0.8603 |
| `Septoria_leaf_spot` F1 | ≥ 0.70 | 0.8961 | 0.8972 | 0.8826 |
| `healthy` F1 | ≥ 0.70 | 0.9899 | 0.9877 | 0.9888 |

All owner-approved provisional M-4 acceptance criteria pass on all three evaluation tiers.

## 6. Known Deviations (D1–D5)

| ID | Deviation | Status |
|----|-----------|--------|
| D1 | Data augmentation not implemented | Open — `config.json` defines augmentation; `train_phase6.py` does not apply it |
| D2 | Preprocessing configuration mismatch | Configuration aligned to `[0,1]` implementation; existing checkpoint remains `[0,1]`-trained |
| D3 | Unapproved stricter evaluator thresholds | Partially resolved — default targets now use M-4 values; unapproved D4 fallback values remain in code |
| D4 | Training evidence incompleteness | `models/training_results.json` has null `train_time_seconds`, `final_train_loss`, `final_train_acc` |
| D5 | Checkpoint test fixture defect | Resolved — `test_checkpoint_save_load()` now declares `tmp_path` parameter |

## 7. Licensing and Attribution

| Attribute | Value |
|-----------|-------|
| Declared license | CC BY-SA 3.0 |
| Attribution | Hughes, David P., Salathé, Marcel, and Mohanty, Sharada P. PlantVillage Dataset. Digital Epidemiology Lab, EPFL. |
| Source | https://huggingface.co/datasets/mohanty/PlantVillage |
| Revision | `9e97599868962bd0079b8db4b7f1efa9185fa1e7` |

### Redistribution Status

- **Prepared dataset subsets:** Whether AgriScan's filtered, renamed, grouped, or split prepared subset is an Adaptation subject to ShareAlike is a legal interpretation question requiring owner/legal review. No redistribution of raw or prepared images is approved.
- **Trained model weights:** Whether trained model weights are an Adaptation, derivative, or Collection subject to dataset license obligations is unresolved legal interpretation. Trained weights must not be publicly redistributed without explicit owner approval and legal review.
- **Internal use only:** Internal dataset use, model training, and internal model retention are permitted subject to applicable license conditions. No redistribution of raw images, prepared subsets, or trained model weights is approved.

## 8. Known Deviations and Limitations

- **Research baseline, not production-ready:** The Phase 6 checkpoint (`models/best_model.keras`) is accepted as a research baseline with documented deviations. It is not field-ready, not production-ready, and not fully compliant with the originally approved training protocol.
- **Dataset-only data:** Evaluation uses PlantVillage data and does not establish real-world outdoor performance. Performance with different cameras, lighting, backgrounds, and field conditions is unverified.
- **Unresolved biological leaf identity:** 2,353 images (25.2% of the full dataset) have unresolved biological leaf identity, which may introduce label noise. Biological-leaf-independent, unseen-leaf, or field-level performance cannot be claimed without appropriate independent evaluation.
- **Near-duplicate pairs crossing splits:** 4,252 near-duplicate pairs cross train/validation/test splits (3,038 same-class, 1,214 cross-class), introducing potential optimistic bias in evaluation.
- **No retraining:** D-09 authorized only the first controlled MobileNetV2 training run. No additional training runs are authorized without a separate explicit owner decision.
- **No redistribution:** Dataset and model redistribution remain restricted pending legal approval.

## 9. Related Documents

| Document | Path | Relationship |
|----------|------|--------------|
| System Architecture | `architecture.md` | Approved target architecture, module boundaries |
| AI Service Architecture | `docs/ai-service-architecture.md` | AI service provider interface, preprocessing, confidence rule |
| GitHub and Data Management | `github-and-data-management.md` | Git workflow, artifact management, provenance, licensing |
