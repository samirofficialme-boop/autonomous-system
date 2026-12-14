import json
from datetime import datetime, timezone
from core.state_manager import StateManager
from security.policy_engine import PolicyEngine
from monitoring.logger import logger

class ResourceRegistry:
    """
    Implements the Dynamic Scoring System:
    Score = w1*C + w2*R + w3*Q + w4*K - w5*T
    Strictly filters out any paid resources.
    """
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
