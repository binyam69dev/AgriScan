"""Run Phase 5.3 tests and report results."""
import subprocess
import sys

def run_test(test_name):
    cmd = [
        'cmd.exe', '/c',
        f'cd D:\\PROJECTS\\AgriScan\\ai-service && .\\training-venv\\Scripts\\python.exe -m pytest training/tests/test_pilot.py::{test_name} -v --tb=short'
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120000)
    return result.stdout, result.stderr, result.returncode

tests = ['test_model_constructs', 'test_pilot_runs_without_test_access', 'test_artifact_format']
results = {}

for test in tests:
    stdout, stderr, rc = run_test(test)
    results[test] = {
        'stdout': stdout,
        'stderr': stderr,
        'returncode': rc,
        'passed': 'PASSED' in stdout,
        'failed': 'FAILED' in stdout
    }
    print(f"=== {test} ===")
    print(f"Return code: {rc}")
    print(f"Passed: {results[test]['passed']}")
    print(f"Failed: {results[test]['failed']}")
    print(f"stdout: {stdout[:500]}")
    print(f"stderr: {stderr[:500]}")
    print()

# Summary
print("=" * 60)
print("SUMMARY")
print("=" * 60)
for test, result in results.items():
    status = "PASS" if result['passed'] else "FAIL"
    print(f"{test}: {status} (rc={result['returncode']})")