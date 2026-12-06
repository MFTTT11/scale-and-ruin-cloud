"""
Scale & Ruin V12 — Cross-Platform 30fps Cinema Physics Simulations (`v12_physics_sim.py`)
100% OS-independent (Windows + Ubuntu GitHub Actions) using bundled static TTF fonts.
Provides 4 clean, uncluttered dark-cinema engineering simulation types:
  - pressure_cutaway
  - cavitation_vortex
  - thermal_stress
  - scale_race
"""
import math
import subprocess
from pathlib import Path
from typing import Tuple
from PIL import Image, ImageDraw, ImageFont

CLOUD_ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = CLOUD_ROOT / "assets" / "fonts"
FONT_BOLD = FONT_DIR / "Montserrat-Black.ttf"
FONT_SEMI = FONT_DIR / "Montserrat-ExtraBold.ttf"
FONT_MONO = FONT_DIR / "JetBrainsMono-Bold.ttf"

BG = (6, 9, 16)
CARD = (12, 18, 30)
WHITE = (248, 250, 255)
SILVER = (176, 190, 210)
CYAN = (52, 214, 255)
AMBER = (255, 190, 44)
CRIMSON = (255, 56, 76)
EMERALD = (36, 234, 142)

COLOR_MAP = {
    "cyan": CYAN,
    "amber": AMBER,
    "crimson": CRIMSON,
    "emerald": EMERALD,
}


def F(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _spawn_writer(out_mp4: Path):
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-s", "1080x1920", "-pix_fmt", "rgb24", "-r", "30",
        "-i", "-",
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "15360",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ], stdin=subprocess.PIPE)


def _grid_and_card(d: ImageDraw.ImageDraw, tag: str, title: str, stat: str, col: Tuple[int, int, int]):
    for gx in range(90, 1080, 90):
        d.line([(gx, 160), (gx, 1160)], fill=(15, 23, 38), width=1)
    for gy in range(180, 1160, 90):
        d.line([(0, gy), (1080, gy)], fill=(15, 23, 38), width=1)

    d.rounded_rectangle([68, 175, 1012, 345], radius=18, fill=CARD, outline=col, width=3)
    d.text((100, 196), tag.upper(), font=F(FONT_MONO, 22), fill=col)
    ft = F(FONT_BOLD, 38)
    for sz in range(38, 22, -2):
        ft = F(FONT_BOLD, sz)
        if d.textbbox((0, 0), title, font=ft)[2] <= 875:
            break
    d.text((100, 234), title, font=ft, fill=WHITE)
    d.text((100, 294), stat, font=F(FONT_MONO, 22), fill=SILVER)


def render_simulation(spec: dict, out_mp4: Path, dur: float = 5.6) -> Path:
    if out_mp4.exists() and out_mp4.stat().st_size > 25000:
        return out_mp4

    sim_type = spec.get("type", "pressure_cutaway")
    accent = COLOR_MAP.get(spec.get("accent", "cyan"), CYAN)
    frames = max(45, int(round(dur * 30)))
    proc = _spawn_writer(out_mp4)

    for fr in range(frames):
        p = fr / max(1, frames - 1)
        phase2 = p >= 0.46
        sp = _ease((p - 0.46) / 0.44) if phase2 else _ease(p / 0.46)
        img = Image.new("RGB", (1080, 1920), BG)
        d = ImageDraw.Draw(img)

        if sim_type == "cavitation_vortex":
            # Spinning submarine/ship/turbine rotor + imploding vacuum vapor bubbles!
            rpm = int(spec.get("start_val", 120) + (spec.get("end_val", 420) - spec.get("start_val", 120)) * p)
            _grid_and_card(
                d, spec.get("tag", "HYDRODYNAMIC PHYSICS"),
                spec.get("title_after", "IMPLODING BUBBLES EAT SOLID STEEL") if phase2 else spec.get("title_before", "PRESSURE DROPS BELOW BOILING POINT"),
                f"{spec.get('metric_label', 'BLADE TIP SPEED')}: {rpm:,} {spec.get('unit', 'RPM')}",
                CRIMSON if phase2 else accent,
            )
            cx, cy = 540, 740
            ang0 = fr * 0.22
            # 5-blade skewed propeller / rotor
            for b in range(5):
                a = ang0 + b * (2 * math.pi / 5)
                pts = [
                    (cx + int(32 * math.cos(a - 0.4)), cy + int(32 * math.sin(a - 0.4))),
                    (cx + int(240 * math.cos(a - 0.16)), cy + int(240 * math.sin(a - 0.16))),
                    (cx + int(255 * math.cos(a + 0.18)), cy + int(255 * math.sin(a + 0.18))),
                    (cx + int(32 * math.cos(a + 0.4)), cy + int(32 * math.sin(a + 0.4))),
                ]
                d.polygon(pts, fill=(48, 66, 92), outline=WHITE, width=2)
                # Trailing cold-boil vapor bubbles off blade tips!
                for k in range(4):
                    ba = a - 0.25 - k * 0.18
                    br = 248 - k * 12
                    bx, by = cx + int(br * math.cos(ba)), cy + int(br * math.sin(ba))
                    rad = 14 - k * 2 + int(4 * abs(math.sin(fr * 0.5 + k)))
                    bcol = CRIMSON if (phase2 and k >= 2) else CYAN
                    d.ellipse([bx - rad, by - rad, bx + rad, by + rad], outline=bcol, width=4)
            d.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], fill=(90, 110, 138), outline=accent, width=4)
            d.text((140, 1060), spec.get("footer", "0°C COLD VACUUM BOIL · 1,500 PSI SHOCKWAVE"), font=F(FONT_SEMI, 26), fill=AMBER if phase2 else CYAN)

        elif sim_type == "thermal_stress":
            t0 = float(spec.get("start_val", 70))
            t1 = float(spec.get("end_val", 2600))
            cur_t = t0 + (t1 - t0) * _ease(min(1.0, p * 1.35))
            _grid_and_card(
                d, spec.get("tag", "EXTREME THERMAL LOAD"),
                spec.get("title_after", "ACTIVE ENGINEERED SHIELD LOCKED") if phase2 else spec.get("title_before", "EXTREME HEAT SURPASSES MELTING POINT"),
                f"{spec.get('metric_label', 'TEMPERATURE')}: {cur_t:,.0f} {spec.get('unit', '°F')}",
                EMERALD if phase2 else CRIMSON,
            )
            # Glowing core block + expanding / cooled structural shell
            stretch = int(55 * _ease(p))
            d.rounded_rectangle([180 - stretch // 2, 520, 900 + stretch // 2, 740], radius=18, fill=(210, 68, 28), outline=AMBER, width=4)
            d.text((255, 608), spec.get("hot_zone", "EXTREME PLASMA / FRICTION ZONE"), font=F(FONT_SEMI, 28), fill=WHITE)
            # Protective cooling / expansion channels
            d.rounded_rectangle([180, 775, 900, 985], radius=18, fill=(16, 48, 72), outline=EMERALD if phase2 else CYAN, width=4)
            for k in range(7):
                fx = int(200 + ((fr * 16 + k * 98) % 660))
                d.ellipse([fx - 9, 808, fx + 9, 826], fill=CYAN)
            d.text((255, 868), spec.get("cool_zone", "ENGINEERED PROTECTION LAYER"), font=F(FONT_SEMI, 28), fill=EMERALD)
            d.text((160, 1055), spec.get("footer", "THERMAL PHYSICS · BUILT TO SURVIVE"), font=F(FONT_MONO, 23), fill=SILVER)

        elif sim_type == "scale_race":
            bars = spec.get("bars", [
                ["ORDINARY SYSTEM", 12, "12 UNITS", "crimson"],
                ["EXTREME MACHINE", 100, "100 UNITS", "emerald"],
            ])
            max_v = max(1e-6, max(float(b[1]) for b in bars))
            _grid_and_card(
                d, spec.get("tag", "ENGINEERING SCALE"),
                spec.get("title_after", spec.get("title_before", "UNIMAGINABLE POWER GAP")),
                spec.get("footer", "VERIFIED ENGINEERING COMPARISON"),
                accent,
            )
            y0 = 435
            step_y = min(165, int(620 / max(1, len(bars))))
            for idx, b in enumerate(bars[:4]):
                lbl, val, val_txt, cname = b[0], float(b[1]), b[2], b[3]
                bcol = COLOR_MAP.get(cname, accent)
                y = y0 + idx * step_y
                d.text((84, y), str(lbl).upper(), font=F(FONT_MONO, 24), fill=WHITE)
                bw = int(780 * (val / max_v) * _ease(min(1.0, p * 1.45)))
                d.rounded_rectangle([84, y + 38, 996, y + 102], radius=14, fill=(18, 27, 44))
                if bw > 18:
                    d.rounded_rectangle([84, y + 38, 84 + bw, y + 102], radius=14, fill=bcol)
                d.text((104, y + 52), str(val_txt), font=F(FONT_BOLD, 30), fill=BG if bw > 290 else WHITE)

        else:  # pressure_cutaway (default)
            v0 = float(spec.get("start_val", 100))
            v1 = float(spec.get("end_val", 8500))
            cur_v = v0 + (v1 - v0) * (_ease(p / 0.46) if not phase2 else (1.0 - 0.82 * sp))
            _grid_and_card(
                d, spec.get("tag", "STRUCTURAL PHYSICS"),
                spec.get("title_after", "ENGINEERED SHIELD ABSORBS 99% LOAD") if phase2 else spec.get("title_before", "UNCHECKED FORCE WOULD SHATTER STEEL"),
                f"{spec.get('metric_label', 'PEAK FORCE')}: {cur_v:,.0f} {spec.get('unit', 'TONS')}",
                EMERALD if phase2 else CRIMSON,
            )
            # Target core on right
            d.rounded_rectangle([750, 490, 965, 990], radius=18, fill=(20, 32, 52), outline=EMERALD if phase2 else CRIMSON, width=4)
            d.text((776, 540), spec.get("core_label", "CORE"), font=F(FONT_MONO, 24), fill=WHITE)
            d.text((776, 595), f"{cur_v:,.0f}", font=F(FONT_BOLD, 48), fill=EMERALD if phase2 else CRIMSON)
            d.text((776, 662), spec.get("unit", "TONS"), font=F(FONT_MONO, 22), fill=SILVER)

            # Incoming force waves
            for w in range(6):
                ph = ((fr * 0.062) + w * 0.165) % 1.0
                wx = int(90 + ph * (485 if phase2 else 650))
                wy = 540 + w * 74 + int(10 * math.sin(fr * 0.25 + w))
                d.ellipse([wx - 16, wy - 16, wx + 16, wy + 16], fill=AMBER if phase2 else CRIMSON)
                d.line([(wx - 52, wy), (wx, wy)], fill=CRIMSON, width=6)

            if phase2:
                bh = int(500 * sp)
                d.rounded_rectangle([588, 740 - bh // 2, 632, 740 + bh // 2], radius=14, fill=accent, outline=WHITE, width=3)
                d.text((120, 1052), spec.get("footer", "ACTIVE ENGINEERING MECHANISM ENGAGED"), font=F(FONT_SEMI, 26), fill=EMERALD)
            else:
                d.text((120, 1052), f"DANGER: {spec.get('metric_label', 'PEAK FORCE')}", font=F(FONT_SEMI, 26), fill=CRIMSON)

        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"v12_physics_sim failed for {out_mp4}")
    return out_mp4
