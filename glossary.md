# Glossary

## Status

**Complete.** This document consolidates terminology used across AgriScan Phase 1, Phase 2, and Phase 3 documentation. Definitions are consistent with approved project documentation.

## 1. Purpose

Provide consistent, unambiguous definitions for project terminology to avoid contradictory definitions or unnecessary duplication across documents.

## 2. AI Service and Providers

| Term | Definition |
|------|-----------|
| AI service | The independent software component under `ai_services/` that provides image preprocessing, provider interface, provider selection, confidence rules, and provider-unavailability handling. Must never import Flask or backend application modules. |
| Provider | A replaceable implementation of the `AIProvider` interface that produces six-class probability predictions from a preprocessed input tensor. Initial providers: `mock` and `keras`. |
| Mock provider | A deterministic provider (`provider_id == "mock"`) used for development and testing without a trained model artifact. Always available in Phase 3. |
| Keras provider | A provider (`provider_id == "keras"`) for real model inference through TensorFlow/Keras. In Phase 3, it is an unavailable placeholder that always raises `ProviderUnavailableError`. Real loading and inference are deferred to Phase 7. |
| AIProvider interface | The abstract base class defining `provider_id` and `predict(input_tensor)` that all providers must implement. |

## 3. Class Probabilities and Decision Rule

| Term | Definition |
|------|-----------|
| Class probability | A numeric value in `[0.0, 1.0]` representing the model's estimated probability for one of the six tomato leaf classes. |
| Six-class probability mapping | An ordered dictionary keyed by class name containing exactly six probabilities: `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, `healthy`. |
| Canonical class order | The fixed insertion order of the six classes: 1) `Bacterial_spot`, 2) `Early_blight`, 3) `Late_blight`, 4) `Leaf_Mold`, 5) `Septoria_leaf_spot`, 6) `healthy`. |
| `p_healthy` | The probability of the `healthy` class, extracted from the six-class probability mapping. |
| `p_diseased` | The sum of the probabilities of the five disease classes: `Bacterial_spot` + `Early_blight` + `Late_blight` + `Leaf_Mold` + `Septoria_leaf_spot`. |
| Confidence | `max(p_healthy, p_diseased)`. A model score, not a calibrated probability of correctness. |
| Confidence threshold | `0.80`, inclusive. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 proceeds to the healthy/diseased decision. |
| Healthy decision boundary | `0.50`. When confidence >= 0.80 and `p_healthy` >= 0.50, the label is `healthy`. When confidence >= 0.80 and `p_healthy` < 0.50, the label is `diseased`. |
| Label | The public API output: one of `healthy`, `diseased`, or `unknown`. |
| `is_uncertain` | A boolean that is `true` exactly when `label` is `unknown`, otherwise `false`. |
| Decision rule D2 | The approved confidence and uncertainty rule: aggregate six-class probabilities into `p_healthy` and `p_diseased`, compute `confidence = max(p_healthy, p_diseased)`, apply the 0.80 threshold and 0.50 healthy boundary. |

## 4. Preprocessing, Image, Tensor, and Inference

| Term | Definition |
|------|-----------|
| Preprocessing | The approved image transformation pipeline: RGB conversion, resize to 224×224 using bilinear interpolation without cropping, float32 conversion, normalization by `/255.0`, and batch dimension addition. Owned by Phase 3 `ai_services/preprocessing/`. |
| Decoded image | An already-decoded `PIL.Image.Image` object produced by Phase 4 upload validation and decoding. Phase 3 receives this as input to preprocessing. |
| Normalized tensor | The preprocessed output: a `numpy.ndarray` with shape `(1, 224, 224, 3)`, dtype `float32`, values in `[0,1]`. |
| Batch dimension | The leading dimension of size 1 in the normalized tensor shape `(1, 224, 224, 3)`, representing a single-image batch. |
| Inference | The process of running a provider's `predict()` method on a normalized tensor to produce six-class probabilities, followed by aggregation into the public prediction result. |
| MobileNetV2 rescaling | The model-specific conversion from `[0,1]` to `[-1,1]`, performed inside the Keras provider/model (Phase 7), not in shared preprocessing. |

## 5. Dataset, Raw Data, Processed Data, Split, and Model Artifact

| Term | Definition |
|------|-----------|
| Dataset | The approved PlantVillage tomato leaf image collection from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`. Initial scope: six tomato leaf classes. |
| Raw data | Original dataset images stored under `data/raw/`. Must not be committed to Git or redistributed without approval. |
| Processed data | Prepared dataset images stored under `data/processed/`. Must remain traceable to source images and manifests. Must not be committed to Git or redistributed without approval. |
| Data split | The group-based 70/15/15 training/validation/test split with no group or hash crossing split boundaries. Owned by Phase 5. |
| Model artifact | The trained `.keras` model file plus mapping, metadata, configuration, seed, logs, metrics, duration, size, and SHA-256 checksum. Owned by Phase 6. |
| Excluded classes | `Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites` — outside the initial six-class scope and not supported diagnoses. |

## 6. Backend, API, Simulation, and Hardware

| Term | Definition |
|------|-----------|
| Backend | The Flask HTTP application under `backend/` providing application factory, configuration, health endpoint, error handling, logging, and startup. Owned by Phase 2. |
| API | The HTTP interface. Phase 2 provides `GET /api/health`. Phase 4 will provide `POST /api/predict`. |
| Health endpoint | `GET /api/health` returning HTTP `200` with exact body `{"status":"ok"}`. Independent of AI providers, model artifacts, TensorFlow, preprocessing, and prediction logic. |
| Simulation | Hardware-free software simulation under `simulation/`, owned by Phase 7. Uses mock clients, sample images, and software workflows. No physical robot or ESP32-CAM required. |
| Hardware integration | Future integration with physical camera and robot. Not available for Phase 1–3. Requires authentication and network security review before LAN or hardware exposure. |

## 7. Phase-Specific Responsibilities and Boundaries

| Phase | Focus | Location |
|-------|-------|----------|
| Phase 1 | Requirements, system analysis, software design | Repository root Markdown documentation |
| Phase 2 | Flask backend foundation | `backend/` |
| Phase 3 | Independent AI service contracts, confidence rules, provider selection, mock provider, preprocessing foundations, provider-unavailability handling | `ai_services/` |
| Phase 4 | Prediction API, image reception, upload validation, decoding, preprocessing integration, prediction coordination | `backend/app/routes/predict.py`, `backend/app/services/`, `ai_services/preprocessing/` |
| Phase 5 | Dataset preparation, verification, duplicate detection, manifests, group-based splitting | `ai_training/dataset/`, `data/` |
| Phase 6 | Six-class model training, evaluation, artifact export | `ai_training/training/`, `ai_training/evaluation/`, `models/` |
| Phase 7 | Real model integration, API compatibility, simulation, end-to-end testing | `ai_services/providers/keras_provider.py`, `backend/`, `simulation/`, `tests/` |

## 8. Notes

- The public prediction result contains exactly four fields: `label`, `confidence`, `provider`, `is_uncertain`. Six-class probabilities are internal and not exposed publicly.
- TensorFlow is not a Phase 3 dependency. `import ai_services` must succeed without TensorFlow installed.
- EXIF orientation correction and transparent-image compositing are explicitly deferred. They are not implemented in Phase 3 and are not assumed approved for future phases.
- `.gitignore` does not exist in the repository. Dataset, model, cache, log, and secret exclusions are recommended but not enforced.
