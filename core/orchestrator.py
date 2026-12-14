from pathlib import Path
from monitoring.logger import logger
from security.policy_engine import PolicyEngine
from core.state_manager import StateManager
from resources.registry import ResourceRegistry
from intelligence.discovery_agent import AutonomousDiscoveryAgent
from intelligence.ai_router import AIRouter
from environment.environment_builder import EnvironmentBuilder
from recovery.recovery_engine import RecoveryEngine
from execution.executor import ExecutionEngine
from validation.output_validator import OutputValidator

class CentralOrchestrator:
    """
    Central Brain of the Autonomous Platform.
    Manages task state, checkpoints, execution, strict validation,
    and multi-step autonomous recovery loops.
    """
    def __init__(self, max_attempts: int = 5):
        self.max_attempts = max_attempts
        self.policy = PolicyEngine()
        self.state = StateManager()
        self.registry = ResourceRegistry(self.state, self.policy)
        self.discovery = AutonomousDiscoveryAgent(self.registry)
        self.ai_router = AIRouter(self.registry, self.discovery)
        self.env_builder = EnvironmentBuilder(self.policy)
        self.recovery = RecoveryEngine(self.state, self.env_builder, self.ai_router)
        self.executor = ExecutionEngine(self.policy)
        self.validator = OutputValidator()

    def submit_and_execute(self, task: dict) -> bool:
        task_id = task["task_id"]
        task_type = task.get("type", "python_job")
        payload = task["payload"]

        existing = self.state.get_task(task_id)
        if existing and existing["status"] == "COMPLETED":
            logger.log("INFO", "Orchestrator", f"Task {task_id} already completed. Skipping duplicate execution.")
            return True

        attempts = existing["attempts"] if existing else 0
        checkpoint = existing["checkpoint"] if existing else {"stage": "initialized"}

        while attempts < self.max_attempts:
            attempts += 1
            logger.log("INFO", "Orchestrator", f"Executing task {task_id} (Attempt {attempts}/{self.max_attempts})")
            self.state.save_task(task_id, task_type, "RUNNING", payload, checkpoint, attempts)

            # Ensure script exists or synthesize it via AI Router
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

            # Failure detected -> Trigger Autonomous Self-Healing Recovery Engine
            logger.log("WARNING", "Orchestrator", f"Task {task_id} failed validation. Triggering RecoveryEngine...", {
                "reason": validation_msg.strip().splitlines()[-1] if validation_msg else "Unknown"
            })
            checkpoint["last_failed_attempt"] = attempts
            self.state.save_task(task_id, task_type, "RECOVERING", payload, checkpoint, attempts, validation_msg)

            healed = self.recovery.attempt_recovery(task, validation_msg, exec_result["returncode"])
            if not healed:
                logger.log("WARNING", "Orchestrator", f"Primary recovery attempt could not patch immediately; retrying with updated state...")

        self.state.save_task(task_id, task_type, "FAILED_PRESERVED", payload, checkpoint, attempts, "Max recovery attempts reached")
        logger.log("ERROR", "Orchestrator", f"Task {task_id} paused safely with checkpoint preserved after {self.max_attempts} attempts.")
        return False
