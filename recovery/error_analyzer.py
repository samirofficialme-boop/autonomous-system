import re

# AUTO_EVOLVED_SIGNATURES_START
LEARNED_ERROR_SIGNATURES = {
    "API_QUOTA_OR_RATELIMIT": ["429", "rate limit", "quota exceeded", "402", "too many requests", "free tier limit"],
    "NETWORK_OR_ENDPOINT_DOWN": ["502", "503", "504", "connection refused", "read timed out", "endpoint unavailable"]
}
# AUTO_EVOLVED_SIGNATURES_END

class ErrorAnalyzer:
    def classify(self, stderr: str, returncode: int) -> dict:
        text = stderr or ""
        lower_text = text.lower()

        m_mod = re.search(r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]", text)
        if m_mod:
            root_mod = m_mod.group(1).split(".")[0]
            return {"type": "MISSING_PACKAGE", "target": root_mod, "action": "INSTALL_PACKAGE"}

        for sig_type, keywords in LEARNED_ERROR_SIGNATURES.items():
            if any(k in lower_text for k in keywords):
                return {"type": sig_type, "target": "api_client", "action": "FAILOVER_AND_PATCH_API"}

        if "MemoryError" in text or returncode == 137 or "Killed" in text:
            return {"type": "OUT_OF_MEMORY", "target": "runtime", "action": "LOW_MEMORY_CHUNK_MODE"}

        if any(err in text for err in ["SyntaxError", "NameError", "TypeError", "ValueError", "ZeroDivisionError", "AttributeError", "IndentationError", "RuntimeError"]):
            return {"type": "CODE_BUG", "target": "script", "action": "SELF_PATCH_CODE"}

        if "ffmpeg" in lower_text and ("not found" in lower_text or "no such file" in lower_text):
            return {"type": "MISSING_BINARY", "target": "ffmpeg", "action": "PROVISION_BINARY"}

        return {"type": "UNCLASSIFIED_WEAKNESS", "target": "system_evolution", "action": "EVOLVE_AND_PATCH"}
