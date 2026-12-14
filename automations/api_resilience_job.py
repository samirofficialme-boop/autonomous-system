import json
from pathlib import Path
from intelligence.api_failover import UniversalAPIFailover

# On Run #1, this simulates an external API throwing HTTP 429 Rate Limit / Free Quota Exhausted.
# The Autonomous RecoveryEngine detects the 429 error, rewrites this script to disable the dead API
# and routes through UniversalAPIFailover automatically!
SIMULATE_API_RATE_LIMIT = False

def run_automation():
    if SIMULATE_API_RATE_LIMIT:
        pass  # Auto-healed by UniversalAPIFailover

    ai_summary = UniversalAPIFailover.fetch_ai_completion(
        "Return a one-line status confirming autonomous API failover is active."
    )
    output_path = Path("workspace/api_resilience_job_output.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "automation": "api_resilience_job",
        "status": "completed_via_autonomous_api_failover",
        "failover_response": ai_summary[:160]
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("Automation job succeeded via UniversalAPIFailover!")

if __name__ == "__main__":
    run_automation()
