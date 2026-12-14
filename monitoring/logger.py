import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

class AutonomousLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / "system_events.jsonl"

        self.logger = logging.getLogger("AutonomousOS")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter(
                "[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%H:%M:%S"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def log(self, level: str, component: str, event: str, details: dict = None):
        details = details or {}
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level.upper(),
            "component": component,
            "event": event,
            "details": details,
        }
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        msg = f"[{component}] {event}"
        if details:
            msg += f" | {json.dumps(details, ensure_ascii=False)}"

        if level.lower() == "error":
            self.logger.error(msg)
        elif level.lower() == "warning":
            self.logger.warning(msg)
        else:
            self.logger.info(msg)

logger = AutonomousLogger()
