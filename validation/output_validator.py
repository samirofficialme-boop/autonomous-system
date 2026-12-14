import ast
import shutil
import subprocess
from pathlib import Path
from monitoring.logger import logger

class OutputValidator:
    def validate(self, task: dict, exec_result: dict) -> tuple[bool, str]:
        if exec_result["returncode"] != 0:
            return False, exec_result["stderr"] or f"Non-zero exit code: {exec_result['returncode']}"

        criteria = task["payload"].get("success_criteria", ["process_exit_code_0"])
        script_path = task["payload"].get("script_path")
        expected_output = task["payload"].get("expected_output_file")

        if "ast_valid" in criteria and script_path:
            try:
                ast.parse(Path(script_path).read_text(encoding="utf-8"))
            except Exception as e:
                return False, f"AST Validation Failed: {e}"

        if "file_exists" in criteria and expected_output:
            out_path = Path(expected_output)
            if not out_path.exists() or out_path.stat().st_size == 0:
                return False, f"Expected output file missing or empty: {expected_output}"

        logger.log("INFO", "OutputValidator", f"Task {task['task_id']} passed all strict quality checks", {"criteria": criteria})
        return True, "VALIDATED"
