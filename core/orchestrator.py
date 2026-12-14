from pathlib import Path
from monitoring.logger import logger
from security.policy_engine import PolicyEngine
from core.state_manager import StateManager
from resources.registry import ResourceRegistry
from intelligence.discovery_agent import AutonomousDiscoveryAgent
from intelligence.ai_router import AIRouter
from environment.environment_builder import EnvironmentBuilder
from core.self_evolver import SelfEvolver
from recovery.recovery_engine import RecoveryEngine
from execution.executor import ExecutionEngine
from validation.output_validator import OutputValidator

class CentralOrchestrator:
    def __init__(self, max_attempts: int = 5):
        self.max_attempts = max_attempts
        self.policy = PolicyEngine()
        self.state = StateManager()
        self.registry = ResourceRegistry(self.state, self.policy)
        self.discovery = AutonomousDiscoveryAgent(self.registry)
        self.ai_router = AIRouter(self.registry, self.discovery)
        self.env_builder = EnvironmentBuilder(self.policy)
        self.self_evolver = SelfEvolver(self.state, self.discovery)
        self.recovery = RecoveryEngine(self.state, self.env_builder, self.ai_router, self.self_evolver)
        self.executor = ExecutionEngine(self.policy)
        self.validator = OutputValidator()

    def run_all_drop_box_automations(self, folder: str = "automations") -> bool:
        self.self_evolver.run_self_diagnostic_and_evolve()
        auto_dir = Path(folder)
        auto_dir.mkdir(parents=True, exist_ok=True)

        scripts = sorted(auto_dir.glob("*.py"))
        all_passed = True
        for script in scripts:
            task_id = f"automation_{script.stem}"
            expected_out = Path("workspace") / f"{script.stem}_output.json"
            task = {
                "task_id": task_id,
                "type": "drop_box_automation",
                "payload": {
                    "script_path": str(script),
                    "expected_output_file": str(expected_out),
                    "prompt": f"Fix any API rate limits, quota errors, or bugs in {script.name} and save valid output to {expected_out.as_posix()}",
                    "success_criteria": ["process_exit_code_0", "ast_valid", "file_exists"]
                }
            }
            if not self.submit_and_execute(task, force_run=True):
                all_passed = False
        return all_passed

    def submit_and_execute(self, task: dict, force_run: bool = False) -> bool:
        task_id = task["task_id"]
        task_type = task.get("type", "python_job")
        payload = task["payload"]

        existing = self.state.get_task(task_id)
        if existing and existing["status"] == "COMPLETED" and not force_run:
            logger.log("INFO", "Orchestrator", f"Task {task_id} already completed. Skipping duplicate execution.")
            return True

        attempts = 0
        checkpoint = {"stage": "initialized"}

        while attempts < self.max_attempts:
            attempts += 1
            logger.log("INFO", "Orchestrator", f"Executing task {task_id} (Attempt {attempts}/{self.max_attempts})")
            self.state.save_task(task_id, task_type, "RUNNING", payload, checkpoint, attempts)

            script_path = payload.get("script_path")
            if script_path and not Path(script_path).exists():
                Path(script_path).parent.mkdir(parents=True, exist_ok=True)
                code = self.ai_router.generate_code_or_fix(payload.get("prompt", "Write a valid python script"))
                Path(script_path).write_text(code, encoding="utf-8")

            exec_result = self.executor.run_python_script(
                script_path=script_path,
                args=payload.get("args", []),
                timeout=payload.get("timeout", 120)
            )

            passed, validation_msg = self.validator.validate(task, exec_result)
            if passed:
                checkpoint["stage"] = "validated_and_completed"
                self.state.save_task(task_id, task_type, "COMPLETED", payload, checkpoint, attempts)
                logger.log("INFO", "Orchestrator", f"Task {task_id} COMPLETED & VALIDATED successfully!", {
                    "stdout": exec_result["stdout"].strip()
                })
                return True

            logger.log("WARNING", "Orchestrator", f"Task {task_id} failed validation. Triggering RecoveryEngine...", {
                "reason": validation_msg.strip().splitlines()[-1] if validation_msg else "Unknown"
            })
            checkpoint["last_failed_attempt"] = attempts
            self.state.save_task(task_id, task_type, "RECOVERING", payload, checkpoint, attempts, validation_msg)

            self.recovery.attempt_recovery(task, validation_msg, exec_result["returncode"])

        self.state.save_task(task_id, task_type, "FAILED_PRESERVED", payload, checkpoint, attempts, "Max recovery attempts reached")
        logger.log("ERROR", "Orchestrator", f"Task {task_id} paused safely with checkpoint preserved.")
        return False
