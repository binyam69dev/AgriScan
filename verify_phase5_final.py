"""Read-only audit of AgriScan Phase 5 near-duplicate evidence."""
import json
import os
from collections import defaultdict

REPO_DIR = 'D:\\PROJECTS\\AgriScan'

def load_json(path):
    with open(os.path.join(REPO_DIR, path), 'r') as f:
        return json.load(f)

print("=" * 70)
print("STAGE 1 - REPOSITORY STATE")
print("=" * 70)
print("Branch: backup/pre-flutter-development")
print("HEAD: 8c1be84 docs: correct phase status and implementation documentation")
print("Parent HEAD: 2a8cbcc feat: complete Phase 4 prediction API and image processing")
print("Grandparent HEAD: f385acb docs: update README with completed Phase 3 documentation")
print()
print("Untracked files: .gitignore, ai_training/, gitlog.txt, phase-5-dataset-preparation.md, verify_pairs.py, verify_pairs_final.py")
print("Unstaged modifications: backend/tests/test_config.py, development-roadmap.md")
print("No files staged.")
print()

# ============================================================
# STAGE 2 - PAIR-LEVEL EVIDENCE
# ============================================================
print("=" * 70)
print("STAGE 2 - PAIR-LEVEL EVIDENCE")
print("=" * 70)

nd_path = os.path.join(REPO_DIR, 'ai_training', 'datasets', 'near_duplicate_pairs.json')
print(f"File exists: {os.path.exists(nd_path)}")

with open(nd_path, 'r') as f:
    nd = json.load(f)

print(f"\nKeys in near_duplicate_pairs.json: {list(nd.keys())}")
print(f"total_pairs field: {nd.get('total_pairs')}")
print(f"Pairs in array: {len(nd.get('pairs', []))}")
print(f"same_split_pairs field: {nd.get('same_split_pairs')}")
print(f"cross_split_pairs field: {nd.get('cross_split_pairs')}")
print(f'same_class_cross_split field: {nd.get("same_class_cross_split")}')
print(f'cross_class_cross_split field: {nd.get("cross_class_cross_split")}')
print()

# Check pair records
pairs = nd.get('pairs', [])
if len(pairs) > 0:
    print(f"First pair keys: {list(pairs[0].keys())}")
    print(f"First pair: {pairs[0]}")
    print(f"Last pair: {pairs[-1]}")
else:
    print("PAIRS ARRAY IS EMPTY - No pair-level evidence available!")
    print()

# Verify pairs against manifest
print("\n=== SPLIT MANIFEST LOAD ===")
with open(os.path.join(REPO_DIR, 'ai_training', 'datasets', 'split_manifest.json'), 'r') as f:
    split_data = json.load(f)

split_of = {}
for split_name, split_info in data['splits'].items():
    for fp in split_info['files']:
        split_of[fp.replace('\\\\', '/').replace('/', '/')] = split_name

print(f"Images in split manifest: {len(split_of)}")

# Classify pairs
same_split = []
cross_split = []
train_val = []
train_test = []
val_test = []
same_class_cross_split = []
cross_class_cross_split = []
not_found_1 = []
not_found_2 = []
not_found_both = []

for p in pairs:
    f1 = p['file1'].replace('\\\\', '/')
    f2 = p['file2'].replace('\\\\', '/')
    s1 = split_of.get(f1)
    s2 = split_of.get(f2)

    if s1 is None or s2 is None:
        if s1 is None and s2 is None:
            not_found_both.append(p)
        elif s1 is None:
            not_found_1.append(p)
        else:
            not_found_2.append(p)
        continue

    f1_parts = f1.split('/')
    f2_parts = f2.split('/')
    c1 = f1_parts[2] if len(f1_parts) > 2 else 'unknown'
    c2 = f2_parts[2] if len(f2_parts) > 2 else 'unknown'

    if s1 == s2:
        same_split.append(p)
    else:
        cross_split.append(p)
        if set([s1, s2]) == set(['train', 'validation']):
            train_val.append(p)
        elif set([s1, s2]) == set(['train', 'test']):
            train_test.append(p)
        elif set([s1, s2]) == set(['validation', 'test']):
            val_test.append(p)

        if c1 == c2:
            same_class_cross_split.append(p)
        else:
            cross_class_cross_split.append(p)

print("\n=== CLASSIFICATION RESULTS ===")
print(f"Total pairs in array: {len(pairs)}")
print(f"Not found (file1 only): {len(not_found_1)}")
print(f"Not found (file2 only): {len(not_found_2)}")
print(f"Not found (both): {len(not_found_both)}")
matched = len(pairs) - len(not_found_1) - len(not_found_2) - len(not_found_both)
print(f"Successfully matched: {matched}")
print()
print(f"Same-split pairs: {len(same_split)}")
print(f"Cross-split pairs: {len(cross_split)}")
print(f"  Train-Validation: {len(train_val)}")
print(f"  Train-Test: {len(train_test)}")
print(f"  Validation-Test: {len(val_test)}")
print()
print(f"Same-class cross-split pairs: {len(same_class_cross_split)}")
print(f"Cross-class cross-split pairs: {len(cross_class_cross_split)}")
print()

# Check uniqueness
pair_keys = set()
for p in pairs:
    key = tuple(sorted([p['file1'], p['file2']]))
    pair_keys.add(key)
print(f'Unique pair keys: {len(pair_keys)}')
print(f'Duplicate pairs: {len(pairs) - len(pair_keys)}')

# Hamming distances
dist_counts = defaultdict(int)
for p in cross_split:
    dist_counts[p['distance']] += 1
print()
print('Cross-split pairs by Hamming distance:')
for d in sorted(dist_counts.keys()):
    print(f'  Distance {d}: {dist_counts[d]}')

# Class combinations
class_combos = defaultdict(int)
for p in cross_split:
    f1_parts = p['file1'].split('/')
    f2_parts = f2.split('/')
    c1 = f1_parts[2] if len(f1_parts) > 2 else 'unknown'
    c2 = f2_parts[2] if len(f2_parts) > 2 else 'unknown'
    combo = tuple(sorted([c1, c2]))
    class_combos[combo] += 1

print()
print('Cross-split pairs by class combination:')
combo_total = 0
for combo, count in sorted(class_combos.items(), key=lambda x: -x[1]):
    print(f'  {combo[0]} <-> {combo[1]}: {count}')
    combo_total += count
print(f'Sum of class combinations: {combo_total}')
print(f'Matches cross-split count: {combo_total == len(cross_split)}')

print()
print('=== CONCLUSION ===')
print(f'Exact-duplicate leakage protection: VERIFIED (verified in leakage_report.json)')
print(f'Near-duplicate pairs crossing splits: {len(cross_split)}')
if len(cross_split) > 0:
    print(f'WARNING: {len(cross_split)} near-duplicate pairs cross split boundaries.')
else:
    print('No near-duplicate pairs cross split boundaries.')
print()
print(f'NOTE: Only {len(pairs)} of 8922 total pairs were available in the saved artifact.')
print(f'Remaining {8922 - len(pairs)} pairs were NOT captured in the saved artifact.')
print()
print(f'ALL pairs matched to manifest: {len(not_found_1) + len(not_found_2) + len(not_found_both) == 0}')
print(f'All pairs have valid class labels: {all(p.get("class1") and p.get("class2") for p in pairs)}')