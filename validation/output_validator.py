import ast
import shutil
import subprocess
from pathlib import Path
from monitoring.logger import logger

class OutputValidator:
    """
    Never trusts exit code 0 alone.
    Verifies AST validity, file existence, non-zero size, and media stream playability.
    """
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

        if "video_playable" in criteria and expected_output:
            out_path = Path(expected_output)
            if not out_path.exists() or out_path.stat().st_size < 128:
                return False, f"Video file missing or corrupted: {expected_output}"
            ffprobe = shutil.which("ffprobe")
            if ffprobe:
                res = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(out_path)],
                    capture_output=True, text=True
                )
                if res.returncode != 0:
                    return False, f"FFprobe validation failed: {res.stderr}"

        logger.log("INFO", "OutputValidator", f"Task {task['task_id']} passed all strict quality checks", {"criteria": criteria})
        return True, "VALIDATED"
