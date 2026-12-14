import ast
import re
from pathlib import Path
from monitoring.logger import logger
from recovery.error_analyzer import ErrorAnalyzer
from environment.environment_builder import EnvironmentBuilder
from intelligence.ai_router import AIRouter
from core.state_manager import StateManager

class RecoveryEngine:
    """
    Upgraded Autonomous Recovery Engine:
    Parses multi-file Python tracebacks to locate the EXACT .py file inside the repository
    that raised the exception (whether in automations/, intelligence/, core/, or resources/)
    and repairs that specific file.
    """
    def __init__(self, state: StateManager, env_builder: EnvironmentBuilder, ai_router: AIRouter, self_evolver=None):
        self.state = state
        self.analyzer = ErrorAnalyzer()
        self.env_builder = env_builder
        self.ai_router = ai_router
        self.self_evolver = self_evolver

    def _locate_faulty_file_from_traceback(self, stderr: str, fallback_script: str) -> Path:
        root = Path.cwd().resolve()
        matches = re.findall(r'File "([^"]+\.py)", line (\d+)', stderr or "")
        for file_str, line_no in reversed(matches):
            cand = Path(file_str)
            if not cand.is_absolute():
                cand = (root / cand).resolve()
            else:
                cand = cand.resolve()
            # Ensure the file is inside our project directory and not in /usr/lib or site-packages
            if cand.exists() and str(cand).startswith(str(root)) and "site-packages" not in str(cand):
                logger.log("INFO", "RecoveryEngine", f"Traceback Locator pinpointed exact faulty file: {cand.relative_to(root)} (line {line_no})")
                return cand
        return Path(fallback_script)

    def attempt_recovery(self, task: dict, stderr: str, returncode: int) -> bool:
        task_id = task["task_id"]
        diagnosis = self.analyzer.classify(stderr, returncode)
        err_type = diagnosis["type"]
        action = diagnosis["action"]

        logger.log("WARNING", "RecoveryEngine", f"Diagnosed failure for task {task_id}", diagnosis)

        if action == "EVOLVE_AND_PATCH" and self.self_evolver:
            self.self_evolver.evolve_error_analyzer(stderr)
            action = "SELF_PATCH_CODE"

        success = False

        if action == "INSTALL_PACKAGE":
            pkg = diagnosis["target"]
            success = self.env_builder.install_python_package(pkg)

        elif action == "PROVISION_BINARY" and diagnosis["target"] == "ffmpeg":
            exe = self.env_builder.ensure_ffmpeg()
            success = bool(exe)

        elif action == "LOW_MEMORY_CHUNK_MODE":
            task["payload"]["low_memory_mode"] = True
            success = True

        else:
            default_script = task["payload"].get("script_path", "")
            target_file = self._locate_faulty_file_from_traceback(stderr, default_script)
            if target_file and target_file.exists():
                success = self._self_patch_script(
                    target_file,
                    stderr,
                    task["payload"].get("prompt", "Fix the root cause of the traceback error")
                )

        self.state.record_recovery(task_id, err_type, action, success)
        return success

    def _self_patch_script(self, script_path: Path, error_trace: str, prompt: str) -> bool:
        broken_code = script_path.read_text(encoding="utf-8")
        logger.log("INFO", "RecoveryEngine", f"Initiating autonomous repair on {script_path}")

        patched_code = self.ai_router.generate_code_or_fix(
            prompt=prompt,
            broken_code=broken_code,
            error_trace=error_trace
        )

        if not patched_code or patched_code.strip() == broken_code.strip():
            logger.log("WARNING", "RecoveryEngine", f"No effective code diff produced for {script_path.name}")
            return False

        try:
            ast.parse(patched_code)
            backup_path = script_path.with_suffix(".py.bak")
            backup_path.write_text(broken_code, encoding="utf-8")
            script_path.write_text(patched_code, encoding="utf-8")
            logger.log("INFO", "RecoveryEngine", f"AST-verified self-patch applied to {script_path.name}")
            return True
        except SyntaxError as e:
            logger.log("ERROR", "RecoveryEngine", "Generated patch failed AST syntax validation", {"error": str(e)})
            return False
