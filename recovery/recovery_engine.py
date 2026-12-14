import ast
from pathlib import Path
from monitoring.logger import logger
from recovery.error_analyzer import ErrorAnalyzer
from environment.environment_builder import EnvironmentBuilder
from intelligence.ai_router import AIRouter
from core.state_manager import StateManager

class RecoveryEngine:
    def __init__(self, state: StateManager, env_builder: EnvironmentBuilder, ai_router: AIRouter, self_evolver=None):
        self.state = state
        self.analyzer = ErrorAnalyzer()
        self.env_builder = env_builder
        self.ai_router = ai_router
        self.self_evolver = self_evolver

    def attempt_recovery(self, task: dict, stderr: str, returncode: int) -> bool:
        task_id = task["task_id"]
        diagnosis = self.analyzer.classify(stderr, returncode)
        err_type = diagnosis["type"]
        action = diagnosis["action"]

        logger.log("WARNING", "RecoveryEngine", f"Diagnosed failure for task {task_id}", diagnosis)

        # If the system encountered a new unclassified weakness, trigger SelfEvolver to upgrade the system itself!
        if action == "EVOLVE_AND_PATCH" and self.self_evolver:
            self.self_evolver.evolve_error_analyzer(stderr)
            action = "SELF_PATCH_CODE"

        if self.state.has_strategy_failed_recently(task_id, err_type, action):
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

        elif action in ("SELF_PATCH_CODE", "FAILOVER_AND_PATCH_API"):
            script_path = task["payload"].get("script_path")
            if script_path and Path(script_path).exists():
                success = self._self_patch_script(Path(script_path), stderr, task["payload"].get("prompt", "Fix the script and replace failing API with UniversalAPIFailover"))

        self.state.record_recovery(task_id, err_type, action, success)
        return success

    def _self_patch_script(self, script_path: Path, error_trace: str, prompt: str) -> bool:
        broken_code = script_path.read_text(encoding="utf-8")
        logger.log("INFO", "RecoveryEngine", f"Initiating autonomous repair on {script_path.name}")

        patched_code = self.ai_router.generate_code_or_fix(
            prompt=prompt,
            broken_code=broken_code,
            error_trace=error_trace
        )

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
