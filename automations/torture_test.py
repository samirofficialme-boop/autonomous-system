import json
from pathlib import Path
import bs4  # TRAP 1: Library is NOT installed in requirements.txt!
from intelligence.api_failover import UniversalAPIFailover

# TRAP 2: Simulates primary API throwing HTTP 429 Rate Limit on first run
SIMULATE_API_RATE_LIMIT = True

def run_torture_test():
    # Parse HTML using BeautifulSoup (bs4)
    soup = bs4.BeautifulSoup("<html><body><h1>Autonomous Torture Test Passed!</h1></body></html>", "html.parser")
    extracted_heading = soup.find("h1").text

    if SIMULATE_API_RATE_LIMIT:
        raise RuntimeError("HTTP 429 Rate Limit Exceeded: Primary API quota dead")

    # TRAP 3: Deliberate fatal math bug in code
    efficiency_score = 500 / 0

    ai_note = UniversalAPIFailover.fetch_ai_completion("Confirm 3-stage self-healing torture test succeeded.")

    out_file = Path("workspace/torture_test_output.json")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps({
        "test": "triple_failure_torture_test",
        "scraped_html": extracted_heading,
        "efficiency_score": efficiency_score,
        "ai_failover_note": ai_note[:120],
        "status": "SURVIVED_ALL_3_TRAPS"
    }, indent=2), encoding="utf-8")
    print("TORTURE TEST COMPLETED SUCCESSFULLY!")

if __name__ == "__main__":
    run_torture_test()
