# AgriScan Phase 7 — Limitations and Future Work

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `8b61d3dc273778569b9e7ffab3ee8e9b2f26a0ca`
**Date:** 2026-12-27
**Status:** Documented limitations and proposed future work

---

## 1. Accepted Limitations

The following limitations are inherent to the current Phase 7 implementation and are documented as accepted:

### 1.1 Dataset Limitations

- **PlantVillage-only data:** Evaluation uses PlantVillage data and does not establish real-world outdoor performance. Performance with different cameras, lighting, backgrounds, and field conditions is unverified.
- **Unresolved biological leaf identity:** 2,353 images (25.2% of the full dataset) have unresolved biological leaf identity, which may introduce label noise. Biological-leaf-independent, unseen-leaf, or field-level performance cannot be claimed without appropriate independent evaluation.
- **Near-duplicate pairs crossing splits:** 4,252 near-duplicate pairs cross train/validation/test splits (3,038 same-class, 1,214 cross-class), introducing potential optimistic bias in evaluation. Tier 2 and Tier 3 reduce but do not eliminate leakage.
- **Class imbalance:** Leaf_Mold (664 training images) and Early_blight (683 training images) are the smallest classes and carry the highest risk of per-class failure.

### 1.2 Model Performance Limitations

- **Research baseline, not production-ready:** The Phase 6 checkpoint (`models/best_model.keras`) is accepted as a research baseline with documented deviations. It is not field-ready, not production-ready, and not fully compliant with the originally approved training protocol.
- **Documented training deviations:**
  1. Data augmentation not implemented (config specifies augmentation; training applied none)
  2. Preprocessing configuration mismatch (config specifies [-1,1] rescaling; implementation uses [0,1] — parity preserved but MobileNetV2 pretrained weights expect [-1,1])
  3. Stricter evaluator thresholds applied by default without owner authorization
  4. Training evidence incomplete (`train_time_seconds`, `final_train_loss`, `final_train_acc` are null)
  5. Checkpoint test fixture defect (`tmp_path` not declared as parameter — test-code defect only, checkpoint unaffected)
- **MobileNetV2 inference on CPU:** The model has 2,265,670 parameters. CPU inference may be slow for sequential inspections. No real-time requirement exists for the simulation.
- **No retraining authorized:** D-09 authorized only the first controlled MobileNetV2 training run, which has completed. No additional training runs are authorized without a separate explicit owner decision.

### 1.3 Licensing and Redistribution Restrictions

| Attribute | Value |
|---|---|
| Dataset license | CC BY-SA 3.0 ShareAlike |
| Attribution | Required — Hughes, Salathé, and Mohanty, PlantVillage Dataset, Digital Epidemiology Lab, EPFL (HuggingFace revision `9e97599868962bd0079b8db4b7f1efa9185fa1e7`) |
| Pretrained weights license | Unverified — CC BY-SA 3.0 ShareAlike inferred, no authoritative evidence verified |
| Internal dataset use / model training | Permitted internally |
| Internal model retention | Permitted internally |
| Redistribution of dataset subsets | NOT APPROVED — legal review required (D-07) |
| Redistribution of trained weights | NOT APPROVED — legal review required (D-07) |
| External model sharing | NOT APPROVED |
| Production deployment / field diagnosis claims | Not authorized |

**No redistribution** of datasets, trained weights, or model artifacts is authorized without separate legal review. Internal use only.

### 1.4 Software-Only Virtual Robot

- **No physical robot hardware:** The robot is software-only and virtual. No physical robot, GUI, actuators, or hardware dependencies are required or supported.
- **No camera hardware integration:** Images are loaded from disk via manifest paths, not captured from a physical camera.
- **No Flutter/mobile implementation:** The current scope is Python CLI simulation only. No mobile application exists.

### 1.5 Flask Version Discrepancy (R-P7-009)

| Item | Value |
|---|---|
| Declared in `backend/requirements.txt` | `Flask==3.1.3` |
| Installed runtime version | `Flask 3.0.3` |
| Status | Environment verification item; no dependency changes made |

The simulation runs with the installed Flask 3.0.3. The declared requirement (3.1.3) and installed version (3.0.3) do not match. This discrepancy is documented but not resolved.

---

## 2. Proposed Future Work

The following items are **proposed future work only**. None are implemented, authorized, or in progress.

### 2.1 Hardware Integration

- Physical robot hardware integration for real-world inspection
- Camera hardware integration for live image capture
- Actuator control for robot movement between locations

### 2.2 Mobile Application

- Flutter mobile application for field deployment
- Mobile camera capture and image upload
- On-device or remote model inference

### 2.3 Model Improvement

- Additional authorized training runs (requires separate owner decision per D-09)
- Data augmentation implementation to match approved configuration
- Preprocessing configuration correction to match MobileNetV2 expectations ([-1,1] rescaling)
- Model evidence completion (persist `train_time_seconds`, `final_train_loss`, `final_train_acc`)

### 2.4 Broader Real-World Dataset Validation

- Evaluation on non-PlantVillage datasets
- Field condition testing (different cameras, lighting, backgrounds)
- Biological-leaf-independent validation
- Unseen-leaf and field-level performance claims

### 2.5 Deployment and Licensing Review

- Legal review for dataset and model redistribution (D-07)
- Production deployment authorization
- Field diagnosis claim authorization
- Flask version alignment (declare 3.1.3 vs installed 3.0.3)

---

## 3. Separation of Accepted Limitations vs. Future Work

| Category | Status | Description |
|---|---|---|
| Accepted limitations | Present in current implementation | Dataset bias, model deviations, licensing restrictions, software-only scope, Flask version discrepancy |
| Proposed future work | Not implemented | Hardware integration, mobile app, additional training, field validation, deployment review |

Future work items are **not** implied to be implemented. Each requires separate owner approval, technical design, and implementation before inclusion.
