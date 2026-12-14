#!/usr/bin/env python3
"""Run the bundled skill from the repository root."""

from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(
        str(Path(__file__).resolve().parent / "skills/code-to-video-cpp/scripts/styles.py"),
        run_name="__main__",
    )
