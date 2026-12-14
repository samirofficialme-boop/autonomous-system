import ast
from pathlib import Path
from monitoring.logger import logger
from recovery.error_analyzer import ErrorAnalyzer
from environment.environment_builder import EnvironmentBuilder
from intelligence.ai_router import AIRouter
from core.state_manager import StateManager

class RecoveryEngine:
    """
    Autonomous Self-Healing Engine.
    Diagnoses failures, repairs environments, or rewrites broken source code
    with AST verification before resuming from checkpoint.
    """
    def __init__(self, state: StateManager, env_builder: EnvironmentBuilder, ai_router: AIRouter):
        self.state = state
        self.analyzer = ErrorAnalyzer()
        self.env_builder = env_builder
        self.ai_router = ai_router

    def attempt_recovery(self, task: dict, stderr: str, returncode: int) -> bool:
        task_id = task["task_id"]
        diagnosis = self.analyzer.classify(stderr, returncode)
        err_type = diagnosis["type"]
        action = diagnosis["action"]

        logger.log("WARNING", "RecoveryEngine", f"Diagnosed failure for task {task_id}", diagnosis)

        if self.state.has_strategy_failed_recently(task_id, err_type, action):
            logger.log("WARNING", "RecoveryEngine", "Strategy failed previously; escalating to AI Code Refactor")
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
            task["payload"]["quality_flag"] = "-ql"  # e.g., Manim low-memory/low-res fallback
            logger.log("INFO", "RecoveryEngine", "Switched task to low-memory chunked mode")
            success = True

        elif action == "SELF_PATCH_CODE":
            script_path = task["payload"].get("script_path")
            if script_path and Path(script_path).exists():
                success = self._self_patch_script(Path(script_path), stderr, task["payload"].get("prompt", "Fix the script"))

        self.state.record_recovery(task_id, err_type, action, success)
        return success

    def _self_patch_script(self, script_path: Path, error_trace: str, prompt: str) -> bool:
        broken_code = script_path.read_text(encoding="utf-8")
        logger.log("INFO", "RecoveryEngine", f"Initiating autonomous code repair on {script_path.name}")

        patched_code = self.ai_router.generate_code_or_fix(
            prompt=prompt,
            broken_code=broken_code,
            error_trace=error_trace
        )

        try:
            # Verify valid Python AST before overwriting file
            ast.parse(patched_code)
            backup_path = script_path.with_suffix(".py.bak")
            backup_path.write_text(broken_code, encoding="utf-8")
            script_path.write_text(patched_code, encoding="utf-8")
            logger.log("INFO", "RecoveryEngine", f"AST-verified self-patch applied to {script_path.name}")
            return True
        except SyntaxError as e:
            logger.log("ERROR", "RecoveryEngine", "Generated patch failed AST syntax validation", {"error": str(e)})
            return False
