import os
import sys
import subprocess
from pathlib import Path
from security.policy_engine import PolicyEngine

class ExecutionEngine:
    def __init__(self, policy: PolicyEngine):
        self.policy = policy

    def run_python_script(self, script_path: str, args: list = None, timeout: int = 120) -> dict:
        args = args or []
        cmd_str = f"{sys.executable} {script_path} {' '.join(args)}"
        if not self.policy.validate_command(cmd_str):
            return {"returncode": 126, "stdout": "", "stderr": "Command blocked by Security PolicyEngine"}

        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path.cwd())

        try:
            res = subprocess.run(
                [sys.executable, script_path] + args,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env
            )
            return {
                "returncode": res.returncode,
                "stdout": res.stdout,
                "stderr": res.stderr
            }
        except subprocess.TimeoutExpired as e:
            return {
                "returncode": 124,
                "stdout": e.stdout or "",
                "stderr": f"TimeoutExpired: Process exceeded {timeout} seconds"
            }
        except Exception as e:
            return {
                "returncode": 1,
                "stdout": "",
                "stderr": str(e)
            }
