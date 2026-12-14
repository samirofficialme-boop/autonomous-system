import sys
from core.orchestrator import CentralOrchestrator
from monitoring.logger import logger

def main():
    logger.log("INFO", "Main", "=== LAUNCHING SELF-EVOLVING AUTONOMOUS ENGINE v2.0 ===")
    orchestrator = CentralOrchestrator(max_attempts=4)
    success = orchestrator.run_all_drop_box_automations("automations")
    if success:
        logger.log("INFO", "Main", "=== ALL AUTOMATIONS & SELF-EVOLUTION CHECKS SUCCEEDED ===")
        return 0
    logger.log("ERROR", "Main", "=== SOME AUTOMATIONS REQUIRE FURTHER RECOVERY CYCLES ===")
    return 1

if __name__ == "__main__":
    sys.exit(main())
