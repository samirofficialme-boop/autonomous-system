import asyncio
import concurrent.futures
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
import requests

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from monitoring.logger import logger
from environment.environment_builder import EnvironmentBuilder
from security.policy_engine import PolicyEngine
from intelligence.api_failover import UniversalAPIFailover

COLOR_THEMES = [
    {"name": "imperial_crimson", "primary": "#E63946", "glow": "#FF4D6D", "accent": "#FFD166", "tint": (1.18, 0.92, 0.88)},
    {"name": "golden_antiquity", "primary": "#F4A261", "glow": "#FFD166", "accent": "#E9C46A", "tint": (1.15, 1.05, 0.85)},
    {"name": "nordic_steel", "primary": "#00B4D8", "glow": "#90E0EF", "accent": "#CAF0F8", "tint": (0.85, 1.05, 1.22)},
    {"name": "emerald_dynasty", "primary": "#2A9D8F", "glow": "#52B788", "accent": "#E9C46A", "tint": (0.88, 1.15, 0.95)},
    {"name": "violet_byzantium", "primary": "#9B5DE5", "glow": "#C77DFF", "accent": "#FEE440", "tint": (1.12, 0.90, 1.20)},
    {"name": "amber_conquest", "primary": "#FB8500", "glow": "#FFB703", "accent": "#8ECAE6", "tint": (1.22, 0.98, 0.82)}
]

class HistoryDocumentaryDirector:
    def __init__(self):
        self.root_dir = Path.cwd()
        self.styles_script = self.root_dir / "styles.py"
        self.recipes_dir = self.root_dir / "skills" / "code-to-video-cpp" / "library" / "recipes"
        self.used_styles_file = self.root_dir / "state" / "used_3d_styles.json"
        self.font_path = str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf")
        self.env_builder = EnvironmentBuilder(PolicyEngine())
        self.world_features = self._load_world_geojson()

    def _load_world_geojson(self) -> list:
        try:
            url = "https://raw.githubusercontent.com/johan/world.geo.json/master/countries.geo.json"
            return requests.get(url, timeout=15).json().get("features", [])
        except Exception:
            return []

    def _get_used_styles(self) -> list:
        if self.used_styles_file.exists():
            try:
                return json.loads(self.used_styles_file.read_text(encoding="utf-8"))
            except Exception:
                return []
        return []

    def _record_used_style(self, style_id: int):
        used = self._get_used_styles()
        if style_id not in used:
            used.append(style_id)
        if len(used) > 400:
            used = used[-200:]
        self.used_styles_file.parent.mkdir(parents=True, exist_ok=True)
        self.used_styles_file.write_text(json.dumps(used), encoding="utf-8")

    def pick_unique_3d_style(self, visual_query: str, exclude_ids: set) -> int:
        used_global = set(self._get_used_styles())
        forbidden = exclude_ids | used_global

        try:
            res = subprocess.run(
                [sys.executable, str(self.styles_script), "find", str(visual_query)],
                cwd=str(self.root_dir), capture_output=True, text=True, timeout=12
            )
            matches = re.findall(r"(?:^|\s|#)(\d{1,3})(?:\s|:|-)", res.stdout, re.MULTILINE)
            for m in matches:
                val = int(m)
                if 1 <= val <= 630 and val not in forbidden:
                    self._record_used_style(val)
                    return val
        except Exception:
            pass

        words = [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", str(visual_query)) if len(w) > 2]
        best_id, best_score = None, -1
        if self.recipes_dir.exists():
            for rfile in self.recipes_dir.glob("*.json"):
                if not rfile.stem.isdigit():
                    continue
                sid = int(rfile.stem)
                if sid in forbidden:
                    continue
                txt = rfile.read_text(encoding="utf-8", errors="ignore").lower()
                score = sum(txt.count(w) for w in words) if words else 1
                if score > best_score:
                    best_score = score
                    best_id = sid

        if best_id is None:
            best_id = (len(exclude_ids) * 67 + 113) % 629 + 1
        self._record_used_style(best_id)
        return best_id

    def generate_documentary_plan(self, topic: str, num_chapters: int = 6) -> list:
        logger.log("INFO", "DocumentaryDirector", f"Generating {num_chapters}-chapter documentary script for: '{topic}'")
        prompt = (
            f"Create a detailed {num_chapters}-chapter historical documentary script about: '{topic}'.\n"
            f"Return ONLY a JSON array of {num_chapters} objects. Each object MUST have:\n"
            f"- 'chapter': chapter number (1 to {num_chapters})\n"
            f"- 'title': short dramatic title in English (max 6 words)\n"
            f"- 'year': historical year or era (e.g. '264 BC' or '1939 AD')\n"
            f"- 'visual_query': 3 keywords describing a 3D cinematic scene (e.g. 'stormy ocean waves', 'golden cathedral pillars', 'burning night city')\n"
            f"- 'countries': array of 2 to 6 modern country names involved in this chapter (e.g. ['Italy', 'Greece', 'Spain', 'France', 'Egypt'])\n"
            f"- 'narration': 45 to 60 words of engaging documentary narration in American English.\n"
        )
        raw = UniversalAPIFailover.fetch_ai_completion(prompt)
        chapters = []
        try:
            m = re.search(r"\[.*\]", raw, re.DOTALL)
            if m:
                parsed = json.loads(m.group(0))
                if isinstance(parsed, list) and len(parsed) >= 3:
                    chapters = [x for x in parsed if isinstance(x, dict)][:num_chapters]
        except Exception:
            pass

        if not chapters:
            chapters = self._build_fallback_chapters(topic, num_chapters)

        normalized = []
        for idx, ch in enumerate(chapters):
            raw_countries = ch.get("countries")
            if isinstance(raw_countries, list):
                c_list = [str(c) for c in raw_countries if c]
            else:
                c_list = ["Italy", "Greece", "France", "Spain", "Egypt"]
            narration = str(ch.get("narration") or "").strip()
            if len(narration.split()) < 25:
                narration = (
                    f"In chapter {idx + 1} of {topic}, a turning point reshaped the balance of power across the region. "
                    f"Armies marched across borders, forging new trade routes, monumental architecture, and alliances that defined an entire era of human civilization. "
                    f"The consequences of this decisive moment echoed through centuries of world history."
                )
            normalized.append({
                "chapter": idx + 1,
                "title": str(ch.get("title") or f"CHAPTER {idx + 1}: TURNING POINT")[:42].upper(),
                "year": str(ch.get("year") or f"ERA {idx + 1}").upper(),
                "visual_query": str(ch.get("visual_query") or "dramatic architectural light shadows"),
                "countries": c_list,
                "narration": narration,
                "mode": "cpp_3d" if idx % 2 == 0 else "neon_map",
                "theme": COLOR_THEMES[idx % len(COLOR_THEMES)]
            })
        return normalized

    def _build_fallback_chapters(self, topic: str, num_chapters: int) -> list:
        presets = [
            ("THE DAWN OF EMPIRE", "EARLY ERA", "ancient stone columns sunrise light", ["Italy", "Greece"]),
            ("EXPANSION ACROSS BORDERS", "RISE ERA", "ocean waves ships storm", ["Italy", "Greece", "Spain", "Tunisia"]),
            ("THE CLASH OF POWERS", "WAR ERA", "fire embers dark night fortress", ["Italy", "Spain", "France", "Greece"]),
            ("MARCH TO THE NORTH", "CONQUEST", "misty forest snow mountains", ["France", "United Kingdom", "Germany", "Belgium"]),
            ("GOLDEN AGE OF ARCHITECTURE", "PEAK ERA", "cathedral golden light beams", ["Italy", "Egypt", "Turkey", "Greece", "Spain"]),
            ("THE EASTERN FRONTIER", "IMPERIAL ZENITH", "desert dunes sunset golden", ["Egypt", "Turkey", "Syria", "Iraq", "Greece"]),
            ("SHADOWS OF DIVISION", "CRISIS ERA", "rain soaked night street reflections", ["Italy", "Turkey", "Germany", "Romania"]),
            ("LEGACY IN STONE AND TIME", "FINAL ERA", "monumental ruins twilight sky", ["Italy", "France", "Spain", "United Kingdom", "Greece"])
        ]
        out = []
        for i in range(num_chapters):
            t, y, vq, cnt = presets[i % len(presets)]
            out.append({
                "chapter": i + 1,
                "title": t,
                "year": y,
                "visual_query": vq,
                "countries": cnt,
                "narration": (
                    f"As the story of {topic} unfolded during the {y.lower()}, powerful forces collided across the continent. "
                    f"Strategic campaigns transformed {', '.join(cnt[:3])}, leaving behind monumental cities, fortified borders, "
                    f"and a dramatic historical legacy that forever changed the course of Western and global civilization."
                )
            })
        return out

    async def _generate_all_voiceovers(self, chapters: list, work_dir: Path):
        import edge_tts
        async def _one(idx: int, text: str, out_mp3: Path):
            try:
                comm = edge_tts.Communicate(str(text), "en-US-ChristopherNeural", rate="-4%")
                await comm.save(str(out_mp3))
            except Exception:
                pass
        tasks = [
            _one(i, ch["narration"], work_dir / f"voice_{i}.mp3")
            for i, ch in enumerate(chapters)
        ]
        await asyncio.gather(*tasks)

    def _ensure_valid_audio(self, audio_path: Path) -> tuple[Path, float]:
        ffprobe = shutil.which("ffprobe")
        if audio_path.exists() and audio_path.stat().st_size > 1000:
            if ffprobe:
                res = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
                    capture_output=True, text=True
                )
                try:
                    return audio_path, max(6.0, float(res.stdout.strip()))
                except Exception:
                    pass
            return audio_path, 16.0
        wav_fallback = audio_path.with_suffix(".wav")
        self._synthesize_ambient_bgm(wav_fallback, 16.0)
        return wav_fallback, 16.0

    def _render_cpp_3d_base_frames(self, style_id: int, theme: dict, work_dir: Path) -> list[Image.Image]:
        study_dir = work_dir / f"cpp_style_{style_id}"
        if study_dir.exists():
            shutil.rmtree(study_dir)
        subprocess.run(
            [sys.executable, str(self.styles_script), "extract", str(style_id), str(study_dir)],
            cwd=str(self.root_dir), capture_output=True, text=True, timeout=25, check=True
        )
        main_cpp = list(study_dir.rglob("main.cpp"))[0]
        src_dir = main_cpp.parent
        bin_path = src_dir / "render_bin"
        compiler = self.env_builder.ensure_cpp20_compiler() or "clang++"

        subprocess.run(
            [compiler, "-std=c++20", "-O2", "-fno-math-errno", "-ffp-contract=fast", "-pthread", str(main_cpp.name), "-lm", "-o", str(bin_path.name)],
            cwd=str(src_dir), capture_output=True, timeout=45, check=True
        )

        recipe_file = study_dir / "recipe.json"
        recipe_id = ""
        if recipe_file.exists():
            try:
                recipe_id = str(json.loads(recipe_file.read_text(encoding="utf-8")).get("id", ""))
            except Exception:
                pass
        take_char = recipe_id[-1] if recipe_id and recipe_id[-1].isalpha() else "c"

        prefix_args = []
        for cand in ([take_char], [recipe_id], ["a"], []):
            cand_clean = [str(x) for x in cand if x]
            p = subprocess.run([str(bin_path)] + cand_clean + ["64", "36", "0", "1"], cwd=str(src_dir), capture_output=True, timeout=10)
            if p.returncode == 0 and len(p.stdout) == 64 * 36 * 3:
                prefix_args = cand_clean
                break

        w, h, num_f, workers = 320, 180, 48, 4
        chunk = num_f // workers
        f_bytes = w * h * 3

        def _chunk_worker(st_f: int, cnt_f: int) -> bytes:
            r = subprocess.run(
                [str(bin_path)] + prefix_args + [str(w), str(h), str(st_f), str(cnt_f)],
                cwd=str(src_dir), capture_output=True, timeout=60
            )
            if r.returncode == 0 and len(r.stdout) == cnt_f * f_bytes:
                return r.stdout
            return b"\x12\x18\x28" * (w * h * cnt_f)

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            raw_chunks = list(pool.map(lambda i: _chunk_worker(i * chunk, chunk), range(workers)))

        raw_all = b"".join(raw_chunks)
        r_mult, g_mult, b_mult = theme["tint"]
        frames = []
        for i in range(num_f):
            buf = raw_all[i * f_bytes:(i + 1) * f_bytes]
            img = Image.frombytes("RGB", (w, h), buf).resize((1024, 576), Image.Resampling.BICUBIC)
            r_ch, g_ch, b_ch = img.split()
            r_ch = r_ch.point(lambda p: min(255, int(p * r_mult)))
            g_ch = g_ch.point(lambda p: min(255, int(p * g_mult)))
            b_ch = b_ch.point(lambda p: min(255, int(p * b_mult)))
            graded = Image.merge("RGB", (r_ch, g_ch, b_ch))
            graded = ImageEnhance.Contrast(graded).enhance(1.15)
            frames.append(graded)

        shutil.rmtree(study_dir, ignore_errors=True)
        return frames

    def _render_neon_map_master(self, active_countries: list, theme: dict, out_png: Path) -> tuple[Image.Image, tuple[float, float]]:
        fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
        fig.patch.set_facecolor("#050914")
        ax.set_facecolor("#050914")

        for lon in range(-160, 180, 15):
            ax.axvline(lon, color="#0D172A", linewidth=0.7, zorder=1)
        for lat in range(-60, 80, 10):
            ax.axhline(lat, color="#0D172A", linewidth=0.7, zorder=1)

        lons_active, lats_active = [], []
        for feat in self.world_features:
            if not isinstance(feat, dict):
                continue
            props = feat.get("properties") or {}
            name = props.get("name", "")
            geom = feat.get("geometry") or {}
            gtype = geom.get("type", "")
            coords = geom.get("coordinates") or []
            is_act = name in active_countries

            polys = coords if gtype == "MultiPolygon" else [coords]
            for poly in polys:
                if not poly or not poly[0] or len(poly[0]) < 3:
                    continue
                ext = poly[0]
                if is_act:
                    lons_active.extend([p[0] for p in ext])
                    lats_active.extend([p[1] for p in ext])
                    glow = MplPolygon(ext, closed=True, facecolor=theme["glow"], edgecolor=theme["accent"], linewidth=4.5, alpha=0.35, zorder=3)
                    ax.add_patch(glow)
                patch = MplPolygon(
                    ext, closed=True,
                    facecolor=theme["primary"] if is_act else "#141E30",
                    edgecolor=theme["accent"] if is_act else "#243452",
                    linewidth=1.8 if is_act else 0.6,
                    alpha=0.95 if is_act else 0.88,
                    zorder=4 if is_act else 2
                )
                ax.add_patch(patch)

        if lons_active and lats_active:
            c_lon = sum(lons_active) / len(lons_active)
            c_lat = sum(lats_active) / len(lats_active)
        else:
            c_lon, c_lat = 15.0, 42.0

        ax.set_xlim(c_lon - 38, c_lon + 38)
        ax.set_ylim(max(-65, c_lat - 22), min(78, c_lat + 22))
        ax.set_aspect("auto")
        ax.axis("off")
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
        fig.savefig(str(out_png), dpi=100, facecolor=fig.get_facecolor(), edgecolor="none")
        plt.close(fig)

        base = Image.open(str(out_png)).convert("RGB")
        blurred = base.filter(ImageFilter.GaussianBlur(radius=6))
        bloomed = Image.blend(base, blurred, 0.28)
        return bloomed, (c_lon, c_lat)

    def _render_chapter_mp4(self, idx: int, ch: dict, audio_mp3: Path, duration: float, work_dir: Path, ffmpeg_exe: str, used_in_video: set) -> Path:
        fps = 20
        total_frames = max(fps * 4, int(math.ceil(duration * fps)))
        theme = ch["theme"]
        font_h = ImageFont.truetype(self.font_path, 24)
        font_sub = ImageFont.truetype(self.font_path, 28)

        words = ch["narration"].split()
        chunks = [" ".join(words[i:i + 7]) for i in range(0, len(words), 7)] or [ch["title"]]

        base_frames = []
        if ch["mode"] == "cpp_3d":
            try:
                sid = self.pick_unique_3d_style(ch["visual_query"], used_in_video)
                used_in_video.add(sid)
                ch["resolved_style_id"] = sid
                logger.log("INFO", "DocumentaryDirector", f"Chapter {ch['chapter']}: Rendering unique C++20 3D Style #{sid} ({theme['name']})...")
                base_frames = self._render_cpp_3d_base_frames(sid, theme, work_dir)
            except Exception as e:
                logger.log("WARNING", "DocumentaryDirector", f"C++ 3D fallback to Neon Map for Chapter {ch['chapter']}: {e}")

        map_master = None
        if not base_frames:
            map_png = work_dir / f"map_ch_{idx}.png"
            map_master, _ = self._render_neon_map_master(ch["countries"], theme, map_png)

        ch_mp4 = work_dir / f"chapter_{idx:02d}.mp4"
        cmd = [
            str(ffmpeg_exe), "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "1024x576", "-r", str(fps),
            "-i", "-",
            "-i", str(audio_mp3),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", str(ch_mp4)
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

        n_base = len(base_frames)
        for f_idx in range(total_frames):
            prog = f_idx / float(max(1, total_frames - 1))
            if base_frames:
                cycle_pos = (f_idx % (n_base * 2 - 2)) if n_base > 2 else 0
                b_i = cycle_pos if cycle_pos < n_base else (n_base * 2 - 2 - cycle_pos)
                frame = base_frames[b_i].copy()
                z = 1.0 - 0.08 * math.sin(prog * math.pi)
                cw, ch_h = int(1024 * z), int(576 * z)
                x0, y0 = (1024 - cw) // 2, (576 - ch_h) // 2
                frame = frame.crop((x0, y0, x0 + cw, y0 + ch_h)).resize((1024, 576), Image.Resampling.BILINEAR)
            else:
                z = 0.92 - 0.22 * prog
                cw, ch_h = int(1600 * z), int(900 * z)
                pan_x = int((1600 - cw) * (0.3 + 0.4 * prog))
                pan_y = int((900 - ch_h) * (0.35 + 0.3 * prog))
                frame = map_master.crop((pan_x, pan_y, pan_x + cw, pan_y + ch_h)).resize((1024, 576), Image.Resampling.BILINEAR)

            draw = ImageDraw.Draw(frame)

            draw.rounded_rectangle([24, 20, 620, 92], radius=10, fill=(8, 12, 24), outline=theme["accent"], width=2)
            draw.text((40, 30), f"CHAPTER {ch['chapter']}  |  {ch['year']}", font=font_h, fill=theme["accent"], stroke_width=2, stroke_fill=(0, 0, 0))
            draw.text((40, 56), ch["title"], font=font_h, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))

            c_idx = min(len(chunks) - 1, int(prog * len(chunks)))
            sub_text = chunks[c_idx]
            draw.rounded_rectangle([64, 485, 960, 552], radius=12, fill=(6, 10, 20), outline=theme["primary"], width=2)
            draw.text((512, 518), sub_text, font=font_sub, fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))

            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        proc.wait(timeout=120)
        return ch_mp4

    def _synthesize_ambient_bgm(self, wav_path: Path, total_duration: float):
        sr = 22050
        n_samples = int(sr * (total_duration + 2))
        with wave.open(str(wav_path), "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            buf = bytearray()
            for i in range(n_samples):
                t = i / float(sr)
                swell = 0.55 + 0.45 * math.sin(2 * math.pi * 0.12 * t)
                drone = math.sin(2 * math.pi * 65.4 * t) + 0.5 * math.sin(2 * math.pi * 98.0 * t) + 0.25 * math.sin(2 * math.pi * 130.8 * t)
                val = int(1400 * swell * drone)
                buf.extend(struct.pack("<h", max(-32000, min(32000, val))))
            wf.writeframes(bytes(buf))

    def produce_full_documentary(self, topic: str, duration_mode: str, video_name: str) -> dict:
        ffmpeg_exe = self.env_builder.ensure_ffmpeg()
        if not ffmpeg_exe:
            raise RuntimeError("FFmpeg executable could not be provisioned")

        num_chapters = 10 if "5_min" in duration_mode else 6

        work_dir = self.root_dir / "workspace" / "doc_render_temp"
        if work_dir.exists():
            shutil.rmtree(work_dir)
        work_dir.mkdir(parents=True, exist_ok=True)

        chapters = self.generate_documentary_plan(topic, num_chapters=num_chapters)
        asyncio.run(self._generate_all_voiceovers(chapters, work_dir))

        used_in_video = set()
        chapter_files = []
        total_dur = 0.0

        for idx, ch in enumerate(chapters):
            raw_mp3 = work_dir / f"voice_{idx}.mp3"
            valid_audio, dur = self._ensure_valid_audio(raw_mp3)
            total_dur += dur
            ch_mp4 = self._render_chapter_mp4(idx, ch, valid_audio, dur, work_dir, ffmpeg_exe, used_in_video)
            chapter_files.append(ch_mp4)

        concat_list = work_dir / "concat.txt"
        concat_list.write_text("\n".join([f"file '{p.resolve().as_posix()}'" for p in chapter_files]), encoding="utf-8")

        joined_mp4 = work_dir / "joined_narrated.mp4"
        subprocess.run(
            [str(ffmpeg_exe), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(joined_mp4)],
            check=True, capture_output=True
        )

        bgm_wav = work_dir / "ambient_score.wav"
        self._synthesize_ambient_bgm(bgm_wav, total_dur)

        out_dir = self.root_dir / "workspace" / "history_documentaries"
        out_dir.mkdir(parents=True, exist_ok=True)
        final_mp4 = out_dir / f"{video_name}.mp4"

        subprocess.run([
            str(ffmpeg_exe), "-y",
            "-i", str(joined_mp4),
            "-i", str(bgm_wav),
            "-filter_complex", "[0:a]volume=1.0[v0];[1:a]volume=0.18[v1];[v0][v1]amix=inputs=2:duration=first[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            str(final_mp4)
        ], check=True, capture_output=True)

        shutil.rmtree(work_dir, ignore_errors=True)

        report = {
            "documentary_topic": topic,
            "chapters_count": len(chapters),
            "total_duration_seconds": round(total_dur, 1),
            "unique_cpp_3d_styles_used": list(used_in_video),
            "video_file": str(final_mp4.relative_to(self.root_dir)),
            "video_size_mb": round(final_mp4.stat().st_size / (1024 * 1024), 2),
            "chapters": [
                {"chapter": c["chapter"], "title": c["title"], "year": c["year"], "visual_mode": c["mode"], "style_id": c.get("resolved_style_id", "neon_map")}
                for c in chapters
            ],
            "status": "FULL_HISTORY_DOCUMENTARY_COMPLETED"
        }
        return report
