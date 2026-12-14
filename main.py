import sys
import json
from pathlib import Path
from core.orchestrator import CentralOrchestrator
from monitoring.logger import logger

def run_self_healing_acceptance_test():
    """
    Demonstrates 100% Autonomous Self-Healing without human intervention:
    Creates a broken Python task with a deliberate bug (ZeroDivisionError / NameError)
    and verifies that the Orchestrator diagnoses, self-patches the code, validates the output file,
    and completes the task automatically.
    """
    logger.log("INFO", "Main", "=== STARTING AUTONOMOUS SELF-HEALING ACCEPTANCE TEST ===")
    orchestrator = CentralOrchestrator(max_attempts=4)

    workspace = Path("workspace")
    workspace.mkdir(exist_ok=True)
    broken_script = workspace / "auto_heal_demo_task.py"
    output_json = workspace / "verified_output.json"

    if output_json.exists():
        output_json.unlink()

    # Deliberately plant a broken script that crashes on run #1
    broken_script.write_text(
        "import json\n"
        "from pathlib import Path\n\n"
        "# Deliberate bug planted to test autonomous self-healing:\n"
        "result_value = 100 / 0\n"
        "data = {'status': 'healed_and_verified', 'value': result_value}\n"
        f"Path('{output_json.as_posix()}').write_text(json.dumps(data), encoding='utf-8')\n"
        "print('Successfully generated verified output!')\n",
        encoding="utf-8"
    )

    task = {
        "task_id": "self_healing_acceptance_001",
        "type": "python_automation",
        "payload": {
            "script_path": str(broken_script),
            "expected_output_file": str(output_json),
            "prompt": (
                f"Fix the ZeroDivisionError in the script so it computes a valid number "
                f"and writes the JSON file to '{output_json.as_posix()}'."
            ),
            "success_criteria": ["process_exit_code_0", "ast_valid", "file_exists"]
        }
    }

    success = orchestrator.submit_and_execute(task)
    if success:
        logger.log("INFO", "Main", "=== ACCEPTANCE TEST PASSED: SYSTEM HEALED ITSELF AUTOMATICALLY! ===")
        print("\n[VERIFIED OUTPUT CONTENT]:", output_json.read_text(encoding="utf-8"))
        return 0
    else:
        logger.log("ERROR", "Main", "=== ACCEPTANCE TEST FAILED ===")
        return 1

if __name__ == "__main__":
    sys.exit(run_self_healing_acceptance_test())
