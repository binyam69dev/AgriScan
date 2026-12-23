
# Data and Model Strategy

## 1. Purpose

This document defines AgriScan's dataset source, preparation strategy, model design, training workflow, evaluation procedure, and approved acceptance criteria.

Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6. Real-model integration belongs to Phase 7.

The physical robot is not required for dataset preparation, training, or evaluation.

## 2. Dataset Source and Scope

### Approved dataset baseline

The approved dataset baseline is:

- Dataset: PlantVillage tomato leaf images
- Hugging Face repository: `mohanty/PlantVillage`
- Approved revision: `9e975...fa1e7`
- Source material: color images from the PlantVillage dataset, obtained through the GitHub mirror
- Initial scope: six tomato leaf classes
- Licensing: unresolved; no public redistribution of raw/processed images or trained model weights without approval

The GitHub repository and revision `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a` listed in the earlier draft are an alternative source reference. They must not silently replace the approved baseline. Any source or revision change requires reconciliation, reproducibility review, and approval.

## 3. Initial Dataset Classes

| Dataset Class      | Initial Observed Count |
| ------------------ | ---------------------: |
| Bacterial_spot     |                  2,127 |
| Early_blight       |                  1,000 |
| Late_blight        |                  1,909 |
| Leaf_Mold          |                    952 |
| Septoria_leaf_spot |                  1,771 |
| healthy            |                  1,591 |
| **Total**    |        **9,350** |

These counts describe the initial source-tree observation. They are not the final verified prepared dataset counts.

The original file listing was observed on 2026-12-22. Images were not downloaded or opened during that observation, so Phase 5 must verify file existence, decoding, image properties, class membership, and final counts.

The initial filename matching against `leaf-map.json` was incomplete and must not be used as the sole leakage-prevention mechanism.

## 4. Excluded Classes

The following classes are outside the initial six-class dataset scope:

- Target_Spot
- Tomato_Yellow_Leaf_Curl_Virus
- Tomato_mosaic_virus
- Spider_mites

These classes must not be treated as supported model diagnoses.

Out-of-scope classes may be used later for separately reported stress testing, subject to licensing and dataset approval. Such testing must not be mixed into the approved training, validation, or test splits without authorization.

## 5. Dataset Preparation — Phase 5

The approved preparation workflow is:

1. Retrieve the approved source at the pinned revision.
2. Record source identity, revision, retrieval details, licensing evidence, and preparation configuration.
3. Compute a SHA-256 hash for each source image.
4. Verify image decoding, class-folder membership, dimensions, color mode, and image integrity.
5. Identify exact duplicates.
6. Detect and review cross-class duplicates or suspiciously similar images.
7. Detect near-duplicates using the approved perceptual-hash and image-grouping procedure.
8. Build image groups by combining approved leaf-map links and near-duplicate links.
9. Review unresolved duplicate and grouping cases.
10. Split eligible groups into training, validation, and test sets using the approved group-based 70/15/15 procedure and recorded seed.
11. Ensure no group or exact image hash crosses the split boundaries.
12. Generate manifests, class counts, group counts, exclusions, duplicate reports, and leakage verification evidence.

### Existing preparation evidence

The current dataset preparation record reports:

- Original image count: 9,350
- Retained images after G2: 9,333
- Removed or excluded images: 17
- Verified/constructed image groups: 4,328
- Split strategy: 70/15/15 by leaf group
- Final split must be verified against the approved manifest before training

Reported retained class counts include:

| Class              |  Retained Count |
| ------------------ | --------------: |
| Bacterial_spot     |           2,127 |
| Early_blight       |           1,000 |
| Late_blight        |           1,898 |
| Leaf_Mold          |             952 |
| Septoria_leaf_spot |           1,771 |
| healthy            |           1,585 |
| **Total**    | **9,333** |

These values are historical preparation evidence. Phase 5 verification must use the actual approved dataset artifacts, manifests, and reports rather than relying on this document alone.

## 6. Licensing and Redistribution

The dataset licensing status requires care.

- The PlantVillage Hugging Face repository's `README_HF.md` declares CC BY-SA 3.0.
- The PlantVillage disease-classification challenge page also states CC BY-SA 3.0 and describes licensing implications for algorithms trained on the dataset.
- Some secondary copies cite CC0 1.0, but those claims do not automatically establish the license of the approved source.

Until licensing is resolved:

- Assume the stricter applicable terms.
- Preserve attribution to Hughes, Salathé, and Mohanty where required by the source and license.
- Do not publicly redistribute raw or processed dataset images.
- Do not publicly redistribute trained model weights without approval.
- Keep source, revision, license, and redistribution decisions traceable.
- Do not treat this document as legal advice.

## 7. Model Design — Phase 6

### Model architecture

- Architecture: MobileNetV2
- Initial weights: ImageNet pretrained weights
- Per-image model input shape: `(224, 224, 3)` (shared preprocessing supplies a batched input with shape `(1, 224, 224, 3)`)
- Input image range before model rescaling: `[0,1]`
- Model performs its approved internal rescaling to `[-1,1]`
- CPU-based training and inference must remain supported

### Six-Class Classification

The initial model is a **six-class tomato leaf classifier**.

The model must learn to distinguish these six internal classes:

- Bacterial_spot
- Early_blight
- Late_blight
- Leaf_Mold
- Septoria_leaf_spot
- healthy

The model must retain its six-class output probabilities.

The API continues to expose the approved three possible labels:

- `healthy`
- `diseased`
- `unknown`

For API inference:

- `p_healthy` is the model's probability for the healthy class.
- `p_diseased` is the sum of the probabilities for the five disease classes.
- The five disease classes are aggregated into `diseased` for the initial API response.
- The initial API does not identify the specific disease subtype.

Six-class training must not be replaced by binary training.

### Training stages

1. Train the six-class classification head using the approved training data.
2. Fine-tune approved upper MobileNetV2 layers at a low learning rate.
3. Apply class weighting if justified by training distribution.
4. Apply data augmentation to training data only.
5. Use validation data for model selection and evaluation analysis.
6. Use the untouched test set only for final evaluation.
7. Keep the approved confidence threshold of `0.80` and healthy probability boundary of `0.50` unchanged unless an explicit decision approval authorizes a change.
8. Record the exact configuration, seed, data manifest, software environment, and training evidence.

A small pilot must be completed and reviewed before an approved full training run.

## 8. Confidence and Decision Rule

The model output is converted into the approved API label using decision D2.

Let `p_healthy` represent the model's healthy probability and `p_diseased` represent the sum of the five disease-class probabilities.

- `confidence = max(p_healthy, p_diseased)`
- Confidence below `0.80` returns `unknown`.
- Confidence at least `0.80` and `p_healthy` at least `0.50` returns `healthy`.
- Confidence at least `0.80` and `p_healthy` below `0.50` returns `diseased`.

The threshold is inclusive at `0.80`.

The confidence value is a model score and must not be presented as a calibrated probability of correctness.

Non-finite or out-of-range model outputs must be treated as provider errors, not converted into `unknown`.

## 9. Evaluation

Evaluate the model using the approved decision thresholds.

Model selection and evaluation analysis must use validation data only. The approved thresholds must not be changed based solely on validation results; any proposed threshold change requires explicit approval.

After model selection is complete, evaluate the chosen model on the untouched test set.

Report:

- Accuracy
- Precision
- Recall
- F1 score
- Six-class macro F1
- Per-class precision, recall, and F1
- Six-class confusion matrix
- Healthy-class recall
- Per-disease-class recall
- Diseased recall after aggregation
- False-healthy rate
- Fraction of predictions returned as `unknown`
- Model size
- Inference time
- Training duration
- Resource usage

Evaluate the model's six-class predictions first. Also report API-level binary healthy/diseased performance by aggregating the five disease classes according to the approved mapping.

Excluded-class and non-leaf stress tests must be reported separately and must not be presented as standard test-set performance.

## 10. Approved Model Acceptance Criteria

The following Phase 6 evaluation targets are approved engineering criteria:

| Measure                                 | Approved Target |
| --------------------------------------- | --------------: |
| Six-class macro F1                      |         ≥ 0.90 |
| Diseased images returned as `healthy` |           ≤ 2% |
| Healthy images returned as `healthy`  |          ≥ 90% |
| Images returned as `unknown`          |          ≤ 10% |

Measure these on the approved test set after model selection is complete.

The macro F1 target applies to the six-class model. The false-healthy, healthy-correct, and unknown targets apply to the approved API-level decision behavior.

These are evaluation targets, not guaranteed field-performance results. Meeting them does not independently authorize production deployment or establish real-world generalization.

## 11. Artifact and Reproducibility Requirements

The approved training process must export:

- `.keras` model artifact
- Six-class output mapping
- API-level healthy/diseased aggregation mapping
- Training configuration
- Dataset and split manifest references
- Random seed
- Training logs
- Evaluation metrics
- Training duration
- Model size
- SHA-256 checksum
- Runtime and dependency versions

Artifact storage belongs under the approved `models/` directory.

The real model provider must verify artifact availability and integrity before loading it.

## 12. Limitations

- The initial dataset covers only selected tomato leaf conditions.
- Dataset images may differ from real field or camera images.
- The API does not initially identify a specific disease subtype.
- Softmax confidence is not a guarantee of correctness.
- Out-of-scope or non-leaf images may receive incorrect predictions.
- Test-set performance does not guarantee field performance.
- Licensing and redistribution remain subject to review and approval.

## 13. Phase Acceptance Boundaries

- Phase 5 acceptance requires verified dataset preparation, manifests, grouping, split integrity, and leakage evidence.
- Phase 6 acceptance requires reproducible six-class training, evaluation evidence, artifact verification, and achievement assessment against the approved model criteria.
- Phase 7 acceptance requires real-model provider integration, API compatibility, and end-to-end tests.
- No phase is automatically authorized by the completion of a prior phase.
