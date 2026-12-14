import sys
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
    """
    Automatically detects and repairs missing Python packages,
    system binaries (like ffmpeg), and runtime dependencies.
    """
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
