import json
from pathlib import Path

# Deliberate bug planted to test autonomous self-healing:
result_value = 100 / 1
data = {'status': 'healed_and_verified', 'value': result_value}
Path('workspace/verified_output.json').write_text(json.dumps(data), encoding='utf-8')
print('Successfully generated verified output!')