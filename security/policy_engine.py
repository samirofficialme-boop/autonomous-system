import re
from monitoring.logger import logger

class PolicyEngine:
    """
    Enforces 100% Free Resource usage and Safe Autonomous Execution
    without ever pausing for human permission.
    """
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.blocked_patterns = [
            r"rm\s+-rf\s+/$",
            r"mkfs\.",
            r"dd\s+if=",
            r":\(\)\{\s*:\|:\&\s*\};:",
            r"shutdown\s+",
            r"reboot\b"
        ]

    def validate_resource(self, resource: dict) -> bool:
        cost = str(resource.get("cost", "free")).lower()
        if cost != "free":
            logger.log("WARNING", "PolicyEngine", "Blocked non-free resource automatically", {
                "provider": resource.get("provider"),
                "cost": cost
            })
            return False
        return True

    def validate_command(self, command: str) -> bool:
        for pattern in self.blocked_patterns:
            if re.search(pattern, command):
                logger.log("ERROR", "PolicyEngine", "Blocked destructive shell command", {"command": command})
                return False
        return True

    def can_auto_heal(self) -> bool:
        # Full autonomy enabled: never waits for user approval
        return True
