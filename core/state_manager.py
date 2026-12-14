import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path

class StateManager:
    def __init__(self, db_path: str = "state/autonomous_state.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._get_conn() as conn:
            c = conn.cursor()
            c.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    type TEXT,
                    status TEXT,
                    payload TEXT,
                    checkpoint TEXT,
                    attempts INTEGER DEFAULT 0,
                    last_error TEXT,
                    updated_at TEXT
                )
            ''')
            c.execute('''
                CREATE TABLE IF NOT EXISTS resources (
                    provider_id TEXT PRIMARY KEY,
                    category TEXT,
                    capability TEXT,
                    cost TEXT,
                    quota_remaining REAL,
                    reliability REAL,
                    avg_latency REAL,
                    available INTEGER,
                    metadata TEXT,
                    last_tested TEXT
                )
            ''')
            c.execute('''
                CREATE TABLE IF NOT EXISTS recovery_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    error_type TEXT,
                    strategy TEXT,
                    success INTEGER,
                    timestamp TEXT
                )
            ''')
            c.execute('''
                CREATE TABLE IF NOT EXISTS evolution_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    module_target TEXT,
                    weakness_detected TEXT,
                    upgrade_applied TEXT,
                    timestamp TEXT
                )
            ''')
            conn.commit()

    def save_task(self, task_id: str, task_type: str, status: str, payload: dict,
                  checkpoint: dict = None, attempts: int = 0, last_error: str = ""):
        now = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            conn.execute('''
                INSERT INTO tasks (task_id, type, status, payload, checkpoint, attempts, last_error, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    status=excluded.status,
                    payload=excluded.payload,
                    checkpoint=excluded.checkpoint,
                    attempts=excluded.attempts,
                    last_error=excluded.last_error,
                    updated_at=excluded.updated_at
            ''', (
                task_id, task_type, status,
                json.dumps(payload),
                json.dumps(checkpoint or {}),
                attempts, last_error, now
            ))
            conn.commit()

    def get_task(self, task_id: str) -> dict:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if not row:
                return None
            return {
                "task_id": row[0],
                "type": row[1],
                "status": row[2],
                "payload": json.loads(row[3]),
                "checkpoint": json.loads(row[4]),
                "attempts": row[5],
                "last_error": row[6],
                "updated_at": row[7]
            }

    def record_recovery(self, task_id: str, error_type: str, strategy: str, success: bool):
        now = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            conn.execute('''
                INSERT INTO recovery_history (task_id, error_type, strategy, success, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (task_id, error_type, strategy, 1 if success else 0, now))
            conn.commit()

    def record_evolution(self, module_target: str, weakness: str, upgrade: str):
        now = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            conn.execute('''
                INSERT INTO evolution_history (module_target, weakness_detected, upgrade_applied, timestamp)
                VALUES (?, ?, ?, ?)
            ''', (module_target, weakness, upgrade, now))
            conn.commit()

    def has_strategy_failed_recently(self, task_id: str, error_type: str, strategy: str) -> bool:
        with self._get_conn() as conn:
            row = conn.execute('''
                SELECT COUNT(*) FROM recovery_history
                WHERE task_id=? AND error_type=? AND strategy=? AND success=0
            ''', (task_id, error_type, strategy)).fetchone()
            return row[0] >= 2
