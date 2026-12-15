import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path.cwd()
SKILLS_DIR = ROOT / "skills"
STUDIO_DIR = ROOT / "remotion_studio"

def ensure_gitignore():
    gi = ROOT / ".gitignore"
    txt = gi.read_text(encoding="utf-8") if gi.exists() else ""
    rules = [
        "node_modules/",
        "remotion_studio/node_modules/",
        "remotion_studio/public/audio/",
        "__pycache__/",
        "*.pyc",
    ]
    changed = False
    for r in rules:
        if r not in txt:
            txt += f"\n{r}"
            changed = True
    if changed:
        gi.write_text(txt.strip() + "\n", encoding="utf-8")

def import_skills_from_github_repo(repo_url: str, sparse_subpath: str = None) -> list[str]:
    """
    Universal Skill Importer:
    Clones any GitHub repository and extracts all Agent Skills (SKILL.md folders)
    permanently into ./skills/.
    """
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path("/tmp/autonomous_skill_import")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(f"[SkillImporter] Importing skills from {repo_url} ...")
    if sparse_subpath:
        subprocess.run(
            ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", repo_url, str(tmp_dir)],
            check=False, capture_output=True
        )
        if tmp_dir.exists():
            subprocess.run(["git", "-C", str(tmp_dir), "sparse-checkout", "set", sparse_subpath], check=False, capture_output=True)
    else:
        subprocess.run(["git", "clone", "--depth", "1", repo_url, str(tmp_dir)], check=False, capture_output=True)

    imported = []
    if tmp_dir.exists():
        for skill_md in tmp_dir.rglob("SKILL.md"):
            skill_folder = skill_md.parent
            skill_name = skill_folder.name
            if skill_name in ("autonomous_skill_import", ".git"):
                continue
            dest = SKILLS_DIR / skill_name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(skill_folder, dest)
            imported.append(skill_name)
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print(f"[SkillImporter] Imported {len(imported)} skills: {imported}")
    return imported

def ensure_remotion_skills_installed():
    if not (SKILLS_DIR / "remotion-best-practices" / "SKILL.md").exists():
        import_skills_from_github_repo("https://github.com/remotion-dev/skills.git")
        import_skills_from_github_repo("https://github.com/remotion-dev/remotion.git", sparse_subpath=".agents/skills")

def ensure_remotion_studio_ready():
    (STUDIO_DIR / "src").mkdir(parents=True, exist_ok=True)
    (STUDIO_DIR / "public" / "audio").mkdir(parents=True, exist_ok=True)

    pkg_path = STUDIO_DIR / "package.json"
    if not pkg_path.exists():
        pkg_path.write_text(json.dumps({
            "name": "autonomous-remotion-studio",
            "version": "1.0.0",
            "private": True,
            "dependencies": {
                "@remotion/cli": "^4.0.0",
                "react": "^18.3.1",
                "react-dom": "^18.3.1",
                "remotion": "^4.0.0"
            },
            "devDependencies": {
                "@types/react": "^18.3.1",
                "typescript": "^5.6.0"
            }
        }, indent=2), encoding="utf-8")

    (STUDIO_DIR / "tsconfig.json").write_text(json.dumps({
        "compilerOptions": {
            "target": "ES2022",
            "module": "commonjs",
            "jsx": "react-jsx",
            "strict": True,
            "esModuleInterop": True,
            "skipLibCheck": True,
            "moduleResolution": "node"
        },
        "include": ["src/**/*"]
    }, indent=2), encoding="utf-8")

    (STUDIO_DIR / "src" / "index.ts").write_text(textwrap.dedent('''
    import { registerRoot } from 'remotion';
    import { RemotionRoot } from './Root';
    registerRoot(RemotionRoot);
    ''').lstrip(), encoding="utf-8")

    (STUDIO_DIR / "src" / "Root.tsx").write_text(textwrap.dedent('''
    import React from 'react';
    import { Composition, CalculateMetadataFunction } from 'remotion';
    import { AutonomousVideo, AutonomousVideoProps } from './AutonomousVideo';

    const defaultProps: AutonomousVideoProps = {
      topic: 'Autonomous Remotion Video',
      fps: 30,
      width: 1280,
      height: 720,
      scenes: []
    };

    const calculateMetadata: CalculateMetadataFunction<AutonomousVideoProps> = async ({ props }) => {
      const totalFrames = (props.scenes || []).reduce(
        (acc, scene) => acc + Math.max(45, scene.durationInFrames || 90),
        0
      );
      return {
        durationInFrames: Math.max(90, totalFrames),
        fps: props.fps || 30,
        width: props.width || 1280,
        height: props.height || 720,
      };
    };

    export const RemotionRoot: React.FC = () => (
      <Composition
        id="AutonomousVideo"
        component={AutonomousVideo}
        durationInFrames={300}
        fps={30}
        width={1280}
        height={720}
        defaultProps={defaultProps}
        calculateMetadata={calculateMetadata}
      />
    );
    ''').lstrip(), encoding="utf-8")

    (STUDIO_DIR / "src" / "AutonomousVideo.tsx").write_text(textwrap.dedent('''
    import React from 'react';
    import {
      AbsoluteFill,
      Audio,
      Sequence,
      interpolate,
      spring,
      staticFile,
      useCurrentFrame,
      useVideoConfig,
    } from 'remotion';

    export type SceneData = {
      index: number;
      era: string;
      title: string;
      narration: string;
      accentColor: string;
      secondaryColor: string;
      statLabel: string;
      statValue: string;
      durationInFrames: number;
      audioFile: string;
    };

    export type AutonomousVideoProps = {
      topic: string;
      fps: number;
      width: number;
      height: number;
      scenes: SceneData[];
    };

    const SceneSlide: React.FC<{ scene: SceneData; totalScenes: number; topic: string }> = ({
      scene,
      totalScenes,
      topic,
    }) => {
      const frame = useCurrentFrame();
      const { fps, width, height, durationInFrames } = useVideoConfig();
      const isVertical = height > width;

      const enterSpring = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
      const cardSpring = spring({ frame: Math.max(0, frame - 8), fps, config: { damping: 16, stiffness: 110 } });
      const fadeOut = interpolate(frame, [Math.max(1, durationInFrames - 12), durationInFrames], [1, 0], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });

      const bgScale = interpolate(frame, [0, durationInFrames], [1.0, 1.12], { extrapolateRight: 'clamp' });
      const orbX = interpolate(frame, [0, durationInFrames], [15, 85]);
      const orbY = interpolate(frame, [0, durationInFrames], [25, 70]);
      const gridShift = (frame * 0.6) % 60;

      const words = scene.narration.split(/\\s+/).filter(Boolean);
      const wordsPerGroup = isVertical ? 4 : 6;
      const activeIdx = Math.min(words.length - 1, Math.floor((frame / Math.max(1, durationInFrames)) * words.length));
      const groupIdx = Math.floor(activeIdx / wordsPerGroup);
      const visibleWords = words.slice(groupIdx * wordsPerGroup, (groupIdx + 1) * wordsPerGroup);
      const progressPct = interpolate(frame, [0, durationInFrames], [0, 100], { extrapolateRight: 'clamp' });

      const bars = Array.from({ length: 18 }, (_, i) => 16 + Math.abs(Math.sin(frame * 0.14 + i * 0.55)) * 46);

      return (
        <AbsoluteFill
          style={{
            backgroundColor: '#050814',
            fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
            color: '#FFFFFF',
            overflow: 'hidden',
            opacity: fadeOut,
          }}
        >
          {scene.audioFile ? <Audio src={staticFile(scene.audioFile)} /> : null}

          <AbsoluteFill style={{ transform: `scale(${bgScale})` }}>
            <div
              style={{
                position: 'absolute',
                left: `${orbX}%`,
                top: `${orbY}%`,
                width: isVertical ? 680 : 780,
                height: isVertical ? 680 : 780,
                borderRadius: '50%',
                transform: 'translate(-50%, -50%)',
                background: `radial-gradient(circle, ${scene.accentColor}44 0%, ${scene.secondaryColor}18 45%, transparent 72%)`,
                filter: 'blur(40px)',
              }}
            />
            <svg width="100%" height="100%" style={{ opacity: 0.18 }}>
              <defs>
                <pattern
                  id={`grid-${scene.index}`}
                  width="60"
                  height="60"
                  patternUnits="userSpaceOnUse"
                  patternTransform={`translate(${gridShift}, ${gridShift * 0.5})`}
                >
                  <path d="M 60 0 L 0 0 0 60" fill="none" stroke={scene.accentColor} strokeWidth="1" />
                </pattern>
              </defs>
              <rect width="100%" height="100%" fill={`url(#grid-${scene.index})`} />
            </svg>
          </AbsoluteFill>

          <AbsoluteFill
            style={{
              padding: isVertical ? '80px 56px' : '48px 72px',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
            }}
          >
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                opacity: enterSpring,
                transform: `translateY(${interpolate(enterSpring, [0, 1], [-24, 0])}px)`,
              }}
            >
              <div
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 12,
                  padding: '10px 22px',
                  borderRadius: 999,
                  backgroundColor: 'rgba(15, 23, 42, 0.85)',
                  border: `2px solid ${scene.accentColor}`,
                  fontSize: isVertical ? 26 : 20,
                  fontWeight: 800,
                  letterSpacing: 1.5,
                  color: scene.accentColor,
                }}
              >
                <span>{scene.era}</span>
                <span style={{ opacity: 0.4 }}>|</span>
                <span style={{ color: '#E2E8F0' }}>
                  SCENE {scene.index}/{totalScenes}
                </span>
              </div>
              {!isVertical && (
                <div style={{ fontSize: 18, fontWeight: 700, color: '#94A3B8', textTransform: 'uppercase' }}>
                  {topic.slice(0, 48)}
                </div>
              )}
            </div>

            <div
              style={{
                backgroundColor: 'rgba(10, 16, 32, 0.80)',
                border: `2px solid ${scene.accentColor}66`,
                borderRadius: 28,
                padding: isVertical ? '52px 42px' : '40px 52px',
                transform: `scale(${interpolate(cardSpring, [0, 1], [0.92, 1])})`,
                opacity: cardSpring,
              }}
            >
              <div
                style={{
                  fontSize: isVertical ? 64 : 58,
                  fontWeight: 900,
                  lineHeight: 1.12,
                  marginBottom: 24,
                  background: `linear-gradient(90deg, #FFFFFF 0%, ${scene.accentColor} 100%)`,
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                }}
              >
                {scene.title}
              </div>

              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: 20,
                  paddingTop: 20,
                  borderTop: '1px solid rgba(148, 163, 184, 0.2)',
                }}
              >
                <div>
                  <div style={{ fontSize: isVertical ? 22 : 16, fontWeight: 700, color: '#94A3B8', letterSpacing: 2 }}>
                    {scene.statLabel}
                  </div>
                  <div style={{ fontSize: isVertical ? 40 : 34, fontWeight: 900, color: scene.accentColor, marginTop: 4 }}>
                    {scene.statValue}
                  </div>
                </div>
                <svg width="260" height="72" viewBox="0 0 260 72">
                  {bars.map((bh, idx) => (
                    <rect
                      key={idx}
                      x={idx * 14 + 4}
                      y={36 - bh / 2}
                      width="8"
                      height={bh}
                      rx="4"
                      fill={idx % 2 === 0 ? scene.accentColor : scene.secondaryColor}
                      opacity={0.9}
                    />
                  ))}
                </svg>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              <div
                style={{
                  backgroundColor: 'rgba(5, 8, 20, 0.90)',
                  border: `2px solid ${scene.secondaryColor}88`,
                  borderRadius: 20,
                  padding: isVertical ? '28px 32px' : '22px 36px',
                  display: 'flex',
                  flexWrap: 'wrap',
                  justifyContent: 'center',
                  gap: isVertical ? 14 : 12,
                }}
              >
                {visibleWords.map((word, wIdx) => {
                  const pos = groupIdx * wordsPerGroup + wIdx;
                  const isActive = pos === activeIdx;
                  const isSpoken = pos <= activeIdx;
                  return (
                    <span
                      key={`${groupIdx}-${wIdx}`}
                      style={{
                        fontSize: isVertical ? 46 : 36,
                        fontWeight: 900,
                        color: isActive ? '#050814' : isSpoken ? '#FFFFFF' : '#64748B',
                        backgroundColor: isActive ? scene.accentColor : 'transparent',
                        padding: isActive ? '2px 14px' : '2px 4px',
                        borderRadius: 10,
                      }}
                    >
                      {word}
                    </span>
                  );
                })}
              </div>
              <div style={{ width: '100%', height: 8, borderRadius: 99, backgroundColor: 'rgba(255,255,255,0.12)', overflow: 'hidden' }}>
                <div style={{ width: `${progressPct}%`, height: '100%', background: `linear-gradient(90deg, ${scene.accentColor}, ${scene.secondaryColor})` }} />
              </div>
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      );
    };

    export const AutonomousVideo: React.FC<AutonomousVideoProps> = ({ topic, scenes }) => {
      let offset = 0;
      return (
        <AbsoluteFill style={{ backgroundColor: '#050814' }}>
          {scenes.map((scene) => {
            const dur = Math.max(45, scene.durationInFrames || 90);
            const from = offset;
            offset += dur;
            return (
              <Sequence key={scene.index} from={from} durationInFrames={dur}>
                <SceneSlide scene={scene} totalScenes={scenes.length} topic={topic} />
              </Sequence>
            );
          })}
        </AbsoluteFill>
      );
    };
    ''').lstrip(), encoding="utf-8")

    if not (STUDIO_DIR / "node_modules").exists():
        print("[RemotionStudio] Installing Node dependencies and Headless Chromium...")
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=str(STUDIO_DIR), check=True)
        subprocess.run(["npx", "remotion", "browser", "ensure"], cwd=str(STUDIO_DIR), check=True)

def render_remotion_video(topic: str, v_format: str, out_name: str):
    from intelligence.api_failover import UniversalAPIFailover

    fps = 30
    width, height = (1080, 1920) if "shorts" in v_format else (1280, 720)
    palettes = [
        ("#38BDF8", "#818CF8"),
        ("#F43F5E", "#FB923C"),
        ("#10B981", "#34D399"),
        ("#F59E0B", "#EF4444"),
    ]

    prompt = (
        f"Create a 4-scene motion graphics documentary script about: '{topic}'.\n"
        f"Return ONLY a JSON array of 4 objects with keys: 'era', 'title', 'statLabel', 'statValue', 'narration' (22-30 words in English)."
    )
    raw = UniversalAPIFailover.fetch_ai_completion(prompt)
    scenes = []
    try:
        m = re.search(r"\[.*\]", raw, re.DOTALL)
        if m:
            parsed = json.loads(m.group(0))
            if isinstance(parsed, list) and len(parsed) >= 3:
                scenes = [x for x in parsed if isinstance(x, dict)][:4]
    except Exception:
        pass

    if not scenes:
        scenes = [
            {"era": "CHAPTER 01", "title": "THE ORIGIN STORY", "statLabel": "HISTORICAL IMPACT", "statValue": "GLOBAL SHIFT", "narration": f"The story of {topic} began with bold ambitions that transformed a local movement into a world-changing force."},
            {"era": "CHAPTER 02", "title": "STRATEGIC RISE", "statLabel": "EXPANSION RATE", "statValue": "UNSTOPPABLE FORCE", "narration": f"Through decisive strategy and innovation, {topic} reshaped borders, trade networks, and the balance of power."},
            {"era": "CHAPTER 03", "title": "THE TURNING POINT", "statLabel": "CLIMAX MOMENT", "statValue": "PEAK INFLUENCE", "narration": f"At the height of {topic}, monumental choices defined an era and echoed across generations."},
            {"era": "CHAPTER 04", "title": "ENDURING LEGACY", "statLabel": "MODERN ECHO", "statValue": "TIMELESS LESSON", "narration": f"Even today, the lessons of {topic} continue to shape modern history across America, Europe, and the world."}
        ]

    audio_dir = STUDIO_DIR / "public" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    async def _tts_all():
        import edge_tts
        async def _one(i: int, text: str):
            try:
                await edge_tts.Communicate(text, "en-US-ChristopherNeural", rate="+2%").save(str(audio_dir / f"scene_{i}.mp3"))
            except Exception:
                pass
        await asyncio.gather(*[_one(i + 1, str(s.get("narration", ""))) for i, s in enumerate(scenes)])

    asyncio.run(_tts_all())

    ffprobe = shutil.which("ffprobe")
    final_scenes = []
    total_sec = 0.0
    for idx, s in enumerate(scenes):
        c1, c2 = palettes[idx % len(palettes)]
        mp3 = audio_dir / f"scene_{idx + 1}.mp3"
        dur = 5.5
        audio_rel = ""
        if mp3.exists() and mp3.stat().st_size > 1000:
            audio_rel = f"audio/scene_{idx + 1}.mp3"
            if ffprobe:
                res = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(mp3)], capture_output=True, text=True)
                try:
                    dur = max(3.5, float(res.stdout.strip())) + 0.4
                except Exception:
                    pass
        total_sec += dur
        final_scenes.append({
            "index": idx + 1,
            "era": str(s.get("era") or f"CHAPTER 0{idx + 1}")[:20].upper(),
            "title": str(s.get("title") or f"SCENE {idx + 1}")[:44].upper(),
            "narration": str(s.get("narration") or "").strip(),
            "accentColor": c1,
            "secondaryColor": c2,
            "statLabel": str(s.get("statLabel") or "KEY INSIGHT")[:22].upper(),
            "statValue": str(s.get("statValue") or "VERIFIED")[:24].upper(),
            "durationInFrames": int(math.ceil(dur * fps)),
            "audioFile": audio_rel
        })

    props_path = STUDIO_DIR / "props.json"
    props_path.write_text(json.dumps({"topic": topic, "fps": fps, "width": width, "hei
