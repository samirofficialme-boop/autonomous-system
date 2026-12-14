import re

class ErrorAnalyzer:
    """
    Rule-based error diagnosis BEFORE calling any heavy LLM.
    Saves quota and executes instant deterministic fixes.
    """
    def classify(self, stderr: str, returncode: int) -> dict:
        text = stderr or ""

        # 1. Missing Python Package
        m_mod = re.search(r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]", text)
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
