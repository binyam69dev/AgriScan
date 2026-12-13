# G2 near-duplicate decisions — applied record

Applied: 2026-12-12
Source of approval: human review of the 98 contact sheets and the 7 pairs at pixel MAE < 10.

No image file was deleted. Removal is **logical**: `status = near_duplicate_removed` in
`manifests/raw.csv`. All 9,350 raw JPEGs remain byte-for-byte intact on disk.

## Approved removals (3)

Representative = lexicographically first path of the pair, as approved.

| Cluster | Remove | Keep (representative) | MAE |
|---|---|---|---:|
| ND0051 | `Tomato___Late_blight/a7f4ecd0-7040-4a9f-830e-7b4572277d2d___GHLB2 Leaf 8937.JPG` | `Tomato___Late_blight/35baedd2-975e-4a48-b468-5b7203bab631___GHLB2 Leaf 8936.JPG` | 7.98 |
| ND0045 | `Tomato___Late_blight/cf0469e3-6a8c-4d3b-a1d3-43b99619b472___GHLB2 Leaf 8699.JPG` | `Tomato___Late_blight/15313d25-7420-46aa-a28d-92e4b631233e___GHLB2 Leaf 8698.JPG` | 8.69 |
| ND0015 | `Tomato___Late_blight/7f533ee8-1d72-486e-b2a6-b5ef2ac7cc88___GHLB2 Leaf 8837.JPG` | `Tomato___Late_blight/2159d0f7-09ef-46ad-ad49-749e8ce1becc___GHLB2 Leaf 8836.JPG` | 9.79 |

ND0015 contains a third image outside the approved pair:
`Tomato___Bacterial_spot/2e44b9e9-05f3-4465-9747-b90a5ea44579___UF.GRC_BS_Lab Leaf 0224.JPG`.
It was set to an explicit `keep` so the cluster is fully decided. It is retained.

## Retained despite being candidates (explicit `keep`)

| Cluster | Reason |
|---|---|
| ND0047 | Same leaf, same split. Approved to keep both. |
| ND0044 | Same leaf, same split. Approved to keep both. |
| ND0039 | Same leaf, same split. Approved to keep both. |
| ND0020 | Same leaf, same leaf group. Approved to keep both. |

## Still pending — unresolved

| Cluster | Images | Class combination | Reason |
|---|---|---|---|
| ND0067 | 2 | `healthy` (GH_HL Leaf 170.1) + `Late_blight` (GH_HL Leaf 170) | Identity not established; potential label conflict. Not merged, not removed. |
| 93 clusters | 226 | various | Not reviewed in this approval round. All retained. |

236 decision rows: 229 `pending`, 4 `keep`, 3 `remove`.

## Decision file semantics

`decisions/near_duplicate_decisions.csv` is image-level (one row per image in a cluster);
the effect is cluster-level. Enforced by `tools/audit_dataset.py::apply_decisions`:

1. any member `pending` → cluster retained untouched;
2. any member value outside `keep|remove|pending` → cluster invalid, retained;
3. no member `keep` → cluster would be emptied → invalid, retained;
4. otherwise the `remove` members are dropped and the rest retained.

`cluster_id` is informational; `image_path` is the key. The template is only written when
the file does not exist, so edits are never overwritten.

## Updated dataset counts

| Item | Count |
|---|---:|
| Raw JPEGs on disk (unchanged) | 9,350 |
| Raw bytes on disk | 149,580,002 |
| Retained | 9,333 |
| — exact duplicates dropped | 14 |
| — near duplicates removed by decision | 3 |
| Near-duplicate clusters | 98 |
| Near-duplicate candidate pairs | 143 |
| Invalid clusters | 0 |
| Unique leaf groups (retained) | 4,328 |
| — reliable leaf-map groups | 6,676 images |
| — filename-fallback groups | 2,657 images |

Per class retained:

| Class | Retained | Dropped |
|---|---:|---:|
| Bacterial_spot | 2,127 | 0 |
| Early_blight | 1,000 | 0 |
| Late_blight | 1,898 | 11 (8 exact + 3 near) |
| Leaf_Mold | 952 | 0 |
| Septoria_leaf_spot | 1,771 | 0 |
| healthy | 1,585 | 6 (6 exact) |
| **Total** | **9,333** | **17** |

## Gate state

Splits: 0 files. Processed images: 0. Training: not started. Backend: unmodified.

Remaining caution: 93 clusters (226 images) are still `pending` and therefore retained.
They may still cross a split boundary. ND0067 is an open label conflict in the source.
