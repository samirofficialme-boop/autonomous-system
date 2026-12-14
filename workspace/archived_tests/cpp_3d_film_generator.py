import json
import os
import re
from pathlib import Path
from intelligence.cpp_3d_director import Cpp3DStyleDirector

def run_job():
    query = os.environ.get("STYLE_QUERY") or "503"
    adapt = str(os.environ.get("ADAPT_WITH_AI", "false")).lower() == "true"
    video_name = re.sub(r"[^a-zA-Z0-9_-]", "_", os.environ.get("VIDEO_NAME") or "cpp_3d_film")

    director = Cpp3DStyleDirector()
    report = director.execute_full_skill_pipeline(query=query, output_name=video_name, adapt_with_ai=adapt)

    out_json = Path("workspace/cpp_3d_film_generator_output.json")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Rendered 3D C++20 film: {report['video_file']}")

if __name__ == "__main__":
    run_job()
