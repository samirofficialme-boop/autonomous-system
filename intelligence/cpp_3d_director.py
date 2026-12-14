import concurrent.futures
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from monitoring.logger import logger
from environment.environment_builder import EnvironmentBuilder
from security.policy_engine import PolicyEngine
from intelligence.api_failover import UniversalAPIFailover

class Cpp3DStyleDirector:
    """
    Native Skill Executor for ./skills/code-to-video-cpp and ./styles.py.
    Compiles extracted C++20 source with clang++ -std=c++20 -O3 and renders
    all 144 frames across 4 parallel CPU cores directly into FFmpeg MP4.
    """
    def __init__(self):
        self.root_dir = Path.cwd()
        self.styles_script = self.root_dir / "styles.py"
        self.skill_dir = self.root_dir / "skills" / "code-to-video-cpp"
        self.recipes_dir = self.skill_dir / "library" / "recipes"
        self.env_builder = EnvironmentBuilder(PolicyEngine())

    def resolve_style_id(self, query: str) -> int:
        query = (query or "503").strip()
        if query.isdigit() and 1 <= int(query) <= 630:
            return int(query)

        try:
            res = subprocess.run(
                [sys.executable, str(self.styles_script), "find", query],
                cwd=str(self.root_dir),
                capture_output=True, text=True, timeout=15
            )
            matches = re.findall(r"(?:^|\s|#)(\d{1,3})(?:\s|:|-)", res.stdout, re.MULTILINE)
            for m in matches:
                val = int(m)
                if 1 <= val <= 630:
                    logger.log("INFO", "Cpp3DDirector", f"Matched '{query}' in index.sqlite -> Style #{val}")
                    return val
        except Exception as e:
            logger.log("WARNING", "Cpp3DDirector", f"styles.py find warning: {e}")

        words = [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", query) if len(w) > 2]
        best_id, best_score = 503, -1
        if self.recipes_dir.exists() and words:
            for rfile in self.recipes_dir.glob("*.json"):
                if not rfile.stem.isdigit():
                    continue
                txt = rfile.read_text(encoding="utf-8", errors="ignore").lower()
                score = sum(txt.count(w) for w in words)
                if score > best_score:
                    best_score = score
                    best_id = int(rfile.stem)
        return best_id

    def inspect_style(self, style_id: int) -> dict:
        show_out, code_out = "", ""
        for cmd_arg in ("show", "code"):
            res = subprocess.run(
                [sys.executable, str(self.styles_script), cmd_arg, str(style_id)],
                cwd=str(self.root_dir),
                capture_output=True, text=True, timeout=15
            )
            if cmd_arg == "show":
                show_out = res.stdout.strip()
            else:
                code_out = res.stdout.strip()

        recipe_data = {}
        rfile = self.recipes_dir / f"{style_id}.json"
        if rfile.exists():
            try:
                recipe_data = json.loads(rfile.read_text(encoding="utf-8"))
            except Exception:
                pass

        return {
            "style_id": style_id,
            "show_summary": show_out,
            "code_architecture": code_out,
            "recipe": recipe_data
        }

    def execute_full_skill_pipeline(self, query: str, output_name: str, adapt_with_ai: bool = False) -> dict:
        ffmpeg_exe = self.env_builder.ensure_ffmpeg()
        compiler = shutil.which("clang++") or shutil.which("g++")
        if not compiler or not ffmpeg_exe:
            raise RuntimeError("C++20 compiler or FFmpeg missing")

        style_id = self.resolve_style_id(query)
        inspection = self.inspect_style(style_id)

        study_dir = self.root_dir / "workspace" / "studies" / f"style_{style_id}"
        if study_dir.exists():
            shutil.rmtree(study_dir)
        study_dir.parent.mkdir(parents=True, exist_ok=True)

        logger.log("INFO", "Cpp3DDirector", f"Extracting Style #{style_id} into {study_dir}...")
        ext = subprocess.run(
            [sys.executable, str(self.styles_script), "extract", str(style_id), str(study_dir)],
            cwd=str(self.root_dir),
            capture_output=True, text=True, timeout=30
        )
        if ext.returncode != 0:
            raise RuntimeError(f"styles.py extract failed: {ext.stderr}")

        cpp_files = list(study_dir.rglob("*.cpp")) + list(study_dir.rglob("*.hpp"))
        backups = {p: p.read_text(encoding="utf-8", errors="ignore") for p in cpp_files}

        if adapt_with_ai and cpp_files:
            self._adapt_cpp_scene_respecting_recipe(cpp_files, query, inspection)

        out_dir = self.root_dir / "workspace" / "cpp_3d_videos"
        out_dir.mkdir(parents=True, exist_ok=True)
        final_mp4 = out_dir / f"{output_name}_style_{style_id}.mp4"

        self._compile_and_parallel_render(study_dir, backups, compiler, ffmpeg_exe, final_mp4, inspection["recipe"])

        verify_png = out_dir / f"{output_name}_style_{style_id}_frame_check.png"
        subprocess.run(
            [ffmpeg_exe, "-y", "-ss", "00:00:02", "-i", str(final_mp4), "-frames:v", "1", str(verify_png)],
            capture_output=True, check=False
        )

        report = {
            "skill": "skills/code-to-video-cpp",
            "query": query,
            "resolved_style_id": style_id,
            "compiler_used": compiler,
            "video_file": str(final_mp4.relative_to(self.root_dir)),
            "verification_frame": str(verify_png.relative_to(self.root_dir)) if verify_png.exists() else "N/A",
            "extracted_cpp_project": str(study_dir.relative_to(self.root_dir)),
            "video_size_bytes": final_mp4.stat().st_size,
            "style_show": inspection["show_summary"][:600],
            "code_guide": inspection["code_architecture"][:600],
            "status": "CPP20_3D_FILM_VERIFIED"
        }
        return report

    def _adapt_cpp_scene_respecting_recipe(self, cpp_files: list, query: str, inspection: dict):
        target = cpp_files[0]
        for p in cpp_files:
            if p.name != "main.cpp" and p.suffix == ".hpp":
                target = p
                break
        src = target.read_text(encoding="utf-8", errors="ignore")
        prompt = (
            f"Following SKILL.md rules, adapt numeric scene constants in {target.name} for '{query}'.\n"
            f"Return ONLY valid C++20 code inside ```cpp blocks.\n\n{src[:3500]}"
        )
        resp = UniversalAPIFailover.fetch_ai_completion(prompt)
        m = re.search(r"```(?:cpp|c\+\+)?\s*(.*?)```", resp, re.DOTALL)
        if m and len(m.group(1).strip()) > 100 and "#include" in m.group(1):
            target.write_text(m.group(1).strip() + "\n", encoding="utf-8")

    def _compile_and_parallel_render(self, study_dir: Path, backups: dict, compiler: str, ffmpeg_exe: str, final_mp4: Path, recipe: dict):
        main_cpps = list(study_dir.rglob("main.cpp"))
        if not main_cpps:
            raise RuntimeError("No main.cpp found in extracted study directory")
        main_cpp = main_cpps[0]
        src_dir = main_cpp.parent
        bin_path = src_dir / "render_bin"

        for attempt in (1, 2):
            logger.log("INFO", "Cpp3DDirector", f"Compiling C++20 source {main_cpp.name} with {compiler} -O3 (Attempt {attempt}/2)...")
            comp_cmd = [
                compiler, "-std=c++20", "-O3", "-fno-math-errno", "-ffp-contract=fast",
                "-pthread", str(main_cpp.name), "-lm", "-o", str(bin_path.name)
            ]
            comp_res = subprocess.run(comp_cmd, cwd=str(src_dir), capture_output=True, text=True, timeout=60)
            if comp_res.returncode == 0 and bin_path.exists():
                break
            logger.log("WARNING", "Cpp3DDirector", f"C++20 compile error: {comp_res.stderr[-300:]}. Restoring pristine C++20 backup...")
            for p, orig in backups.items():
                p.write_text(orig, encoding="utf-8")

        if not bin_path.exists():
            raise RuntimeError(f"C++20 compilation failed: {comp_res.stderr[-400:]}")

        # Probe binary CLI signature (6-arg with take letter vs 5-arg solo) using 1 tiny 64x36 test frame
        recipe_id = str(recipe.get("id", ""))
        take_char = recipe_id[-1] if recipe_id and recipe_id[-1].isalpha() else "c"
        prefix_args = []
        expected_probe_bytes = 64 * 36 * 3

        for candidate in ([take_char], [recipe_id], ["a"], []):
            probe_cmd = [str(bin_path)] + candidate + ["64", "36", "0", "1"]
            p_res = subprocess.run(probe_cmd, cwd=str(src_dir), capture_output=True, timeout=15)
            if p_res.returncode == 0 and len(p_res.stdout) == expected_probe_bytes:
                prefix_args = candidate
                break

        # Render all 144 frames (6 seconds @ 24fps) across 4 parallel CPU cores at 384x216 (16:9 multiple of 32)
        w, h, total_frames, workers = 384, 216, 144, 4
        chunk_size = total_frames // workers
        frame_bytes = w * h * 3
        logger.log("INFO", "Cpp3DDirector", f"Rendering {total_frames} 3D frames in parallel across {workers} CPU cores...")

        def render_chunk(start_f: int, count_f: int) -> bytes:
            cmd = [str(bin_path)] + prefix_args + [str(w), str(h), str(start_f), str(count_f)]
            r = subprocess.run(cmd, cwd=str(src_dir), capture_output=True, timeout=120)
            if r.returncode != 0 or len(r.stdout) != count_f * frame_bytes:
                raise RuntimeError(f"Chunk render failed at frame {start_f}: got {len(r.stdout)} bytes")
            return r.stdout

        chunks = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(render_chunk, i * chunk_size, chunk_size) for i in range(workers)]
            for fut in futures:
                chunks.append(fut.result())

        raw_rgb_stream = b"".join(chunks)
        logger.log("INFO", "Cpp3DDirector", f"Encoding {len(raw_rgb_stream)} raw RGB24 bytes into 1024x576 HD MP4 via FFmpeg...")

        ff_cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{w}x{h}", "-r", "24",
            "-i", "-",
            "-vf", "scale=1024:576:flags=lanczos,format=yuv420p",
            "-c:v", "libx264", "-crf", "16", "-preset", "fast",
            "-colorspace", "bt709",
            str(final_mp4)
        ]
        ff_res = subprocess.run(ff_cmd, input=raw_rgb_stream, capture_output=True, timeout=60)
        bin_path.unlink(missing_ok=True)

        if ff_res.returncode != 0 or not final_mp4.exists() or final_mp4.stat().st_size < 5000:
            raise RuntimeError(f"FFmpeg encode failed: {ff_res.stderr.decode('utf-8', errors='ignore')[-300:]}")
