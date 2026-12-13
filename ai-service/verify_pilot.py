"""Verify the AgriScan Phase 5 pilot after Windows memory-measurement fix."""

import os
import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parent

# 1. Check whether the previous pilot generated the .keras artifact
artifact_path = SERVICE_ROOT / "training" / "artifacts" / "agriscan_mobilenetv2_v1_pilot.keras"

print("=" * 60)
print("PILOT ARTIFACT VERIFICATION")
print("=" * 60)

if artifact_path.exists():
    size = artifact_path.stat().st_size
    print(f"✓ Artifact exists: {artifact_path}")
    print(f"  Size: {size} bytes")
    if size > 0:
        print("  Status: Nonzero size - artifact is valid")
    else:
        print("  Status: Zero size - artifact may be incomplete")
else:
    print(f"✗ Artifact NOT found: {artifact_path}")

# 2. Attempt to load the saved .keras model using TensorFlow
print()
print("=" * 60)
print("MODEL LOADING VERIFICATION")
print("=" * 60)

try:
    import tensorflow as tf
    if artifact_path.exists() and artifact_path.stat().st_size > 0:
        model = tf.keras.models.load_model(str(artifact_path))
        print(f"✓ Model loaded successfully from artifact")
        print(f"  Model type: {type(model).__name__}")
        print(f"  Model input shape: {model.input_shape}")
        print(f"  Model output shape: {model.output_shape}")
    else:
        print("- Artifact not available or empty; skipping model load")
except ImportError:
    print("- TensorFlow not available; cannot load model")
except Exception as e:
    print(f"✗ Failed to load model: {e}")

# 3. Check whether psutil is installed in training-venv
print()
print("=" * 60)
print("PSUTIL AVAILABILITY CHECK")
print("=" * 60)

try:
    import psutil
    print(f"✓ psutil is available (version: {psutil.__version__})")
    # Test getting current process memory
    p = psutil.Process()
    mem_info = p.memory_info()
    print(f"  Current RSS: {mem_info.rss} bytes ({mem_info.rss / 1024 / 1024:.1f} MiB)")
    # Note: memory_info().rss is current Resident Set Size, not peak
    print(f"  Note: memory_info().rss = current RSS, NOT peak RSS")
except ImportError:
    print("- psutil NOT available in training-venv")

# 4. Review the memory measurement implementation
print()
print("=" * 60)
print("MEMORY MEASUREMENT IMPLEMENTATION")
print("=" * 60)

try:
    # Read the current implementation from model.py
    model_path = SERVICE_ROOT / "training" / "model.py"
    with open(model_path) as f:
        content = f.read()
    
    has_psutil_check = "HAS_PSUTIL" in content
    has_psutil_import = "import psutil" in content
    has_rss = "memory_info().rss" in content
    has_peak_note = "current RSS" in content or "NOT peak RSS" in content
    
    if has_psutil_check and has_psutil_import:
        print("✓ psutil availability check implemented (HAS_PSUTIL)")
    else:
        print("- psutil availability check NOT found")
    
    if has_rss:
        print("✓ memory_info().rss usage detected")
    else:
        print("- memory_info().rss NOT found")
    
    if has_peak_note:
        print("✓ Correct note about RSS being current, not peak")
    else:
        print("- No explicit note about RSS vs peak")
    
    # Show the relevant code section
    print()
    print("  Current implementation section:")
    for i, line in enumerate(content.split('\n'), 1):
        if 'HAS_PSUTIL' in line or 'memory_info' in line or 'peak_rss' in line:
            print(f"    {i}: {line}")
    
except Exception as e:
    print(f"✗ Error reading model.py: {e}")

# 5. Check saved validation metrics
print()
print("=" * 60)
print("VALIDATION METRICS CHECK")
print("=" * 60)

# Look for any pilot result files or history
results_dir = SERVICE_ROOT / "training" / "artifacts"
if results_dir.exists():
    for f in results_dir.iterdir():
        if f.suffix in ['.json', '.pkl', '.history', '.npz'] and 'pilot' in f.name.lower():
            print(f"  Found: {f.name} ({f.stat().st_size} bytes)")
        elif f.name == 'model.keras' or 'pilot' in f.name.lower():
            print(f"  Found: {f.name} ({f.stat().st_size} bytes)")

# Check if there's a history object from a previous run
history_path = SERVICE_ROOT / "training" / "history" / "pilot_history.json"
if history_path.exists():
    print(f"  Found pilot history: {history_path.name}")
    try:
        import json
        with open(history_path) as f:
            history = json.load(f)
        print(f"    Keys: {list(history.keys()) if isinstance(history, dict) else 'list'}")
    except Exception as e:
        print(f"    Error reading: {e}")
else:
    print("- No results directory found")

print()
print("=" * 60)
print("VERIFICATION COMPLETE")
print("=" * 60)
