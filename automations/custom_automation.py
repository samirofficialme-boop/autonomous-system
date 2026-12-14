import json
from pathlib import Path
from intelligence.api_failover import UniversalAPIFailover

def run_job():
    res = UniversalAPIFailover.fetch_ai_completion("Create a YouTube shorts funny video for America's audience")
    out = Path('workspace/custom_automation_output.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'task': "Create a YouTube shorts funny video for America's audience", 'status': 'completed', 'result': res}, indent=2), encoding='utf-8')
    print('Completed task:', 'custom_automation')

if __name__ == '__main__':
    run_job()
