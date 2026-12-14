import requests
from monitoring.logger import logger
from resources.registry import ResourceRegistry

class AutonomousDiscoveryAgent:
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
                                "reliability": 0.88,
                                "avg_latency": 0.30,
                                "available": 1,
                                "metadata": {"model": model_id, "requires_key": "OPENROUTER_API_KEY"}
                            }
                            self.registry.register_resource(provider_entry)
                            discovered.append(model_id)
                            if len(discovered) >= 5:
                                break
        except Exception as e:
            logger.log("WARNING", "DiscoveryAgent", "Catalog scan encountered network issue", {"error": str(e)})

        self.registry.register_resource({
            "provider_id": "pollinations_keyless_free",
            "category": "ai",
            "capability": "code_generation",
            "cost": "free",
            "quota_remaining": 1.0,
            "reliability": 0.95,
            "avg_latency": 0.25,
            "available": 1,
            "metadata": {"model": "openai", "requires_key": None}
        })
        return discovered
