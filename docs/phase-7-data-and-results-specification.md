# AgriScan Phase 7 — Data and Results Specification

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `1687cffdada914406961c3125f354b3428b83687`
**Date:** 2026-12-27
**Status:** Documented — awaiting owner approval for implementation

---

## 1. Purpose

This document specifies the manifest selection, image identity, JSON schema, metadata, and persistence rules for AgriScan Phase 7 — Digital Simulation. All rules are consistent with the approved architecture and the actual Phase 1–6 implementation.

---

## 2. Image Source and Selection

### 2.1 Manifest Source

- File: `ai_training/dataset/split_manifest.json`
- Partition: test only (`splits.test`)
- Count: 1,403 images (accepted seed-42 split)
- Format: JSON object with `splits.test.files` array of file paths

### 2.2 Selection Rule

| Step | Action |
|---|---|
| 1 | Read `splits.test.files` from `split_manifest.json` |
| 2 | Select the first 5 entries in manifest order |
| 3 | Assign entry 1 → Location_1, entry 2 → Location_2, …, entry 5 → Location_5 |
| 4 | Record each image identifier (`filepath`) and `source_partition: "test"` |

### 2.3 Determinism

Selection is deterministic: same manifest → same first 5 images → same location assignment. No randomization, no shuffling, no substitution.

### 2.4 Image Integrity

- Test images are **not** created, copied, or distributed.
- Existing manifest entries are referenced by path only.
- Dataset splits, manifests, labels, and image membership remain unchanged.

### 2.5 Missing / Invalid Image Handling

If a selected image file is missing, inaccessible, or invalid:
- Record that location's inspection as failed.
- Do **not** substitute a different image.
- Do **not** reorder or silently skip the selected entry.
- Continue to the next location when safe.

---

## 3. JSON Result Schema

### 3.1 Output Location

- Directory: `simulation/results/`
- Never overwrite an existing run result — each run generates a unique run identifier and a new output file.
- Report-writing failures are reported as simulation-level failures.

### 3.2 Never Persist

- Probability vectors
- Image bytes

### 3.3 Run-Level Record

| Field | Type | Description | Required |
|---|---|---|---|
| `run_id` | string | Unique run identifier (e.g., timestamp-based) | Yes |
| `started_at` | string | ISO 8601 timestamp when run started | Yes |
| `completed_at` | string or null | ISO 8601 timestamp when run completed; null if failed before completion | Yes |
| `total_inspections` | integer | Total number of inspections (always 5) | Yes |
| `successful_inspections` | integer | Count of inspections with `status: "completed"` | Yes |
| `failed_inspections` | integer | Count of inspections with `status: "failed"` | Yes |
| `model_source` | string | Path to model artifact (e.g., `models/best_model.keras`) | Yes |
| `image_source` | string | Description of image source (e.g., `ai_training/dataset/split_manifest.json (test partition)`) | Yes |

**Example:**

```json
{
  "run_id": "phase6_20261227_030214",
  "started_at": "2026-12-27T03:02:14Z",
  "completed_at": "2026-12-27T03:02:45Z",
  "total_inspections": 5,
  "successful_inspections": 5,
  "failed_inspections": 0,
  "model_source": "models/best_model.keras",
  "image_source": "ai_training/dataset/split_manifest.json (test partition)"
}
```

### 3.4 Per-Inspection Record

| Field | Type | Description | Required |
|---|---|---|---|
| `inspection_id` | string | Unique inspection identifier | Yes |
| `virtual_location` | string | Virtual location name (e.g., "Location_1") | Yes |
| `image_identifier` | string | Image filepath from split manifest | Yes |
| `source_partition` | string | `"test"` | Yes |
| `timestamp` | string | ISO 8601 timestamp | Yes |
| `prediction_label` | string or null | `"healthy"`, `"diseased"`, `"unknown"`, or null if failed | Yes |
| `confidence` | float or null | Model confidence score, null if failed | Yes |
| `provider` | string or null | `"keras"` or null if failed | Yes |
| `is_uncertain` | boolean or null | D2 uncertainty flag, null if failed | Yes |
| `status` | string | `"completed"` or `"failed"` | Yes |
| `error` | string or null | Error reason if `status: "failed"`, null otherwise | Yes |

Exactly five inspection records exist per run, one per location, including any failed inspections. Failed records retain `virtual_location` and `image_identifier`, with null prediction fields.

### 3.5 Record Count Invariant

Every run produces exactly 5 per-inspection records (one per location) plus 1 run-level record. Failed inspections are included in the count.

---

## 4. Persistence Rules

| Rule | Description |
|---|---|
| Unique run ID | Each run generates a unique run identifier |
| New file per run | Each run writes a new output file; never overwrites existing |
| Directory | `simulation/results/` |
| Format | JSON |
| Failure reporting | Report-writing failures are simulation-level failures |
| No media storage | No image bytes or probability arrays persisted |

---

## 5. Metadata

| Metadata Item | Value | Source |
|---|---|---|
| Model artifact | `models/best_model.keras` | Phase 6 checkpoint |
| Model SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` | Verified |
| Model architecture | MobileNetV2 alpha=1.0, backbone frozen | Phase 6 |
| Input shape | 224×224×3 RGB | Phase 6 |
| Class order | Bacterial_spot, Early_blight, Late_blight, Leaf_Mold, Septoria_leaf_spot, healthy | Phase 3 `ai_services/models/classes.py` |
| Provider | `keras` | `ai_services/providers/keras_provider.py` |
| Preprocessing | RGB → 224×224 bilinear → float32 → /255.0 → batch dim | `ai_services/preprocessing/transforms.py` |
| D2 confidence threshold | 0.80 | `ai_services/utils/confidence.py` |
| D2 healthy boundary | 0.50 | `ai_services/utils/confidence.py` |
| Endpoint | `POST /api/predict` | `backend/app/routes/predict.py` |
| Request format | `multipart/form-data`, field `image` | `backend/app/routes/predict.py` |

---

## 6. Cross-References

| Document | Purpose |
|---|---|
| `docs/phase-7-digital-simulation-architecture.md` | Architecture, components, state machine |
| `docs/phase-7-functional-and-nonfunctional-requirements.md` | Requirements |
| `docs/phase-7-implementation-plan.md` | Implementation tasks |
| `docs/phase-7-testing-and-acceptance.md` | Test scenarios, acceptance criteria |
| `docs/phase-7-risk-and-decision-register.md` | Risks, limitations, decisions |
| `ai_training/dataset/split_manifest.json` | Accepted seed-42 split manifest |

---

**Stop after reporting. Await explicit owner approval for any next action.**
