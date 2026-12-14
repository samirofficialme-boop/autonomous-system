import asyncio
import json
import math
import subprocess
from pathlib import Path
import requests

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon

from security.policy_engine import PolicyEngine
from environment.environment_builder import EnvironmentBuilder

STAGES = [
    {
        "year": -264,
        "area_m_km2": 0.3,
        "cam": (12.5, 41.9, 0.32),  # Tight zoom on Italy/Rome
        "target_city": ("ROME", 12.5, 41.9),
        "countries": ["Italy"],
        "subtitle": "264 BC: ROME CONQUERS ITALY"
    },
    {
        "year": -146,
        "area_m_km2": 1.3,
        "cam": (8.0, 40.0, 0.58),   # Pan to Spain & Greece
        "target_city": ("ATHENS & SPAIN", 23.7, 38.0),
        "countries": ["Italy", "Spain", "Portugal", "Greece", "Albania", "North Macedonia", "Tunisia"],
        "subtitle": "146 BC: SPAIN & GREECE FALL"
    },
    {
        "year": -50,
        "area_m_km2": 2.5,
        "cam": (6.0, 45.0, 0.65),   # Pan North-West to Caesar's Gaul (France)
        "target_city": ("GAUL (FRANCE)", 2.3, 48.8),
        "countries": ["Italy", "Spain", "Portugal", "Greece", "Albania", "North Macedonia", "Tunisia", "France", "Belgium", "Switzerland"],
        "subtitle": "50 BC: CAESAR CONQUERS GAUL"
    },
    {
        "year": 43,
        "area_m_km2": 3.9,
        "cam": (12.0, 43.0, 0.85),  # Expand to Britain & Egypt
        "target_city": ("BRITANNIA", -0.1, 51.5),
        "countries": ["Italy", "Spain", "Portugal", "Greece", "Albania", "North Macedonia", "Tunisia", "France", "Belgium", "Switzerland", "United Kingdom", "Austria", "Croatia", "Serbia", "Bulgaria", "Egypt", "Israel", "Lebanon", "Syria"],
        "subtitle": "43 AD: INVASION OF BRITAIN"
    },
    {
        "year": 117,
        "area_m_km2": 5.0,
        "cam": (15.0, 41.0, 1.0),   # Full Panoramic Roman Empire
        "target_city": ("PEAK EMPIRE", 31.2, 30.0),
        "countries": ["Italy", "Spain", "Portugal", "Greece", "Albania", "North Macedonia", "Tunisia", "France", "Belgium", "Switzerland", "United Kingdom", "Austria", "Croatia", "Serbia", "Bulgaria", "Egypt", "Israel", "Lebanon", "Syria", "Turkey", "Romania", "Hungary", "Morocco", "Algeria", "Jordan", "Iraq"],
        "subtitle": "117 AD: 5 MILLION SQ KM EMPIRE"
    }
]

CITIES = [
    ("ROME", 12.5, 41.9),
    ("CARTHAGE", 10.3, 36.8),
    ("MADRID", -3.7, 40.4),
    ("ATHENS", 23.7, 38.0),
    ("GAUL", 2.3, 48.8),
    ("LONDINIUM", -0.1, 51.5),
    ("ALEXANDRIA", 29.9, 31.2),
    ("BYZANTIUM", 28.9, 41.0)
]

NARRATION_TEXT = (
    "In 264 BC, Rome controlled only the Italian peninsula. "
    "Within a century, Roman legions crushed Carthage, Spain, and Greece. "
    "Then Julius Caesar marched north and conquered Gaul, modern-day France. "
    "By 117 AD, stretching from Britain to Egypt, the Roman Empire ruled five million square kilometers."
)

 LON_MIN, LON_MAX = -13.0, 43.0
LAT_MIN, LAT_MAX = 24.0, 58.0
MASTER_W, MASTER_H = 1600, 1600

def lonlat_to_px(lon: float, lat: float) -> tuple[int, int]:
    x = int((lon - LON_MIN) / (LON_MAX - LON_MIN) * MASTER_W)
    y = int((LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * MASTER_H)
    return x, y

def fetch_world_geojson() -> list:
    url = "https://raw.githubusercontent.com/johan/world.geo.json/master/countries.geo.json"
    r = requests.get(url, timeout=15)
    r.raise_for_status()
    return r.json().get("features", [])

def render_master_map_stage(features: list, active_countries: list, out_png: Path):
    fig, ax = plt.subplots(figsize=(16, 16), dpi=100)
    fig.patch.set_facecolor("#060B16")
    ax.set_facecolor("#060B16")

    for lon in range(-10, 45, 5):
        ax.axvline(lon, color="#0E192D", linewidth=0.9, zorder=1)
    for lat in range(25, 60, 5):
        ax.axhline(lat, color="#0E192D", linewidth=0.9, zorder=1)

    for feat in features:
        name = feat.get("properties", {}).get("name", "")
        geom = feat.get("geometry", {})
        gtype = geom.get("type", "")
        coords = geom.get("coordinates", [])

        is_conquered = name in active_countries
        fill_color = "#D90429" if is_conquered else "#162035"
        edge_color = "#FFD166" if is_conquered else "#2A3B5C"
        lw = 2.4 if is_conquered else 0.9
        z = 4 if is_conquered else 2

        polys = coords if gtype == "MultiPolygon" else [coords]
        for poly in polys:
            if not poly or len(poly[0]) < 3:
                continue
            exterior = poly[0]
            if is_conquered:
                glow = MplPolygon(
                    exterior, closed=True,
                    facecolor="#FF2A54", edgecolor="#FFD166",
                    linewidth=5.0, alpha=0.30, zorder=3
                )
                ax.add_patch(glow)
            patch = MplPolygon(
                exterior, closed=True,
                facecolor=fill_color, edgecolor=edge_color,
                linewidth=lw, alpha=0.95 if is_conquered else 0.90, zorder=z
            )
            ax.add_patch(patch)

    ax.set_xlim(LON_MIN, LON_MAX)
    ax.set_ylim(LAT_MIN, LAT_MAX)
    ax.set_aspect("auto")
    ax.axis("off")
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(out_png, dpi=100, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)

async def _save_tts(text: str, out_path: str):
    import edge_tts
    comm = edge_tts.Communicate(text, "en-US-ChristopherNeural", rate="+8%")
    await comm.save(out_path)

def generate_voiceover(audio_mp3: Path, env_builder: EnvironmentBuilder) -> Path:
    env_builder.install_python_package("edge-tts")
    asyncio.run(_save_tts(NARRATION_TEXT, str(audio_mp3)))
    return audio_mp3

def ease_in_out(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)

def format_year(y: int) -> str:
    return f"{abs(y)} BC" if y < 0 else f"{y} AD"

def build_map_history_short():
    policy = PolicyEngine()
    env_builder = EnvironmentBuilder(policy)
    env_builder.install_python_package("Pillow")
    ffmpeg_exe = env_builder.ensure_ffmpeg()

    from PIL import Image, ImageDraw, ImageFont

    font_path = str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans-Bold.ttf")
    font_title = ImageFont.truetype(font_path, 34)
    font_year = ImageFont.truetype(font_path, 66)
    font_stat = ImageFont.truetype(font_path, 30)
    font_sub = ImageFont.truetype(font_path, 40)
    font_city = ImageFont.truetype(font_path, 26)

    work_dir = Path("workspace/map_render_temp")
    work_dir.mkdir(parents=True, exist_ok=True)

    features = fetch_world_geojson()
    stage_images = []
    for idx, st in enumerate(STAGES):
        png_path = work_dir / f"master_{idx}.png"
        render_master_map_stage(features, st["countries"], png_path)
        stage_images.append(Image.open(png_path).convert("RGB"))

    audio_file = generate_voiceover(work_dir / "narration.mp3", env_builder)

    fps = 30
    duration_sec = 16
    total_frames = fps * duration_sec
    frames_per_stage = total_frames // len(STAGES)

    output_mp4 = Path("workspace/map_history_shorts.mp4")
    output_json = Path("workspace/map_history_shorts_output.json")

    ffmpeg_cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", "720x1280",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-i", str(audio_file),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "ultrafast",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "160k",
        "-shortest",
        str(output_mp4)
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    rome_px, rome_py = lonlat_to_px(12.5, 41.9)

    for frame_idx in range(total_frames):
        stage_idx = min(len(STAGES) - 1, frame_idx // frames_per_stage)
        next_idx = min(len(STAGES) - 1, stage_idx + 1)
        raw_t = (frame_idx % frames_per_stage) / float(frames_per_stage)
        smooth_t = ease_in_out(raw_t)

        # Blend map polygons smoothly
        base_img = stage_images[stage_idx]
        if next_idx != stage_idx and raw_t > 0.55:
            blend_alpha = ease_in_out((raw_t - 0.55) / 0.45)
            canvas = Image.blend(base_img, stage_images[next_idx], blend_alpha)
        else:
            canvas = base_img.copy()

        mdraw = ImageDraw.Draw(canvas)

        # Draw glowing city markers & labels on master map
        for cname, clon, clat in CITIES:
            cx, cy = lonlat_to_px(clon, clat)
            is_rome = (cname == "ROME")
            r = 12 if is_rome else 8
            mdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 209, 102) if is_rome else (255, 255, 255), outline=(0, 0, 0), width=3)
            mdraw.text((cx + 15, cy - 14), cname, font=font_city, fill=(255, 235, 150) if is_rome else (220, 235, 255), stroke_width=3, stroke_fill=(0, 0, 0))

        # Draw animated invasion line & pulse ring toward current target city
        _, tlon, tlat = STAGES[stage_idx]["target_city"]
        tx, ty = lonlat_to_px(tlon, tlat)
        if (tx, ty) != (rome_px, rome_py):
            arrow_prog = min(1.0, raw_t * 1.8)
            cur_x = int(rome_px + (tx - rome_px) * arrow_prog)
            cur_y = int(rome_py + (ty - rome_py) * arrow_prog)
            mdraw.line([(rome_px, rome_py), (cur_x, cur_y)], fill=(255, 209, 102), width=6)
            pulse_r = int(14 + 35 * ((frame_idx % 25) / 25.0))
            mdraw.ellipse([cur_x - pulse_r, cur_y - pulse_r, cur_x + pulse_r, cur_y + pulse_r], outline=(255, 209, 102), width=4)

        # Smooth Camera Pan & Zoom Crop (9:16 aspect ratio)
        c_lon1, c_lat1, c_z1 = STAGES[stage_idx]["cam"]
        c_lon2, c_lat2, c_z2 = STAGES[next_idx]["cam"]
        cam_lon = c_lon1 + (c_lon2 - c_lon1) * smooth_t
        cam_lat = c_lat1 + (c_lat2 - c_lat1) * smooth_t
        cam_z = c_z1 + (c_z2 - c_z1) * smooth_t

        center_x, center_y = lonlat_to_px(cam_lon, cam_lat)
        crop_h = int(MASTER_H * max(0.35, min(0.95, cam_z)))
        crop_w = int(crop_h * (720.0 / 1280.0))

        x1 = max(0, min(MASTER_W - crop_w, center_x - crop_w // 2))
        y1 = max(0, min(MASTER_H - crop_h, center_y - crop_h // 2))
        frame_img = canvas.crop((x1, y1, x1 + crop_w, y1 + crop_h)).resize((720, 1280), Image.Resampling.BILINEAR)

        draw = ImageDraw.Draw(frame_img)

        # Interpolate Year and Area
        curr_year = int(STAGES[stage_idx]["year"] + (STAGES[next_idx]["year"] - STAGES[stage_idx]["year"]) * raw_t)
        curr_area = STAGES[stage_idx]["area_m_km2"] + (STAGES[next_idx]["area_m_km2"] - STAGES[stage_idx]["area_m_km2"]) * raw_t

        # Top HUD Overlay Banner
        draw.rounded_rectangle([24, 36, 696, 255], radius=18, fill=(8, 13, 26), outline=(255, 209, 102), width=4)
        draw.text((360, 62), "RISE OF THE ROMAN EMPIRE", font=font_title, fill=(255, 209, 102), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
        draw.text((360, 130), format_year(curr_year), font=font_year, fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
        draw.text((360, 192), f"AREA: {curr_area:.1f}M SQ KM", font=font_stat, fill=(255, 77, 109), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))

        # Timeline Progress Bar
        bar_w = int(612 * (frame_idx / float(total_frames - 1)))
        draw.rounded_rectangle([54, 222, 666, 238], radius=6, fill=(30, 42, 68))
        draw.rounded_rectangle([54, 222, 54 + max(12, bar_w), 238], radius=6, fill=(255, 209, 102))

        # Bottom Viral Shorts Subtitle Card
        draw.rounded_rectangle([24, 1045, 696, 1190], radius=18, fill=(10, 15, 30), outline=(217, 4, 41), width=4)
        subtitle = STAGES[stage_idx]["subtitle"]
        draw.text((360, 1117), subtitle, font=font_sub, fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))

        proc.stdin.write(frame_img.tobytes())

    proc.stdin.close()
    proc.wait(timeout=60)

    if not output_mp4.exists() or output_mp4.stat().st_size < 15000:
        raise RuntimeError("Rendered MP4 validation failed")

    output_json.write_text(json.dumps({
        "video_project": "Cinema-Grade European Map History Short v2",
        "video_file": str(output_mp4),
        "resolution": "720x1280 (30 FPS Smooth Camera Pan & Zoom)",
        "file_size_bytes": output_mp4.stat().st_size,
        "voiceover": "en-US-ChristopherNeural (Direct Python Async TTS)",
        "status": "CINEMA_SHORT_VERIFIED"
    }, indent=2), encoding="utf-8")
    print("Cinema-grade Map History Short rendered successfully!")

if __name__ == "__main__":
    build_map_history_short()
