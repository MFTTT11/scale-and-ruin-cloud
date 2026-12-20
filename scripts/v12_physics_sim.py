"""
Scale & Ruin V14 — Real-Photo Cinema X-Ray & Telemetry HUD Engine (`v12_physics_sim.py`)
Replaces primitive dark-box / moving-dot diagrams (which caused mid-video swipe-aways) with
broadcast-grade 30fps X-Ray Blueprint Scans overlaid directly onto REAL HD machine photography:
  - Animated cyan/crimson laser X-ray scanline sweeping across the real machine photo
  - Pulsing target reticle + glowing 270-degree circular telemetry arc gauge
  - Live animated digital stress/pressure/decibel readout + phase-shift danger -> solution banner
"""
import math
import subprocess
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

CLOUD_ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = CLOUD_ROOT / "assets" / "fonts"
FONT_BOLD = FONT_DIR / "Montserrat-Black.ttf"
FONT_SEMI = FONT_DIR / "Montserrat-ExtraBold.ttf"
FONT_MONO = FONT_DIR / "JetBrainsMono-Bold.ttf"

BG = (6, 10, 18)
WHITE = (248, 250, 255)
SILVER = (182, 198, 220)
CYAN = (52, 218, 255)
AMBER = (255, 196, 46)
CRIMSON = (255, 58, 78)
EMERALD = (38, 238, 146)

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


def _prepare_xray_photo_plates(bg_photo: Optional[Path]) -> Tuple[Image.Image, Image.Image]:
    """
    Creates two 1200x2133 overscan plates from a real HD machine photograph:
      1. `normal_plate`: Darkened high-contrast cinema plate
      2. `xray_plate`: Blueprint cyan-edge X-ray glowing wireframe composite of the REAL machine!
    """
    tw, th = 1200, 2133
    target_ar = tw / th
    if bg_photo and bg_photo.exists():
        src = Image.open(bg_photo).convert("RGB")
        w, h = src.size
        ar = w / max(1, h)
        if ar >= 1.45:
            cw = int(h * target_ar)
            bg = src.crop(((w - cw) // 2, 0, (w + cw) // 2, h)).resize((tw, th), Image.Resampling.LANCZOS)
            bg = bg.filter(ImageFilter.GaussianBlur(radius=28))
            bg = ImageEnhance.Brightness(bg).enhance(0.30)
            fg_w = 1160
            fg_h = min(1450, int(round(fg_w / ar)))
            fg = src.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
            bg.paste(fg, ((tw - fg_w) // 2, (th - fg_h) // 2 - 110))
            base = bg
        elif ar > target_ar:
            cw = int(h * target_ar)
            base = src.crop(((w - cw) // 2, 0, (w + cw) // 2, h)).resize((tw, th), Image.Resampling.LANCZOS)
        else:
            ch = int(w / target_ar)
            base = src.crop((0, (h - ch) // 2, w, (h + ch) // 2)).resize((tw, th), Image.Resampling.LANCZOS)

        normal_plate = ImageEnhance.Contrast(ImageEnhance.Brightness(base, ).enhance(0.46)).enhance(1.22)
        gray = base.convert("L")
        edges = gray.filter(ImageFilter.FIND_EDGES)
        edges = ImageEnhance.Contrast(edges).enhance(2.6)
        # Cyan/blue X-ray blueprint glow fused with darkened structure
        r_ch = ImageEnhance.Brightness(gray).enhance(0.14)
        g_ch = ImageEnhance.Brightness(edges).enhance(0.85)
        b_ch = ImageEnhance.Brightness(edges).enhance(1.25)
        xray_raw = Image.merge("RGB", (r_ch, g_ch, b_ch))
        xray_plate = Image.blend(normal_plate, xray_raw, 0.62)
        return normal_plate, xray_plate

    p1 = Image.new("RGB", (tw, th), (8, 13, 24))
    p2 = Image.new("RGB", (tw, th), (6, 20, 36))
    return p1, p2


def render_simulation(spec: dict, out_mp4: Path, dur: float = 5.6, bg_photo: Optional[Path] = None) -> Path:
    if out_mp4.exists() and out_mp4.stat().st_size > 25000:
        return out_mp4

    sim_type = spec.get("type", "pressure_cutaway")
    accent = COLOR_MAP.get(spec.get("accent", "cyan"), CYAN)
    frames = max(45, int(round(dur * 30)))
    normal_plate, xray_plate = _prepare_xray_photo_plates(bg_photo)
    proc = _spawn_writer(out_mp4)

    f_tag = F(FONT_MONO, 22)
    f_stat = F(FONT_MONO, 24)
    f_val = F(FONT_BOLD, 66)
    f_unit = F(FONT_MONO, 25)
    f_foot = F(FONT_SEMI, 25)

    for fr in range(frames):
        p = fr / max(1, frames - 1)
        phase2 = p >= 0.48
        sp = _ease((p - 0.48) / 0.52) if phase2 else _ease(p / 0.48)

        # Smooth 30fps camera push-in across the real photograph + X-ray laser reveal split!
        zx = int(60 * p)
        zy = int(106 * p)
        crop_box = (zx, zy, zx + 1080, zy + 1920)
        frame_norm = normal_plate.crop(crop_box)
        frame_xray = xray_plate.crop(crop_box)

        # Laser scanline sweeps top->bottom revealing the live X-ray wireframe layer!
        scan_y = int(280 + ((fr * 19) % 860))
        img = frame_norm.copy()
        xray_band_top = max(240, scan_y - 290)
        xray_strip = frame_xray.crop((0, xray_band_top, 1080, scan_y))
        img.paste(xray_strip, (0, xray_band_top))

        overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        # Subtle engineering blueprint grid over X-ray zone
        for gx in range(90, 1080, 90):
            d.line([(gx, 240), (gx, 1140)], fill=(52, 218, 255, 22), width=1)
        for gy in range(260, 1140, 90):
            d.line([(0, gy), (1080, gy)], fill=(52, 218, 255, 22), width=1)

        # Glowing laser scan bar
        laser_col = EMERALD if phase2 else CYAN
        d.rectangle([0, scan_y - 10, 1080, scan_y], fill=(*laser_col, 55))
        d.line([(0, scan_y), (1080, scan_y)], fill=(*laser_col, 235), width=4)

        # Top HUD Header Card (Mobile safe-zone y=205..370)
        state_col = (EMERALD if sim_type != "cavitation_vortex" else CRIMSON) if phase2 else (CRIMSON if sim_type != "scale_race" else accent)
        tag_txt = spec.get("tag", "X-RAY PHYSICS TELEMETRY").upper()
        headline = spec.get("title_after", "ENGINEERED MECHANISM ENGAGED") if phase2 else spec.get("title_before", "LETHAL EXTREME PHYSICS LOAD")

        d.rounded_rectangle([64, 200, 1016, 362], radius=20, fill=(7, 12, 22, 222), outline=(*state_col, 245), width=3)
        d.text((96, 218), f"● {tag_txt}", font=f_tag, fill=(*state_col, 255))
        ft = F(FONT_BOLD, 36)
        for sz in range(36, 22, -2):
            ft = F(FONT_BOLD, sz)
            if d.textbbox((0, 0), headline, font=ft)[2] <= 885:
                break
        d.text((96, 256), headline, font=ft, fill=(*WHITE, 255))
        d.text((96, 314), spec.get("footer", "LIVE STRUCTURAL X-RAY SCAN"), font=F(FONT_MONO, 20), fill=(*SILVER, 235))

        if sim_type == "scale_race":
            bars = spec.get("bars", [
                ["STANDARD LIMIT", 15, "15 UNITS", "crimson"],
                ["EXTREME MACHINE", 100, "100 UNITS", "emerald"],
            ])
            max_v = max(1e-6, max(float(b[1]) for b in bars))
            y0 = 445
            step_y = min(170, int(560 / max(1, len(bars))))
            for idx, b in enumerate(bars[:3]):
                lbl, val, val_txt, cname = b[0], float(b[1]), b[2], b[3]
                bcol = COLOR_MAP.get(cname, accent)
                y = y0 + idx * step_y
                d.rounded_rectangle([72, y, 1008, y + 132], radius=16, fill=(7, 12, 22, 205), outline=(*bcol, 150), width=2)
                d.text((98, y + 14), str(lbl).upper(), font=f_stat, fill=(*WHITE, 255))
                bw = int(860 * (val / max_v) * _ease(min(1.0, p * 1.4)))
                d.rounded_rectangle([98, y + 56, 978, y + 110], radius=12, fill=(18, 28, 46, 230))
                if bw > 20:
                    d.rounded_rectangle([98, y + 56, 98 + bw, y + 110], radius=12, fill=(*bcol, 245))
                d.text((116, y + 64), str(val_txt), font=F(FONT_BOLD, 30), fill=(*BG, 255) if bw > 310 else (*WHITE, 255))
        else:
            # Center X-Ray Target Reticle + Live 270° Circular Telemetry Gauge over the REAL machine!
            v0 = float(spec.get("start_val", 15))
            v1 = float(spec.get("end_val", 2400))
            cur_v = v0 + (v1 - v0) * _ease(min(1.0, p * 1.25))
            cx, cy = 540, 705

            # Pulsing concentric radar/X-ray rings
            pulse_r = 185 + int(14 * math.sin(fr * 0.32))
            d.ellipse([cx - pulse_r, cy - pulse_r, cx + pulse_r, cy + pulse_r], outline=(*state_col, 95), width=2)
            d.ellipse([cx - 152, cy - 152, cx + 152, cy + 152], fill=(6, 11, 20, 178), outline=(255, 255, 255, 45), width=3)

            # 270-degree animated gauge arc
            arc_box = [cx - 152, cy - 152, cx + 152, cy + 152]
            d.arc(arc_box, start=135, end=405, fill=(30, 44, 68, 210), width=16)
            sweep_deg = int(270 * _ease(min(1.0, p * 1.25)))
            if sweep_deg > 3:
                d.arc(arc_box, start=135, end=135 + sweep_deg, fill=(*state_col, 255), width=16)

            # Crosshair ticks
            for ang_d in (0, 90, 180, 270):
                ar_r = math.radians(ang_d)
                x1, y1 = cx + int(166 * math.cos(ar_r)), cy + int(166 * math.sin(ar_r))
                x2, y2 = cx + int(196 * math.cos(ar_r)), cy + int(196 * math.sin(ar_r))
                d.line([(x1, y1), (x2, y2)], fill=(*state_col, 210), width=3)

            # Live Digital Metric inside the HUD ring
            val_str = f"{cur_v:,.0f}"
            vw = d.textbbox((0, 0), val_str, font=f_val)[2]
            d.text((cx - vw // 2, cy - 52), val_str, font=f_val, fill=(*WHITE, 255))

            unit_str = str(spec.get("unit", "PSI")).upper()
            uw = d.textbbox((0, 0), unit_str, font=f_unit)[2]
            d.text((cx - uw // 2, cy + 26), unit_str, font=f_unit, fill=(*state_col, 255))

            mlbl = str(spec.get("metric_label", "PEAK LOAD")).upper()
            mw = d.textbbox((0, 0), mlbl, font=f_foot)[2]
            d.rounded_rectangle([cx - mw // 2 - 28, 912, cx + mw // 2 + 28, 968], radius=14, fill=(7, 12, 22, 220), outline=(*state_col, 210), width=2)
            d.text((cx - mw // 2, 924), mlbl, font=f_foot, fill=(*WHITE, 255))

        out_rgb = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        proc.stdin.write(out_rgb.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"v12_physics_sim V14 failed for {out_mp4}")
    return out_mp4
