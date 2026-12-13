import os
import re

path = r'C:\Users\BinDG\.local\share\opencode\shell\7e45905b215b4ce98450ef6acc6966cc7ff6e8fb\sh_26ffcf7ea001nOxb054PUsTT53.out'

if os.path.exists(path):
    with open(path) as f:
        content = f.read()
    
    lines = content.split('\n')
    
    # Print last 30 lines
    print(f'Total lines: {len(lines)}')
    print()
    for line in lines[-30:]:
        print(line)
    
    print()
    print('=== KEY METRIC EXTRACTION ===')
    
    # Find "Wall time:" 
    for line in lines:
        if 'Wall time:' in line:
            print(f'Wall time line: {line.strip()}')
    
    # Find result dict at end of script
    # The script should have printed results at the end
    # Look for the result keywords in the last part
    for line in lines[-10:]:
        lower = line.lower()
        if 'loss:' in lower and 'val_loss' not in lower:
            print(f'Train loss: {line.strip()}')
        if 'val_loss:' in lower or 'val_accuracy:' in lower:
            print(f'Val info: {line.strip()}')
        if 'val_macro_f1' in lower or 'val_diseased' in lower:
            print(f'Metric: {line.strip()}')
else:
    print('File not found')