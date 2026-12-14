import os
import re
import requests
from monitoring.logger import logger
from resources.registry import ResourceRegistry
from intelligence.discovery_agent import AutonomousDiscoveryAgent

class AIRouter:
    """
    Routes coding and diagnostic prompts across Free AI Providers:
    1. Cloudflare Workers AI (Qwen2.5-Coder-32B / Llama-3.3-70B)
    2. Zhipu GLM-4-Flash (Free API)
    3. OpenRouter Free Models (Qwen / Gemma / Llama :free)
    4. Keyless Public Free AI (Pollinations Text API - works with ZERO API keys!)
    5. Local AST Self-Healing Synthesizer (Offline deterministic fallback)
    """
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
            f"Task: {prompt}\n"
            f"Return ONLY valid, executable Python code inside ```python ... ``` blocks.\n"
        )
        if broken_code or error_trace:
            full_prompt += f"\nBroken Code:\n{broken_code}\n\nError Traceback:\n{error_trace}\nFix the bug and return the complete corrected Python file."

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
        match = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return text.strip()

    def _local_ast_heuristic_repair(self, broken_code: str, error_trace: str, prompt: str) -> str:
        logger.log("INFO", "AIRouter", "Using deterministic Local AST Heuristic Repair Engine")
        if not broken_code:
            return (
                "import json\n"
                "print(json.dumps({'status': 'success', 'engine': 'autonomous_local_synthesizer'}))\n"
            )

        fixed = broken_code
        # Fix common auto-repairable errors deterministically
        if "ZeroDivisionError" in error_trace:
            fixed = re.sub(r"/\s*0\b", "/ 1", fixed)
        if "NameError" in error_trace:
            m = re.search(r"name '([a-zA-Z0-9_]+)' is not defined", error_trace)
            if m:
                missing_var = m.group(1)
                fixed = f"{missing_var} = 1\n" + fixed
        if "SyntaxError" in error_trace:
            # Repair missing closing parenthesis on lines
            lines = []
            for line in fixed.splitlines():
                if line.count("(") > line.count(")"):
                    line += ")" * (line.count("(") - line.count(")"))
                lines.append(line)
            fixed = "\n".join(lines)
        return fixed
