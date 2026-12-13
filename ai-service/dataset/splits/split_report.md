# Split report

Generated from `manifests/raw.csv` (deterministic group hashing, no RNG).

- retained images: **9333**
- excluded before splitting: {'exact_duplicate': 14, 'near_duplicate_removed': 3}
- train / val / test: **6492 / 1461 / 1380** (69.6% / 15.7% / 14.8%)
- unique groups: 2777 / 604 / 604

## Leakage checks

- group overlap: {'train-val': 0, 'train-test': 0, 'val-test': 0}
- exact-image (SHA-256) overlap: {'train-val': 0, 'train-test': 0, 'val-test': 0}
- all six classes present in every split: True
- cross-class groups confined to train: True

## Class coverage

| class | train | val | test |
|---|---:|---:|---:|
| Bacterial_spot | 1467 | 360 | 300 |
| Early_blight | 664 | 184 | 152 |
| Late_blight | 1319 | 288 | 291 |
| Leaf_Mold | 704 | 136 | 112 |
| Septoria_leaf_spot | 1177 | 287 | 307 |
| healthy | 1161 | 206 | 218 |
| **healthy (binary)** | 1161 | 206 | 218 |
| **diseased (binary)** | 5331 | 1255 | 1162 |

## Leaf-group provenance

| split | reliable leaf-map | filename fallback |
|---|---:|---:|
| train | 4661 | 1831 |
| val | 1059 | 402 |
| test | 956 | 424 |

Fallback images are separated at filename-group level only. Physical-leaf
separation is **not** guaranteed for them.

## Cross-class groups

A group holding two disease classes is a label conflict on one physical leaf.
It is kept, never relabelled or removed, and must stay in train so it cannot
become evaluation evidence.

| group | classes | split |
|---|---|---|
| `GH_HL|KEY|170` | Late_blight, healthy | train |
| `GH_HL|KEY|173` | Late_blight, healthy | train |

## Assertions

- total_equals_retained: **True**
- no_group_overlap: **True**
- no_sha_overlap: **True**
- all_classes_in_all_splits: **True**
- no_empty_split: **True**
- cross_class_groups_train_only: **True**
