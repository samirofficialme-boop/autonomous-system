import ast
import shutil
import sys
from pathlib import Path
from core.orchestrator import CentralOrchestrator
from monitoring.logger import logger

def self_upgrade_brain_for_indentation_errors():
    """
    Autonomous Self-Upgrade:
    Teaches AIRouter how to deterministically heal IndentationError and TabError
    on any line using AST line-number feedback.
    """
    router_path = Path("intelligence/ai_router.py")
    if not router_path.exists():
        return

    code = router_path.read_text(encoding="utf-8")
    if "AUTO_INDENTATION_HEALER" in code:
        return

    upgrade_snippet = '''        fixed = broken_code

        # AUTO_INDENTATION_HEALER: Repair IndentationError across any line automatically
        import ast as _ast
        for _ in range(15):
            try:
                _ast.parse(fixed)
                break
            except IndentationError as ie:
                lines = fixed.splitlines()
                if ie.lineno and 1 <= ie.lineno <= len(lines):
                    idx = ie.lineno - 1
                    if "unexpected indent" in str(ie) or "unindent does not match" in str(ie):
                        lines[idx] = lines[idx].lstrip()
                    elif "expected an indented block" in str(ie):
                        lines[idx] = "    " + lines[idx].lstrip()
                    fixed = "\\n".join(lines) + "\\n"
                else:
                    break
            except SyntaxError:
                break
'''
    if "        fixed = broken_code" in code:
        upgraded = code.replace("        fixed = broken_code", upgrade_snippet, 1)
        ast.parse(upgraded)
        router_path.write_text(upgraded, encoding="utf-8")
        logger.log("INFO", "SelfEvolver", "Brain Upgraded: AIRouter now possesses autonomous IndentationError healing capability!")

def main():
    logger.log("INFO", "Main", "=== LAUNCHING SELF-EVOLVING AUTONOMOUS ENGINE v2.1 ===")
    self_upgrade_brain_for_indentation_errors()

    orchestrator = CentralOrchestrator(max_attempts=4)
    success = orchestrator.run_all_drop_box_automations("automations")

    # Clean up temporary map frame PNGs so only the final MP4 video is saved to GitHub
    temp_dir = Path("workspace/map_render_temp")
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)

    if success:
        logger.log("INFO", "Main", "=== ALL AUTOMATIONS & VIDEO RENDERING SUCCEEDED ===")
        return 0
    logger.log("ERROR", "Main", "=== SOME AUTOMATIONS REQUIRE FURTHER RECOVERY CYCLES ===")
    return 1

if __name__ == "__main__":
    sys.exit(main())
