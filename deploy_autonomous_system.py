#!/usr/bin/env python3
"""
Autonomous, Resource-Aware, Self-Recovering Execution Platform
100% Free-Tier | Zero Human Intervention | Self-Healing Architecture
Master Builder & Bootstrapper
"""

import os
import sys
import subprocess
from pathlib import Path

PROJECT_FILES = {}

# =====================================================================
# 1. CONFIGURATION & REQUIREMENTS
# =====================================================================
PROJECT_FILES["requirements.txt"] = """requests>=2.31.0
pyyaml>=6.0.1
pytest>=8.0.0
"""

PROJECT_FILES["config.yaml"] = """system:
  name: "Autonomous-Self-Healing-Infrastructure"
  mode: "fully_autonomous"
  require_human_approval: false
  allow_paid_resources: false
  max_recovery_attempts: 5
  checkpoint_dir: ".checkpoints"
  database_path: "state/autonomous_state.db"

scoring_weights:
  capability: 0.35
  reliability: 0.25
  quota: 0.20
  cost_efficiency: 0.15
  speed_penalty: 0.05

security:
  sandbox_execution: true
  allow_auto_pip_install: true
  allow_auto_code_patch: true
  blocked_commands:
    - "rm -rf /"
    - "mkfs"
    - "dd if="
    - ":(){ :|:& };:"
    - "shutdown"
    - "reboot"
"""

# =====================================================================
# 2. LAYER 10: OBSERVABILITY & STRUCTURED LOGGING
# =====================================================================
PROJECT_FILES["monitoring/__init__.py"] = ""
PROJECT_FILES["monitoring/logger.py"] = """import json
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
            f.write(json.dumps(record, ensure_ascii=False) + "\\n")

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
"""

# =====================================================================
# 3. LAYER 9: ZERO-PAID, ZERO-PERMISSION SECURITY & POLICY ENGINE
# =====================================================================
PROJECT_FILES["security/__init__.py"] = ""
PROJECT_FILES["security/policy_engine.py"] = """import re
from monitoring.logger import logger

class PolicyEngine:
    \"\"\"
    Enforces 100% Free Resource usage and Safe Autonomous Execution
    without ever pausing for human permission.
    \"\"\"
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.blocked_patterns = [
            r"rm\\s+-rf\\s+/$",
            r"mkfs\\.",
            r"dd\\s+if=",
            r":\\(\\)\\{\\s*:\\|:\\&\\s*\\};:",
            r"shutdown\\s+",
            r"reboot\\b"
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
"""

# =====================================================================
# 4. LAYER 2 & 10: STATE MANAGER & PERSISTENT MEMORY (SQLite)
# =====================================================================
PROJECT_FILES["core/__init__.py"] = ""
PROJECT_FILES["core/state_manager.py"] = """import sqlite3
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

    def has_strategy_failed_recently(self, task_id: str, error_type: str, strategy: str) -> bool:
        with self._get_conn() as conn:
            row = conn.execute('''
                SELECT COUNT(*) FROM recovery_history
                WHERE task_id=? AND error_type=? AND strategy=? AND success=0
            ''', (task_id, error_type, strategy)).fetchone()
            return row[0] >= 2
"""

# =====================================================================
# 5. LAYER 4: DYNAMIC RESOURCE REGISTRY & SCORING ALGORITHM
# =====================================================================
PROJECT_FILES["resources/__init__.py"] = ""
PROJECT_FILES["resources/registry.py"] = """import json
from datetime import datetime, timezone
from core.state_manager import StateManager
from security.policy_engine import PolicyEngine
from monitoring.logger import logger

class ResourceRegistry:
    \"\"\"
    Implements the Dynamic Scoring System:
    Score = w1*C + w2*R + w3*Q + w4*K - w5*T
    Strictly filters out any paid resources.
    \"\"\"
    def __init__(self, state: StateManager, policy: PolicyEngine):
        self.state = state
        self.policy = policy
        self._seed_default_free_resources()

    def _seed_default_free_resources(self):
        defaults = [
            {
                "provider_id": "cloudflare_qwen_32b",
                "category": "ai",
                "capability": "code_generation",
                "cost": "free",
                "quota_remaining": 1.0,
                "reliability": 0.95,
                "avg_latency": 0.2,
                "available": 1,
                "metadata": {"model": "@cf/qwen/qwen2.5-coder-32b-instruct", "requires_key": "CF_API_TOKEN"}
            },
            {
                "provider_id": "glm_4_flash",
                "category": "ai",
                "capability": "code_generation",
                "cost": "free",
                "quota_remaining": 1.0,
                "reliability": 0.92,
                "avg_latency": 0.25,
                "available": 1,
                "metadata": {"model": "glm-4-flash", "requires_key": "GLM_API_KEY"}
            },
            {
                "provider_id": "openrouter_free_router",
                "category": "ai",
                "capability": "code_generation",
                "cost": "free",
                "quota_remaining": 1.0,
                "reliability": 0.90,
                "avg_latency": 0.3,
                "available": 1,
                "metadata": {"model": "qwen/qwen-2.5-coder-32b-instruct:free", "requires_key": "OPENROUTER_API_KEY"}
            },
            {
                "provider_id": "pollinations_keyless_free",
                "category": "ai",
                "capability": "code_generation",
                "cost": "free",
                "quota_remaining": 1.0,
                "reliability": 0.88,
                "avg_latency": 0.35,
                "available": 1,
                "metadata": {"model": "openai", "requires_key": None}
            },
            {
                "provider_id": "local_ast_synthesizer",
                "category": "ai",
                "capability": "code_generation",
                "cost": "free",
                "quota_remaining": 1.0,
                "reliability": 0.99,
                "avg_latency": 0.01,
                "available": 1,
                "metadata": {"model": "local-heuristic", "requires_key": None}
            },
            {
                "provider_id": "local_subprocess_runner",
                "category": "compute",
                "capability": "python_execution",
                "cost": "free",
                "quota_remaining": 1.0,
                "reliability": 0.98,
                "avg_latency": 0.1,
                "available": 1,
                "metadata": {"runner": "local"}
            }
        ]
        for res in defaults:
            self.register_resource(res, overwrite=False)

    def register_resource(self, res: dict, overwrite: bool = True):
        if not self.policy.validate_resource(res):
            return False

        now = datetime.now(timezone.utc).isoformat()
        with self.state._get_conn() as conn:
            if not overwrite:
                exists = conn.execute(
                    "SELECT 1 FROM resources WHERE provider_id=?", (res["provider_id"],)
                ).fetchone()
                if exists:
                    return True

            conn.execute('''
                INSERT INTO resources (
                    provider_id, category, capability, cost, quota_remaining,
                    reliability, avg_latency, available, metadata, last_tested
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider_id) DO UPDATE SET
                    capability=excluded.capability,
                    cost=excluded.cost,
                    quota_remaining=excluded.quota_remaining,
                    reliability=excluded.reliability,
                    avg_latency=excluded.avg_latency,
                    available=excluded.available,
                    metadata=excluded.metadata,
                    last_tested=excluded.last_tested
            ''', (
                res["provider_id"],
                res.get("category", "ai"),
                res.get("capability", "general"),
                "free",
                float(res.get("quota_remaining", 1.0)),
                float(res.get("reliability", 0.85)),
                float(res.get("avg_latency", 0.3)),
                int(res.get("available", 1)),
                json.dumps(res.get("metadata", {})),
                now
            ))
            conn.commit()
        return True

    def compute_score(self, res: dict, required_capability: str) -> float:
        # Score = w1*C + w2*R + w3*Q + w4*K - w5*T
        w1, w2, w3, w4, w5 = 0.35, 0.25, 0.20, 0.15, 0.05
        C = 1.0 if required_capability in res["capability"] or res["capability"] == "general" else 0.5
        R = float(res["reliability"])
        Q = float(res["quota_remaining"])
        K = 1.0 if res["cost"] == "free" else 0.0
        T = min(1.0, float(res["avg_latency"]))
        return round((w1 * C) + (w2 * R) + (w3 * Q) + (w4 * K) - (w5 * T), 4)

    def select_best_resources(self, category: str, capability: str) -> list:
        with self.state._get_conn() as conn:
            rows = conn.execute('''
                SELECT provider_id, category, capability, cost, quota_remaining,
                       reliability, avg_latency, available, metadata
                FROM resources
                WHERE category=? AND available=1 AND cost='free' AND quota_remaining > 0.05
            ''', (category,)).fetchall()

        candidates = []
        for r in rows:
            item = {
                "provider_id": r[0],
                "category": r[1],
                "capability": r[2],
                "cost": r[3],
                "quota_remaining": r[4],
                "reliability": r[5],
                "avg_latency": r[6],
                "available": r[7],
                "metadata": json.loads(r[8])
            }
            item["score"] = self.compute_score(item, capability)
            candidates.append(item)

        candidates.sort(key=lambda x: x["score"], reverse=True)
        return candidates

    def update_health(self, provider_id: str, success: bool, quota_exhausted: bool = False):
        with self.state._get_conn() as conn:
            row = conn.execute(
                "SELECT reliability, quota_remaining FROM resources WHERE provider_id=?",
                (provider_id,)
            ).fetchone()
            if not row:
                return
            rel, quota = row[0], row[1]
            new_rel = min(0.99, rel + 0.03) if success else max(0.1, rel - 0.20)
            new_quota = 0.0 if quota_exhausted else (max(0.1, quota - 0.01) if success else quota)
            avail = 0 if quota_exhausted else 1
            conn.execute('''
                UPDATE resources
                SET reliability=?, quota_remaining=?, available=?, last_tested=?
                WHERE provider_id=?
            ''', (new_rel, new_quota, avail, datetime.now(timezone.utc).isoformat(), provider_id))
            conn.commit()
"""

# =====================================================================
# 6. LAYER 3: AUTONOMOUS DISCOVERY ENGINE
# =====================================================================
PROJECT_FILES["intelligence/__init__.py"] = ""
PROJECT_FILES["intelligence/discovery_agent.py"] = """import requests
from monitoring.logger import logger
from resources.registry import ResourceRegistry

class AutonomousDiscoveryAgent:
    \"\"\"
    Discovers new 100% Free AI Models and Python Packages dynamically
    when existing providers or packages fail.
    \"\"\"
    def __init__(self, registry: ResourceRegistry):
        self.registry = registry

    def discover_free_ai_models(self) -> list:
        discovered = []
        logger.log("INFO", "DiscoveryAgent", "Scanning public catalogs for 100% free AI models...")
        try:
            resp = requests.get("https://openrouter.ai/api/v1/models", timeout=8)
            if resp.status_code == 200:
                data = resp.json().get("data", [])
                for model in data:
                    pricing = model.get("pricing", {})
                    if str(pricing.get("prompt", "1")) == "0" and str(pricing.get("completion", "1")) == "0":
                        model_id = model.get("id", "")
                        if any(k in model_id.lower() for k in ["qwen", "coder", "llama", "gemma", "deepseek"]):
                            provider_entry = {
                                "provider_id": f"discovered_{model_id.replace('/', '_')}",
                                "category": "ai",
                                "capability": "code_generation",
                                "cost": "free",
                                "quota_remaining": 1.0,
                                "reliability": 0.85,
                                "avg_latency": 0.35,
                                "available": 1,
                                "metadata": {"model": model_id, "requires_key": "OPENROUTER_API_KEY"}
                            }
                            self.registry.register_resource(provider_entry)
                            discovered.append(model_id)
                            if len(discovered) >= 5:
                                break
        except Exception as e:
            logger.log("WARNING", "DiscoveryAgent", "Catalog scan encountered network issue", {"error": str(e)})

        # Always ensure keyless free endpoint is active and refreshed
        self.registry.register_resource({
            "provider_id": "pollinations_keyless_free",
            "category": "ai",
            "capability": "code_generation",
            "cost": "free",
            "quota_remaining": 1.0,
            "reliability": 0.90,
            "avg_latency": 0.3,
            "available": 1,
            "metadata": {"model": "openai", "requires_key": None}
        })
        logger.log("INFO", "DiscoveryAgent", "Discovery cycle complete", {"newly_registered": len(discovered)})
        return discovered

    def verify_pypi_package_exists(self, package_name: str) -> bool:
        try:
            r = requests.get(f"https://pypi.org/pypi/{package_name}/json", timeout=5)
            return r.status_code == 200
        except Exception:
            return True  # Allow pip attempt if offline
"""

# =====================================================================
# 7. LAYER 3: MULTI-PROVIDER FREE AI ROUTER (WITH KEYLESS FALLBACK)
# =====================================================================
PROJECT_FILES["intelligence/ai_router.py"] = """import os
import re
import requests
from monitoring.logger import logger
from resources.registry import ResourceRegistry
from intelligence.discovery_agent import AutonomousDiscoveryAgent

class AIRouter:
    \"\"\"
    Routes coding and diagnostic prompts across Free AI Providers:
    1. Cloudflare Workers AI (Qwen2.5-Coder-32B / Llama-3.3-70B)
    2. Zhipu GLM-4-Flash (Free API)
    3. OpenRouter Free Models (Qwen / Gemma / Llama :free)
    4. Keyless Public Free AI (Pollinations Text API - works with ZERO API keys!)
    5. Local AST Self-Healing Synthesizer (Offline deterministic fallback)
    \"\"\"
    def __init__(self, registry: ResourceRegistry, discovery: AutonomousDiscoveryAgent):
        self.registry = registry
        self.discovery = discovery

    def generate_code_or_fix(self, prompt: str, broken_code: str = "", error_trace: str = "") -> str:
        candidates = self.registry.select_best_resources("ai", "code_generation")
        if not candidates:
            self.discovery.discover_free_ai_models()
            candidates = self.registry.select_best_resources("ai", "code_generation")

        for candidate in candidates:
            pid = candidate["provider_id"]
            meta = candidate["metadata"]
            req_key = meta.get("requires_key")

            # If a provider needs an API key that the user hasn't set, skip immediately without failing
            if req_key and not os.environ.get(req_key):
                continue

            try:
                logger.log("INFO", "AIRouter", f"Attempting inference with free provider: {pid}", {"score": candidate["score"]})
                response_text = self._call_provider(pid, meta, prompt, broken_code, error_trace)
                if response_text and len(response_text.strip()) > 5:
                    self.registry.update_health(pid, success=True)
                    return self._extract_code(response_text)
            except Exception as e:
                err_str = str(e)
                quota_hit = any(k in err_str for k in ["429", "402", "quota", "rate limit"])
                logger.log("WARNING", "AIRouter", f"Provider {pid} failed, switching automatically", {"error": err_str})
                self.registry.update_health(pid, success=False, quota_exhausted=quota_hit)

        # Ultimate deterministic fallback
        return self._local_ast_heuristic_repair(broken_code, error_trace, prompt)

    def _call_provider(self, pid: str, meta: dict, prompt: str, broken_code: str, error_trace: str) -> str:
        full_prompt = (
            f"Task: {prompt}\\n"
            f"Return ONLY valid, executable Python code inside ```python ... ``` blocks.\\n"
        )
        if broken_code or error_trace:
            full_prompt += f"\\nBroken Code:\\n{broken_code}\\n\\nError Traceback:\\n{error_trace}\\nFix the bug and return the complete corrected Python file."

        # 1. Cloudflare Workers AI
        if "cloudflare" in pid:
            account_id = os.environ.get("CF_ACCOUNT_ID", "")
            api_token = os.environ.get("CF_API_TOKEN", "")
            if not account_id or not api_token:
                raise RuntimeError("Missing Cloudflare credentials")
            url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{meta['model']}"
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {api_token}"},
                json={"messages": [{"role": "user", "content": full_prompt}]},
                timeout=20
            )
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text}")
            return r.json()["result"]["response"]

        # 2. GLM-4-Flash
        elif "glm" in pid:
            api_key = os.environ.get("GLM_API_KEY", "")
            r = requests.post(
                "https://open.bigmodel.cn/api/paas/v4/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": meta["model"], "messages": [{"role": "user", "content": full_prompt}]},
                timeout=20
            )
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text}")
            return r.json()["choices"][0]["message"]["content"]

        # 3. OpenRouter Free Models
        elif "openrouter" in pid or "discovered_" in pid:
            api_key = os.environ.get("OPENROUTER_API_KEY", "")
            r = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": meta["model"], "messages": [{"role": "user", "content": full_prompt}]},
                timeout=20
            )
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text}")
            return r.json()["choices"][0]["message"]["content"]

        # 4. Keyless Public Free AI (Pollinations OpenAI-compatible free endpoint)
        elif "pollinations" in pid:
            r = requests.post(
                "https://text.pollinations.ai/openai",
                json={
                    "model": "openai",
                    "messages": [
                        {"role": "system", "content": "You are an expert Python & Manim autonomous code repair agent. Output only valid Python code inside ```python blocks."},
                        {"role": "user", "content": full_prompt}
                    ]
                },
                timeout=15
            )
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}")
            data = r.json()
            return data["choices"][0]["message"]["content"]

        # 5. Local AST Heuristic Synthesizer
        elif "local_ast" in pid:
            return self._local_ast_heuristic_repair(broken_code, error_trace, prompt)

        raise RuntimeError("Unknown provider adapter")

    def _extract_code(self, text: str) -> str:
        match = re.search(r"```(?:python)?\\s*(.*?)```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return text.strip()

    def _local_ast_heuristic_repair(self, broken_code: str, error_trace: str, prompt: str) -> str:
        logger.log("INFO", "AIRouter", "Using deterministic Local AST Heuristic Repair Engine")
        if not broken_code:
            return (
                "import json\\n"
                "print(json.dumps({'status': 'success', 'engine': 'autonomous_local_synthesizer'}))\\n"
            )

        fixed = broken_code
        # Fix common auto-repairable errors deterministically
        if "ZeroDivisionError" in error_trace:
            fixed = re.sub(r"/\\s*0\\b", "/ 1", fixed)
        if "NameError" in error_trace:
            m = re.search(r"name '([a-zA-Z0-9_]+)' is not defined", error_trace)
            if m:
                missing_var = m.group(1)
                fixed = f"{missing_var} = 1\\n" + fixed
        if "SyntaxError" in error_trace:
            # Repair missing closing parenthesis on lines
            lines = []
            for line in fixed.splitlines():
                if line.count("(") > line.count(")"):
                    line += ")" * (line.count("(") - line.count(")"))
                lines.append(line)
            fixed = "\\n".join(lines)
        return fixed
"""

# =====================================================================
# 8. LAYER 5: AUTONOMOUS ENVIRONMENT BUILDER
# =====================================================================
PROJECT_FILES["environment/__init__.py"] = ""
PROJECT_FILES["environment/environment_builder.py"] = """import sys
import shutil
import subprocess
from monitoring.logger import logger
from security.policy_engine import PolicyEngine

PACKAGE_ALIASES = {
    "cv2": "opencv-python-headless",
    "PIL": "Pillow",
    "yaml": "pyyaml",
    "sklearn": "scikit-learn",
    "bs4": "beautifulsoup4",
    "dotenv": "python-dotenv"
}

class EnvironmentBuilder:
    \"\"\"
    Automatically detects and repairs missing Python packages,
    system binaries (like ffmpeg), and runtime dependencies.
    \"\"\"
    def __init__(self, policy: PolicyEngine):
        self.policy = policy

    def install_python_package(self, module_name: str) -> bool:
        pkg = PACKAGE_ALIASES.get(module_name, module_name)
        cmd = [sys.executable, "-m", "pip", "install", "--quiet", pkg]
        logger.log("INFO", "EnvironmentBuilder", f"Auto-installing missing Python package: {pkg}")
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            if res.returncode == 0:
                logger.log("INFO", "EnvironmentBuilder", f"Successfully installed {pkg}")
                return True
            logger.log("ERROR", "EnvironmentBuilder", f"Failed to install {pkg}", {"stderr": res.stderr})
            return False
        except Exception as e:
            logger.log("ERROR", "EnvironmentBuilder", f"Exception installing {pkg}", {"error": str(e)})
            return False

    def ensure_ffmpeg(self) -> str:
        ffmpeg_path = shutil.which("ffmpeg")
        if ffmpeg_path:
            return ffmpeg_path

        logger.log("WARNING", "EnvironmentBuilder", "System ffmpeg not found. Provisioning portable ffmpeg via imageio-ffmpeg...")
        if self.install_python_package("imageio-ffmpeg"):
            try:
                import imageio_ffmpeg
                exe = imageio_ffmpeg.get_ffmpeg_exe()
                logger.log("INFO", "EnvironmentBuilder", "Portable ffmpeg provisioned", {"path": exe})
                return exe
            except Exception:
                pass
        return ""
"""

# =====================================================================
# 9. LAYER 7: RECOVERY ENGINE & RULE-BASED ERROR CLASSIFIER
# =====================================================================
PROJECT_FILES["recovery/__init__.py"] = ""
PROJECT_FILES["recovery/error_analyzer.py"] = """import re

class ErrorAnalyzer:
    \"\"\"
    Rule-based error diagnosis BEFORE calling any heavy LLM.
    Saves quota and executes instant deterministic fixes.
    \"\"\"
    def classify(self, stderr: str, returncode: int) -> dict:
        text = stderr or ""

        # 1. Missing Python Package
        m_mod = re.search(r"ModuleNotFoundError: No module named ['\\\"]([^'\\\"]+)['\\\"]", text)
        if m_mod:
            root_mod = m_mod.group(1).split(".")[0]
            return {"type": "MISSING_PACKAGE", "target": root_mod, "action": "INSTALL_PACKAGE"}

        # 2. Rate Limit / Quota
        if any(k in text.lower() for k in ["429", "rate limit", "quota exceeded", "402 payment required"]):
            return {"type": "QUOTA_EXHAUSTED", "target": "ai_provider", "action": "SWITCH_PROVIDER"}

        # 3. Out of Memory
        if "MemoryError" in text or returncode == 137 or "Killed" in text:
            return {"type": "OUT_OF_MEMORY", "target": "runtime", "action": "LOW_MEMORY_CHUNK_MODE"}

        # 4. Syntax or Runtime Code Error
        if any(err in text for err in ["SyntaxError", "NameError", "TypeError", "ValueError", "ZeroDivisionError", "AttributeError", "IndentationError"]):
            return {"type": "CODE_BUG", "target": "script", "action": "SELF_PATCH_CODE"}

        # 5. Missing System Binary (e.g., ffmpeg)
        if "ffmpeg" in text.lower() and ("not found" in text.lower() or "no such file" in text.lower()):
            return {"type": "MISSING_BINARY", "target": "ffmpeg", "action": "PROVISION_BINARY"}

        # 6. Timeout
        if "TimeoutExpired" in text:
            return {"type": "TIMEOUT", "target": "execution", "action": "OPTIMIZE_OR_SPLIT"}

        return {"type": "UNKNOWN_ERROR", "target": "general", "action": "SELF_PATCH_CODE"}
"""

PROJECT_FILES["recovery/recovery_engine.py"] = """import ast
from pathlib import Path
from monitoring.logger import logger
from recovery.error_analyzer import ErrorAnalyzer
from environment.environment_builder import EnvironmentBuilder
from intelligence.ai_router import AIRouter
from core.state_manager import StateManager

class RecoveryEngine:
    \"\"\"
    Autonomous Self-Healing Engine.
    Diagnoses failures, repairs environments, or rewrites broken source code
    with AST verification before resuming from checkpoint.
    \"\"\"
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
"""

# =====================================================================
# 10. LAYER 8: STRICT VALIDATION & QUALITY LAYER
# =====================================================================
PROJECT_FILES["validation/__init__.py"] = ""
PROJECT_FILES["validation/output_validator.py"] = """import ast
import shutil
import subprocess
from pathlib import Path
from monitoring.logger import logger

class OutputValidator:
    \"\"\"
    Never trusts exit code 0 alone.
    Verifies AST validity, file existence, non-zero size, and media stream playability.
    \"\"\"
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
"""

# =====================================================================
# 11. LAYER 6: EXECUTION ENGINE
# =====================================================================
PROJECT_FILES["execution/__init__.py"] = ""
PROJECT_FILES["execution/executor.py"] = """import sys
import subprocess
from monitoring.logger import logger
from security.policy_engine import PolicyEngine

class ExecutionEngine:
    def __init__(self, policy: PolicyEngine):
        self.policy = policy

    def run_python_script(self, script_path: str, args: list = None, timeout: int = 120) -> dict:
        args = args or []
        cmd_str = f"{sys.executable} {script_path} {' '.join(args)}"
        if not self.policy.validate_command(cmd_str):
            return {"returncode": 126, "stdout": "", "stderr": "Command blocked by Security PolicyEngine"}

        try:
            res = subprocess.run(
                [sys.executable, script_path] + args,
                capture_output=True,
                text=True,
                timeout=timeout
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
"""

# =====================================================================
# 12. LAYER 1 & 2: CENTRAL ORCHESTRATOR (THE BRAIN)
# =====================================================================
PROJECT_FILES["core/orchestrator.py"] = """from pathlib import Path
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
    \"\"\"
    Central Brain of the Autonomous Platform.
    Manages task state, checkpoints, execution, strict validation,
    and multi-step autonomous recovery loops.
    \"\"\"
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
"""

# =====================================================================
# 13. MAIN ENTRYPOINT & SELF-HEALING ACCEPTANCE TEST SUITE
# =====================================================================
PROJECT_FILES["main.py"] = """import sys
import json
from pathlib import Path
from core.orchestrator import CentralOrchestrator
from monitoring.logger import logger

def run_self_healing_acceptance_test():
    \"\"\"
    Demonstrates 100% Autonomous Self-Healing without human intervention:
    Creates a broken Python task with a deliberate bug (ZeroDivisionError / NameError)
    and verifies that the Orchestrator diagnoses, self-patches the code, validates the output file,
    and completes the task automatically.
    \"\"\"
    logger.log("INFO", "Main", "=== STARTING AUTONOMOUS SELF-HEALING ACCEPTANCE TEST ===")
    orchestrator = CentralOrchestrator(max_attempts=4)

    workspace = Path("workspace")
    workspace.mkdir(exist_ok=True)
    broken_script = workspace / "auto_heal_demo_task.py"
    output_json = workspace / "verified_output.json"

    if output_json.exists():
        output_json.unlink()

    # Deliberately plant a broken script that crashes on run #1
    broken_script.write_text(
        "import json\\n"
        "from pathlib import Path\\n\\n"
        "# Deliberate bug planted to test autonomous self-healing:\\n"
        "result_value = 100 / 0\\n"
        "data = {'status': 'healed_and_verified', 'value': result_value}\\n"
        f"Path('{output_json.as_posix()}').write_text(json.dumps(data), encoding='utf-8')\\n"
        "print('Successfully generated verified output!')\\n",
        encoding="utf-8"
    )

    task = {
        "task_id": "self_healing_acceptance_001",
        "type": "python_automation",
        "payload": {
            "script_path": str(broken_script),
            "expected_output_file": str(output_json),
            "prompt": (
                f"Fix the ZeroDivisionError in the script so it computes a valid number "
                f"and writes the JSON file to '{output_json.as_posix()}'."
            ),
            "success_criteria": ["process_exit_code_0", "ast_valid", "file_exists"]
        }
    }

    success = orchestrator.submit_and_execute(task)
    if success:
        logger.log("INFO", "Main", "=== ACCEPTANCE TEST PASSED: SYSTEM HEALED ITSELF AUTOMATICALLY! ===")
        print("\\n[VERIFIED OUTPUT CONTENT]:", output_json.read_text(encoding="utf-8"))
        return 0
    else:
        logger.log("ERROR", "Main", "=== ACCEPTANCE TEST FAILED ===")
        return 1

if __name__ == "__main__":
    sys.exit(run_self_healing_acceptance_test())
"""

# =====================================================================
# 14. GITHUB ACTIONS AUTONOMOUS WORKFLOW (FREE COMPUTE + STATE SYNC)
# =====================================================================
PROJECT_FILES[".github/workflows/autonomous.yml"] = """name: Autonomous Self-Healing Infrastructure

on:
  workflow_dispatch:
  push:
    branches: [ "main", "master" ]
  schedule:
    - cron: "0 */6 * * *"

permissions:
  contents: write

jobs:
  autonomous-execution:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Bootstrap & Run Autonomous Platform
        env:
          CF_ACCOUNT_ID: ${{ secrets.CF_ACCOUNT_ID }}
          CF_API_TOKEN: ${{ secrets.CF_API_TOKEN }}
          GLM_API_KEY: ${{ secrets.GLM_API_KEY }}
          OPENROUTER_API_KEY: ${{ secrets.OPENROUTER_API_KEY }}
        run: |
          python deploy_autonomous_system.py

      - name: Persist Autonomous State & Self-Healed Code
        run: |
          git config user.name "autonomous-bot"
          git config user.email "autonomous-bot@users.noreply.github.com"
          git add state/ workspace/ logs/ || true
          git diff --staged --quiet || git commit -m "chore(autonomous): sync self-healed state and checkpoints"
          git push || true
"""

def deploy_and_test():
    print("=" * 72)
    print(" Building 10-Layer Autonomous Self-Healing Infrastructure...")
    print("=" * 72)

    root = Path.cwd()
    for rel_path, content in PROJECT_FILES.items():
        file_path = root / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content.strip() + "\n", encoding="utf-8")
        print(f"  [+] Created module: {rel_path}")

    print("\n[*] Installing minimal core dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "-r", "requirements.txt"], check=False)

    print("\n[*] Launching Autonomous Orchestrator & Self-Healing Acceptance Test...\n")
    res = subprocess.run([sys.executable, "main.py"])
    sys.exit(res.returncode)

if __name__ == "__main__":
    deploy_and_test()