import json
import os
import re
from pathlib import Path
from intelligence.documentary_director import HistoryDocumentaryDirector

def run_documentary_factory():
    topic = os.environ.get("HISTORY_TOPIC") or "The Rise and Fall of the Roman Empire"
    duration_mode = os.environ.get("DURATION_MODE") or "3_min_medium_documentary"
    video_name = re.sub(r"[^a-zA-Z0-9_-]", "_", os.environ.get("VIDEO_NAME") or "history_documentary")

    director = HistoryDocumentaryDirector()
    report = director.produce_full_documentary(topic=topic, duration_mode=duration_mode, video_name=video_name)

    out_json = Path("workspace/history_documentary_factory_output.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Full Documentary Ready: {report['video_file']} ({report['total_duration_seconds']}s, {report['video_size_mb']} MB)")

if __name__ == "__main__":
    run_documentary_factory()
