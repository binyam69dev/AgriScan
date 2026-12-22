# Data and Model Strategy

## Source
`github.com/spMohanty/PlantVillage-Dataset`, proposed pin `7f7ecc7e1eaca78107e3affe7cb5abd9427e139a`, `raw/color`.

## Observed file counts (Git tree listing, 2026-12-22)
Images were not downloaded or opened; Phase 5 must verify them.

| Class | Files | Names matched in `leaf-map.json` |
|---|---|---|
| Bacterial_spot | 2127 | 2127 |
| Early_blight | 1000 | 999 |
| Late_blight | 1909 | 920 |
| Leaf_Mold | 952 | 952 |
| Septoria_leaf_spot | 1771 | 1000 |
| healthy | 1591 | 999 |
| **Total** | **9350** | **6997** |

The match used a simple filename comparison. 2353 files did not match, so the map alone cannot prevent leakage.

Not included: Target_Spot (1404), Tomato_Yellow_Leaf_Curl_Virus (5357), Tomato_mosaic_virus (373), Spider_mites (not counted).

## Licensing
- The repository's `README_HF.md` declares CC BY-SA 3.0.
- The [challenge page](https://www.aicrowd.com/challenges/plantvillage-disease-classification-challenge) states CC BY-SA 3.0 and that algorithms trained on the data fall under the same licence.
- Some [copies](https://github.com/attaullah/downsampled-plant-disease-dataset) cite CC0 1.0.

Until resolved: assume the stricter terms, attribute Hughes, Salathé and Mohanty, and distribute no data or model weights without approval. This is not legal advice.

## Preparation (Phase 5)
1. Download at the pinned revision; record SHA-256 per file.
2. Verify decode, mode, dimensions, and class folders.
3. Remove exact duplicates; flag cross-class duplicates for review.
4. Find near duplicates with a perceptual hash.
5. Build groups as the union of leaf-map and near-duplicate links.
6. Split groups 70/15/15, stratified by class, with a recorded seed.
7. Write manifests, exclusion log, and leakage report; fail if a group or hash crosses splits.

## Training (Phase 6)
- MobileNetV2, ImageNet weights, internal rescaling to [-1, 1].
- Stage 1: train the six-class head. Stage 2: fine-tune top layers at a low learning rate.
- Class weights for imbalance; augmentation on training data only.
- Pilot on a small subset, then approved full run.
- `p_healthy` is the softmax value of the `healthy` class; diseased mass is `1 - p_healthy`.
- Save `.keras` model, class map, configuration, seed, logs, metrics, duration, size, SHA-256.

## Evaluation
Choose the model and threshold on validation data only, then evaluate the test set once. Report accuracy, precision, recall, F1, macro F1, per-class values, confusion matrix, diseased recall, false-healthy rate, share of `unknown`, model size, and time. Report excluded-class and non-leaf stress tests separately.

## Proposed acceptance criteria
These are engineering proposals for approval, measured on the test set. They say nothing about field performance.

| Measure | Target |
|---|---|
| Six-class macro F1 | ≥ 0.90 |
| Diseased images returned as `healthy` | ≤ 2 % |
| Healthy images returned as `healthy` | ≥ 90 % |
| Images returned as `unknown` | ≤ 10 % |
