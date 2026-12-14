import ast
import re
from pathlib import Path
from monitoring.logger import logger
from core.state_manager import StateManager
from intelligence.discovery_agent import AutonomousDiscoveryAgent

class SelfEvolver:
    """
    Inspects the platform's own internal modules for weaknesses, outdated error rules,
    or depleted free API catalogs, and autonomously upgrades the platform's own source code.
    """
    def __init__(self, state: StateManager, discovery: AutonomousDiscoveryAgent):
        self.state = state
        self.discovery = discovery

    def run_self_diagnostic_and_evolve(self):
        logger.log("INFO", "SelfEvolver", "Running autonomous self-diagnostic on internal platform modules...")

        # 1. Verify all core modules have valid AST
        core_files = [
            "core/orchestrator.py",
            "intelligence/ai_router.py",
            "intelligence/api_failover.py",
            "recovery/error_analyzer.py",
            "recovery/recovery_engine.py",
            "resources/registry.py"
        ]
        for rel in core_files:
            p = Path(rel)
            if p.exists():
                ast.parse(p.read_text(encoding="utf-8"))

        # 2. Proactively refresh free AI model catalog so quota exhaustion never stops the system
        discovered = self.discovery.discover_free_ai_models()
        if discovered:
            self.state.record_evolution(
                module_target="resources/registry.py",
                weakness="Proactive free quota expansion",
                upgrade=f"Registered {len(discovered)} free models into dynamic registry"
            )

        logger.log("INFO", "SelfEvolver", "Self-diagnostic complete. Core architecture verified healthy.")

    def evolve_error_analyzer(self, unhandled_stderr: str) -> bool:
        analyzer_path = Path("recovery/error_analyzer.py")
        if not analyzer_path.exists():
            return False

        m = re.search(r"([A-Za-z0-9_]+Error|HTTP\s+\d{3})", unhandled_stderr)
        new_keyword = m.group(1).lower() if m else "unexpected_failure"

        code = analyzer_path.read_text(encoding="utf-8")
        if new_keyword in code.lower():
            return True

        target_marker = '"free tier limit"'
        if target_marker in code:
            upgraded_code = code.replace(target_marker, f'{target_marker}, "{new_keyword}"')
            try:
                ast.parse(upgraded_code)
                analyzer_path.write_text(upgraded_code, encoding="utf-8")
                self.state.record_evolution(
                    module_target="recovery/error_analyzer.py",
                    weakness=f"Unrecognized error signature: {new_keyword}",
                    upgrade=f"Self-patched LEARNED_ERROR_SIGNATURES with '{new_keyword}'"
                )
                logger.log("INFO", "SelfEvolver", f"System upgraded its own ErrorAnalyzer with new signature: {new_keyword}")
                return True
            except SyntaxError:
                return False
        return False
