"""Extract pilot metrics from run_pilot() result."""
from training.model import run_pilot
import json

result = run_pilot("training_configs/mobilenetv2_baseline.json", batch_size=8)
print(json.dumps(result, indent=2))