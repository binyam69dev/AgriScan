import sys
sys.path.insert(0, 'D:/PROJECTS/AgriScan/ai-service')

from simulators.robot_simulator import run_simulation_workflow, simulate_robot_camera
from app import create_app

app = create_app()

# Test 1: Full workflow
print('=== Test 1: Full simulation workflow ===')
result = run_simulation_workflow(app)
print('Result: label=' + result["label"] + ', confidence=' + str(result["confidence"]) + ', provider=' + result["provider"] + ', is_uncertain=' + str(result["is_uncertain"]))

# Test 2: Simulated robot camera
print()
print('=== Test 2: Simulated robot camera ===')
raw = simulate_robot_camera(app)
print('Raw response: label=' + raw.get("label") + ', provider=' + raw.get("provider") + ', is_uncertain=' + str(raw.get("is_uncertain")))