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
            return False
        except Exception:
            return False

    def ensure_ffmpeg(self) -> str:
        ffmpeg_path = shutil.which("ffmpeg")
        if ffmpeg_path:
            return ffmpeg_path
        if self.install_python_package("imageio-ffmpeg"):
            try:
                import imageio_ffmpeg
                return imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                pass
        return ""
