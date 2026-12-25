"""
Scale & Ruin — V12 VIRAL BREAKOUT CLOUD ENGINE (`v12_viral_engine.py`)
Built from forensic channel audit (fixing why Shorts stalled at 45-58% STAY% despite 110% AVP%):
1. ZERO TEMPLATE CLUTTER AT 0.00s: No top banners, no kickers, no watermarks, no boxes!
   Starts directly on high-velocity REAL MOTION VIDEO + 0.35s 1.14x->1.00x punch-zoom + 0.00s whoosh impact!
2. WARM HUMAN DOCUMENTARY VOICE: `en-US-AndrewMultilingualNeural` / `en-US-BrianMultilingualNeural`
   at natural +9% pace (replaces rushed +16% synthetic feel that caused 72% swipe-away!).
3. 34s-44s SWEET SPOT + SEAMLESS CLIFFHANGER LOOP: Mirrors our #1 2,364-view / 110.2% AVP Concorde format!
4. POP-BOUNCE WORD/2-WORD CAPTIONS: Static `Montserrat-Black.ttf` via FFmpeg `fontsdir` (100% identical
   on Windows & Ubuntu GitHub Actions!) with `\fscx118\fscy118\t(0,85,\fscx100\fscy100)` kinetic pop!
5. PEAK-DOPAMINE MICRO-CTA: Clean subscriber pill pops 0.6s after climax reveal and clears 2.5s before loop!
"""
import asyncio
import json
import math
import struct
import subprocess
import time
import urllib.request
import wave
from pathlib import Path
from typing import List, Optional, Tuple

import edge_tts
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import v12_physics_sim as sim

CLOUD_ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = CLOUD_ROOT / "assets" / "fonts"
FONT_BOLD = FONT_DIR / "Montserrat-Black.ttf"
WORK_DIR = CLOUD_ROOT / "build" / "v12_shorts"
OUT_DIR = CLOUD_ROOT / "outputs"
MEDIA_CACHE = CLOUD_ROOT / "assets" / "media_cache"

for _d in (WORK_DIR, OUT_DIR, MEDIA_CACHE):
    _d.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "ScaleAndRuinEngine/12.0 (https://www.youtube.com/@ScaleAndRuin)"}

VOICE_PERSONAS = {
    "andrew_warm": ("en-US-AndrewNeural", "+11%"),
    "brian_crisp": ("en-US-BrianNeural", "+10%"),
    "christopher_deep": ("en-US-AndrewNeural", "+11%"),
    "steffan_bold": ("en-US-BrianNeural", "+10%"),
}


def clean_script_for_tts(script: str) -> str:
    """
    Eliminates Unicode em-dash / double-hyphen TTS choke points that caused robotic pauses,
    ensuring natural native-English documentary prosody and a seamless loop tail.
    """
    s = script.strip()
    s = s.replace("Wrong—", "Wrong. ").replace("wrong—", "wrong. ")
    s = s.replace("—which is the exact reason", ", which is the exact reason")
    s = s.replace(" — ", ", ").replace("—", ", ").replace("--", ", ")
    while "  " in s:
        s = s.replace("  ", " ")
    return s


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
    ], text=True).strip()
    return float(out)


def fetch_media_asset(url: str, filename: str) -> Path:
    if url.startswith("local:"):
        local_p = CLOUD_ROOT / url[len("local:"):]
        if not local_p.exists():
            raise RuntimeError(f"Missing bundled V15 studio asset: {local_p}")
        return local_p
    dest = MEDIA_CACHE / filename
    if dest.exists() and dest.stat().st_size > 15000:
        return dest
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=45) as r:
                data = r.read()
            if len(data) < 12000:
                raise RuntimeError(f"Asset too small ({len(data)} B): {url}")
            dest.write_bytes(data)
            return dest
        except Exception as e:
            if attempt == 2:
                raise RuntimeError(f"Failed downloading {url}: {e}") from e
            time.sleep(1.5 * (attempt + 1))
    return dest


async def synth_human_tts(text: str, mp3_path: Path, voice_name: str, rate: str) -> List[Tuple[float, float, str]]:
    words: List[Tuple[float, float, str]] = []
    for attempt in range(8):
        try:
            words.clear()
            comm = edge_tts.Communicate(text, voice=voice_name, rate=rate, boundary="WordBoundary")
            with open(mp3_path, "wb") as f:
                async for chunk in comm.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        s = chunk["offset"] / 10_000_000.0
                        d = chunk["duration"] / 10_000_000.0
                        words.append((round(s, 3), round(s + max(0.06, d), 3), str(chunk["text"])))
            if mp3_path.exists() and mp3_path.stat().st_size > 5000 and words:
                return words
        except Exception:
            await asyncio.sleep(2.0 + attempt * 1.5)
    raise RuntimeError(f"edge_tts failed after retries for {mp3_path.name}")


def trim_voiceover_for_loop(vo_mp3: Path, raw_words: List[Tuple[float, float, str]], out_wav: Path) -> Tuple[float, float]:
    raw_dur = ffprobe_dur(vo_mp3)
    tmp_lead = out_wav.with_name("vo_lead.wav")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(vo_mp3),
        "-af", "silenceremove=start_periods=1:start_duration=0:start_threshold=-52dB",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(tmp_lead),
    ], check=True)
    lead_dur = ffprobe_dur(tmp_lead)
    lead_offset = max(0.0, raw_dur - lead_dur)

    last_end = raw_words[-1][1] if raw_words else lead_dur
    final_dur = round(max(lead_dur - 0.12, (last_end - lead_offset) + 0.16), 2)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(tmp_lead),
        "-af", "apad=pad_dur=0.20", "-t", f"{final_dur:.3f}",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
    ], check=True)
    tmp_lead.unlink(missing_ok=True)
    return final_dur, round(lead_offset, 3)


def compact_voiceover_pauses(
    in_wav: Path,
    words: List[Tuple[float, float, str]],
    out_wav: Path,
    max_gap_s: float = 0.135,
    target_gap_s: float = 0.080,
) -> Tuple[float, List[Tuple[float, float, str]]]:
    """
    V13 Pro YouTuber 'Tight Breath-Cut' Waveform Compactor:
    - Excises dead-air pauses > 135ms down to a crisp 80ms natural breath with 8ms linear crossfade.
    - Shifts every caption WordBoundary timestamp by the exact sample count removed (1ms accuracy!).
    """
    with wave.open(str(in_wav), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        total_frames = wf.getnframes()
        raw = wf.readframes(total_frames)

    frame_bytes = nch * sw
    if len(words) < 2 or sw != 2:
        out_wav.write_bytes(in_wav.read_bytes())
        return round(total_frames / sr, 3), words

    cuts_frames: List[Tuple[int, int]] = []
    for i in range(len(words) - 1):
        g_start = words[i][1]
        g_end = words[i + 1][0]
        gap = g_end - g_start
        if gap > max_gap_s:
            trim_s = gap - target_gap_s
            # Remove from center of the silence gap to preserve consonant release & next word attack
            mid_s = (g_start + g_end) * 0.5
            c0 = max(0, int(round((mid_s - trim_s * 0.5) * sr)))
            c1 = min(total_frames, int(round((mid_s + trim_s * 0.5) * sr)))
            if c1 - c0 > int(0.025 * sr):
                if not cuts_frames or c0 > cuts_frames[-1][1] + int(0.02 * sr):
                    cuts_frames.append((c0, c1))

    if not cuts_frames:
        out_wav.write_bytes(in_wav.read_bytes())
        return round(total_frames / sr, 3), words

    out_chunks = bytearray()
    xfade = min(int(0.006 * sr), 280)
    prev_f = 0
    removed_timeline: List[Tuple[float, float]] = []  # (cut_end_orig_s, removed_dur_s)

    for c0, c1 in cuts_frames:
        out_chunks.extend(raw[prev_f * frame_bytes : c0 * frame_bytes])
        # Tiny 6ms crossfade at splice seam to prevent any zero-crossing click
        if xfade > 0 and len(out_chunks) >= xfade * frame_bytes and (c1 + xfade) <= total_frames:
            tail_start = len(out_chunks) - xfade * frame_bytes
            for k in range(xfade):
                alpha = k / float(xfade)
                for ch_i in range(nch):
                    off_a = tail_start + (k * nch + ch_i) * 2
                    off_b = (c1 + k) * frame_bytes + ch_i * 2
                    sa = struct.unpack_from("<h", out_chunks, off_a)[0]
                    sb = struct.unpack_from("<h", raw, off_b)[0]
                    mixed = int(round(sa * (1.0 - alpha) + sb * alpha))
                    struct.pack_into("<h", out_chunks, off_a, max(-32767, min(32767, mixed)))
            prev_f = c1 + xfade
            removed_frames = (c1 + xfade) - c0
        else:
            prev_f = c1
            removed_frames = c1 - c0
        removed_timeline.append((c1 / float(sr), removed_frames / float(sr)))

    out_chunks.extend(raw[prev_f * frame_bytes :])
    new_total_frames = len(out_chunks) // frame_bytes

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(nch)
        wf.setsampwidth(sw)
        wf.setframerate(sr)
        wf.writeframes(out_chunks)

    def shift_t(t_orig: float) -> float:
        shift = sum(rem for cut_end_s, rem in removed_timeline if t_orig >= cut_end_s - 0.01)
        return round(max(0.0, t_orig - shift), 3)

    new_dur = round(new_total_frames / float(sr), 2)
    new_words = []
    for s0, e0, wtxt in words:
        ns = min(new_dur, shift_t(s0))
        ne = min(new_dur, max(ns + 0.05, shift_t(e0)))
        new_words.append((ns, ne, wtxt))
    return new_dur, new_words


def synth_cinema_sfx_bed(
    dur: float,
    out_wav: Path,
    hits: List[float],
    risers: List[float],
    cut_ticks: Optional[List[float]] = None,
    audio_mood: str = "cinema_pulse",
):
    """V15 Layered Cinema Soundscape: sub-bass impact + themed atmosphere (sonar/jet/pressure) + crisp cut whooshes."""
    sr = 48000
    n = int(round(dur * sr))
    buf = bytearray(n * 4)
    ticks = cut_ticks or []
    for i in range(n):
        t = i / sr
        pulse = 0.55 + 0.45 * math.sin(2 * math.pi * 2.1 * t)
        val = 0.088 * pulse * math.sin(2 * math.pi * 54.0 * t) + 0.034 * math.sin(2 * math.pi * 108.0 * t)

        # Themed atmospheric texture (subtle, rich, never harsh!)
        if audio_mood == "deep_sonar":
            sp = t % 3.6
            if sp < 0.45:
                val += 0.095 * math.exp(-sp * 7.0) * math.sin(2 * math.pi * 1318.5 * sp)
        elif audio_mood == "jet_roar":
            val += 0.045 * (0.6 + 0.4 * math.sin(2 * math.pi * 0.9 * t)) * math.sin(2 * math.pi * 82.0 * t)
        elif audio_mood == "space_pulse":
            val += 0.042 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.55 * t)) * math.sin(2 * math.pi * 164.8 * t)

        # 0.00s crisp scroll-stopping whoosh + sub-thump!
        if t < 0.34:
            env = (1.0 - t / 0.34) ** 1.7
            sweep_f = 235.0 - 175.0 * (t / 0.34)
            val += 0.48 * env * math.sin(2 * math.pi * sweep_f * t)

        for ht in hits:
            dt = t - ht
            if 0.0 <= dt < 0.62:
                env = math.exp(-dt * 6.5)
                val += 0.54 * env * math.sin(2 * math.pi * (82.0 - 38.0 * dt) * dt)

        for ct_t in ticks:
            dt = t - ct_t
            if 0.0 <= dt < 0.12:
                env = (1.0 - dt / 0.12) ** 2.1
                val += 0.16 * env * math.sin(2 * math.pi * (310.0 - 165.0 * (dt / 0.12)) * dt)

        for rt in risers:
            dt = rt - t
            if 0.0 < dt <= 0.55:
                p = 1.0 - dt / 0.55
                val += 0.18 * (p ** 2) * math.sin(2 * math.pi * (140.0 + 260.0 * p) * t)

        s = max(-32000, min(32000, int(val * 32767)))
        struct.pack_into("<hh", buf, i * 4, s, s)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf)


def master_v12_audio(
    vo_wav: Path,
    dur: float,
    reveal_t: float,
    sdir: Path,
    cut_ticks: Optional[List[float]] = None,
    audio_mood: str = "cinema_pulse",
) -> Path:
    bed_wav = sdir / "bed_48k.wav"
    hits = [0.0, reveal_t]
    risers = [max(1.2, reveal_t - 0.05)]
    t_mid = round(dur * 0.33, 2)
    if abs(t_mid - reveal_t) > 1.8:
        hits.append(t_mid)
        risers.append(t_mid)
    synth_cinema_sfx_bed(dur + 0.1, bed_wav, hits=hits, risers=risers, cut_ticks=cut_ticks, audio_mood=audio_mood)

    drop_s = max(0.6, reveal_t - 0.38)
    drop_e = max(drop_s + 0.30, reveal_t - 0.02)
    master_wav = sdir / "master_v12_48k.wav"
    fc = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=75,"
        "acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120:makeup=2,asplit=2[vo][sc];"
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,"
        f"volume='if(between(t,{drop_s:.2f},{drop_e:.2f}),0.0,0.34)':eval=frame[bg0];"
        "[bg0][sc]sidechaincompress=threshold=0.02:ratio=5:attack=10:release=190[bg];"
        "[vo][bg]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.2:LRA=8,aresample=48000[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(vo_wav), "-i", str(bed_wav), "-t", f"{dur:.3f}",
        "-filter_complex", fc, "-map", "[aout]",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(master_wav),
    ], check=True)
    return master_wav


def _ass_ts(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h, r = divmod(cs, 360000)
    m, r = divmod(r, 6000)
    s, cs = divmod(r, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_v12_pop_captions(words: List[Tuple[float, float, str]], out_ass: Path, power_words: set):
    """
    Modern clean 1-to-2-word Pop-Bounce captions (Zack D / Cleo Abram style):
    - Uses bundled static `Montserrat` Black via FFmpeg `fontsdir`!
    - Subtle pop-in scale (`116% -> 100%` in 80ms), thick crisp stroke, vibrant gold/cyan highlights!
    """
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Montserrat,78,&H00FFFFFF,&H0034BEFF,&H0006080D,&H96000000,-1,0,0,0,100,100,1,0,1,7,4,5,90,150,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups = []
    cur = []
    chars = 0
    for w in words:
        wlen = len(w[2])
        if cur and (len(cur) >= 2 or chars + 1 + wlen > 15):
            groups.append(cur)
            cur = [w]
            chars = wlen
        else:
            cur.append(w)
            chars += (1 if chars else 0) + wlen
    if cur:
        groups.append(cur)

    events = []
    for gi, grp in enumerate(groups):
        s0 = grp[0][0]
        e0 = max(grp[-1][1], s0 + 0.20)
        if gi + 1 < len(groups):
            e0 = min(e0 + 0.06, groups[gi + 1][0][0])

        tokens = []
        for _, _, rw in grp:
            clean = rw.strip(".,!?;:\"'—-").upper()
            up = rw.upper()
            if any(c.isdigit() for c in clean):
                tokens.append(r"{\c&H2CBEFF&}" + up + r"{\c&HFFFFFF&}")
            elif clean in power_words:
                tokens.append(r"{\c&HFFE038&}" + up + r"{\c&HFFFFFF&}")
            else:
                tokens.append(up)

        txt = " ".join(tokens)
        if len(txt) > 16 and len(tokens) == 2:
            txt = tokens[0] + r"\N" + tokens[1]

        pop = r"{\an5\pos(510,1275)\fscx116\fscy116\t(0,80,\fscx100\fscy100)}"
        events.append(f"Dialogue: 0,{_ass_ts(s0)},{_ass_ts(e0)},Default,,0,0,0,,{pop}{txt}")

    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def render_v12_video_cut(src_video: Path, start_s: float, dur: float, out_mp4: Path, is_hook_cut: bool = False):
    frames = max(15, int(round(dur * 30)))
    try:
        src_dur = ffprobe_dur(src_video)
    except Exception:
        src_dur = max(dur + 2.0, start_s + dur)
    max_start = max(0.0, src_dur - dur - 0.25)
    if start_s > max_start:
        safe_start = (start_s % max_start) if max_start >= 1.5 else max_start
    else:
        safe_start = max(0.0, start_s)

    if is_hook_cut:
        # True 30fps dynamic punch-in crop preserving wider horizontal FOV so megastructures never crop off-screen!
        vf = (
            "scale=-2:2040:flags=lanczos,"
            "crop=1080:1920:'(iw-1080)/2':'(ih-1920)/2 - if(lte(n,12), (12-n)*5, 0)',"
            "setsar=1,fps=30,setpts=PTS-STARTPTS,"
            "eq=contrast=1.12:saturation=1.20:brightness=-0.01,"
            "unsharp=5:5:0.8:5:5:0.0,format=yuv420p"
        )
    else:
        vf = (
            "scale=-2:1960:flags=lanczos,"
            "crop=1080:1920:'(iw-1080)/2':'(ih-1920)/2',"
            "setsar=1,fps=30,setpts=PTS-STARTPTS,"
            "eq=contrast=1.10:saturation=1.16,"
            "unsharp=5:5:0.7:5:5:0.0,format=yuv420p"
        )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{safe_start:.2f}", "-i", str(src_video),
        "-vf", f"tpad=stop_mode=clone:stop_duration=4,{vf}",
        "-frames:v", str(frames),
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "15360",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-an",
        str(out_mp4),
    ], check=True)


def _smart_subject_crop_x(im: Image.Image, target_w: int) -> int:
    """
    Edge-energy saliency horizontal window finder: keeps off-center jets, oil platforms,
    bridges, and ships dead-center inside 9:16 crops instead of cutting them off-screen!
    """
    w, h = im.size
    if w <= target_w:
        return 0
    sw = 240
    sh = max(60, int(h * sw / w))
    edges = im.resize((sw, sh), Image.Resampling.BILINEAR).convert("L").filter(ImageFilter.FIND_EDGES)
    px = edges.load()
    # Weight middle-vertical band (where primary structures sit, ignoring top sky / bottom watermark)
    y0, y1 = int(sh * 0.12), int(sh * 0.88)
    col_energy = [sum(px[x, y] for y in range(y0, y1)) for x in range(sw)]
    win = max(10, int(round(target_w * sw / w)))
    if win >= sw:
        return (w - target_w) // 2
    best_x = (sw - win) // 2
    best_score = -1.0
    center_x = (sw - win) / 2.0
    cur = sum(col_energy[:win])
    for x in range(0, sw - win + 1):
        if x > 0:
            cur += col_energy[x + win - 1] - col_energy[x - 1]
        # Slight center tie-breaker (10%) so uniform scenes stay centered
        dist_pen = 1.0 - 0.10 * abs(x - center_x) / max(1.0, center_x)
        score = cur * dist_pen
        if score > best_score:
            best_score = score
            best_x = x
    return max(0, min(w - target_w, int(round(best_x * w / sw))))


def render_v12_photo_cut(src_img: Path, dur: float, mode: int, out_mp4: Path, is_hook_cut: bool = False):
    frames = max(15, int(round(dur * 30)))
    im = Image.open(src_img).convert("RGB")
    w, h = im.size
    ar = w / max(1, h)
    target_ar = 1080 / 1920

    # V15: Overscan 1320x2346 canvas enables buttery-smooth 30fps dolly-zoom & handheld breathing on bespoke 9:16 scenes!
    ow, oh = 1320, 2346
    if ar >= 1.50:
        bg_w = int(h * target_ar)
        bx = _smart_subject_crop_x(im, bg_w)
        bg = im.crop((bx, 0, bx + bg_w, h)).resize((ow, oh), Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=34))
        bg = ImageEnhance.Brightness(bg).enhance(0.38)
        fg_w = 1260
        fg_h = min(1550, int(round(fg_w / ar)))
        fg = im.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
        canvas = bg
        fy = (oh - fg_h) // 2 - 90
        canvas.paste(fg, ((ow - fg_w) // 2, fy))
        im_out = canvas
    elif ar > target_ar:
        nw = int(h * target_ar)
        sx = _smart_subject_crop_x(im, nw)
        im_out = im.crop((sx, 0, sx + nw, h)).resize((ow, oh), Image.Resampling.LANCZOS)
    else:
        nh = int(w / target_ar)
        im_out = im.crop((0, (h - nh) // 2, w, (h + nh) // 2)).resize((ow, oh), Image.Resampling.LANCZOS)

    prep_jpg = out_mp4.with_name(f"{out_mp4.stem}_prep.jpg")
    im_out.save(prep_jpg, quality=94)

    if is_hook_cut:
        # V15 0.00s SCROLL-STOP PUNCH-ZOOM + HANDHELD TENSION DRIFT (feels like a real 3D cinema camera!)
        vf = (
            f"zoompan=z='1.18 - 0.14*min(1,on/14) + 0.04*(on/{frames})':"
            f"x='iw/2-(iw/zoom/2) + 14*sin(on*0.24)':"
            f"y='ih/2-(ih/zoom/2) + 10*cos(on*0.19)':"
            f"d={frames}:s=1080x1920:fps=30,"
            "eq=contrast=1.10:saturation=1.16:brightness='if(lte(n,3),0.06*(4-n)/4,0)',"
            "unsharp=5:5:0.75:5:5:0.0,setsar=1,setpts=PTS-STARTPTS,format=yuv420p"
        )
    else:
        m = mode % 5
        if m == 0:
            # Smooth cinema dolly push-in (1.02x -> 1.15x)
            vf = (
                f"zoompan=z='1.02 + 0.13*(on/{frames})':"
                f"x='iw/2-(iw/zoom/2) + 8*sin(on*0.15)':"
                f"y='ih/2-(ih/zoom/2)':"
                f"d={frames}:s=1080x1920:fps=30,"
                "eq=contrast=1.09:saturation=1.15:brightness='if(lte(n,2),0.045*(3-n)/3,0)',setsar=1,setpts=PTS-STARTPTS,format=yuv420p"
            )
        elif m == 1:
            # Dramatic cinema pull-out reveal (1.16x -> 1.03x)
            vf = (
                f"zoompan=z='1.16 - 0.13*(on/{frames})':"
                f"x='iw/2-(iw/zoom/2)':"
                f"y='ih/2-(ih/zoom/2) + 8*cos(on*0.16)':"
                f"d={frames}:s=1080x1920:fps=30,"
                "eq=contrast=1.09:saturation=1.15:brightness='if(lte(n,2),0.045*(3-n)/3,0)',setsar=1,setpts=PTS-STARTPTS,format=yuv420p"
            )
        elif m == 2:
            # Fast lateral parallax pan left -> right
            vf = (
                f"crop=1080:1920:'min(240,240*n/{frames})':'210 - min(60,60*n/{frames})',"
                "eq=contrast=1.09:saturation=1.15:brightness='if(lte(n,2),0.045*(3-n)/3,0)',setsar=1,fps=30,setpts=PTS-STARTPTS,format=yuv420p"
            )
        elif m == 3:
            # Fast lateral parallax pan right -> left
            vf = (
                f"crop=1080:1920:'max(0,240-240*n/{frames})':'150 + min(65,65*n/{frames})',"
                "eq=contrast=1.09:saturation=1.15:brightness='if(lte(n,2),0.045*(3-n)/3,0)',setsar=1,fps=30,setpts=PTS-STARTPTS,format=yuv420p"
            )
        else:
            # Vertical crane tilt reveal
            vf = (
                f"crop=1080:1920:'120 + 45*sin(2*PI*n/{max(30, frames*2)})':'max(0,380-340*n/{frames})',"
                "eq=contrast=1.09:saturation=1.15:brightness='if(lte(n,2),0.045*(3-n)/3,0)',setsar=1,fps=30,setpts=PTS-STARTPTS,format=yuv420p"
            )

    in_args = ["-i", str(prep_jpg)] if "zoompan=" in vf else ["-loop", "1", "-i", str(prep_jpg)]
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        *in_args,
        "-vf", vf,
        "-frames:v", str(frames),
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "15360",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-an",
        str(out_mp4),
    ], check=True)
    prep_jpg.unlink(missing_ok=True)


def render_v12_sim_cut(sim_mp4: Path, start_s: float, dur: float, out_mp4: Path):
    frames = max(15, int(round(dur * 30)))
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start_s:.2f}", "-i", str(sim_mp4),
        "-vf", "tpad=stop_mode=clone:stop_duration=4,setsar=1,fps=30,setpts=PTS-STARTPTS,format=yuv420p",
        "-frames:v", str(frames),
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "15360",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-an",
        str(out_mp4),
    ], check=True)


def make_v12_clean_overlays(
    vignette_png: Path,
    cta_png: Path,
    hook_png: Optional[Path],
    cta_text: str,
    hook_badge: Optional[str],
    hook_mode: str = "minimal_1line_hook",
):
    """
    ULTRA-CLEAN V12.2 MOBILE-SAFE-ZONE OVERLAY:
    - Clears YouTube Shorts top bar (y < 180), right icons (x > 900), and bottom handle/title (y > 1420)!
    - Hook headline sits at y=205 (unobstructed on iOS & Android, works even on bright sky via contrast pill).
    - Peak-Dopamine Subscriber Micro-CTA sits at y=1085 right above kinetic captions!
    """
    vig = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    dv = ImageDraw.Draw(vig)
    for y in range(1040, 1920):
        a = int(195 * (((y - 1040) / 880.0) ** 1.35))
        dv.line([(0, y), (1080, y)], fill=(4, 6, 12, a))
    vig.save(vignette_png, "PNG")

    ct = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    dc = ImageDraw.Draw(ct)
    f_cta = ImageFont.truetype(str(FONT_BOLD), 28)
    tw = dc.textbbox((0, 0), cta_text, font=f_cta)[2]
    cx_mid = 495
    cx0, cx1 = cx_mid - tw // 2 - 30, cx_mid + tw // 2 + 30
    dc.rounded_rectangle([cx0, 1082, cx1, 1144], radius=18, fill=(8, 13, 24, 238), outline=(52, 214, 255, 255), width=3)
    dc.text((cx0 + 30, 1096), cta_text, font=f_cta, fill=(255, 255, 255, 255))
    ct.save(cta_png, "PNG")

    if hook_png and hook_badge:
        hk = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        dh = ImageDraw.Draw(hk)
        # V15 Ultra-Clean Cinema Shock Typography (NO clunky dark box! Crisp 2-tone stroke text!)
        fh = ImageFont.truetype(str(FONT_BOLD), 54)
        for sz in range(54, 30, -2):
            fh = ImageFont.truetype(str(FONT_BOLD), sz)
            if dh.textbbox((0, 0), hook_badge, font=fh)[2] <= 900:
                break
        bbox = dh.textbbox((0, 0), hook_badge, font=fh)
        hw = bbox[2] - bbox[0]
        hx, hy = (1080 - hw) // 2, 200
        parts = hook_badge.split()
        if len(parts) >= 2:
            mid = max(1, len(parts) // 2)
            p1 = " ".join(parts[:mid]) + " "
            p2 = " ".join(parts[mid:])
            w1 = dh.textbbox((0, 0), p1, font=fh)[2]
            dh.text((hx, hy), p1, font=fh, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(4, 6, 12, 255))
            dh.text((hx + w1, hy), p2, font=fh, fill=(255, 224, 56, 255), stroke_width=8, stroke_fill=(4, 6, 12, 255))
        else:
            dh.text((hx, hy), hook_badge, font=fh, fill=(255, 224, 56, 255), stroke_width=8, stroke_fill=(4, 6, 12, 255))
        hk.save(hook_png, "PNG")


def verify_mp4_integrity(mp4_path: Path, expected_dur: float):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4_path)
    ], text=True)
    info = json.loads(raw)
    v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"][0]

    if v["avg_frame_rate"] != "30/1":
        raise RuntimeError(f"CFR FAIL: {v['avg_frame_rate']}")
    if int(v["width"]) != 1080 or int(v["height"]) != 1920:
        raise RuntimeError(f"RES FAIL: {v['width']}x{v['height']}")
    if int(a["sample_rate"]) != 48000:
        raise RuntimeError(f"AUDIO SR FAIL: {a['sample_rate']}")
    vd, ad = float(v["duration"]), float(a["duration"])
    if abs(vd - ad) > 0.28 or abs(ad - expected_dur) > 0.40:
        raise RuntimeError(f"DURATION DRIFT: v={vd:.2f}s a={ad:.2f}s exp={expected_dur:.2f}s")


def find_word_time(words: List[Tuple[float, float, str]], kw: str, dur: float) -> float:
    t_kw = kw.lower().strip()
    for s, _, w in words:
        clean = w.lower().strip(".,!?\"'—-:")
        if (clean == t_kw or t_kw in clean) and 2.5 < s < dur - 3.0:
            return round(s, 2)
    return round(dur * 0.58, 2)


def auto_expand_v13_fast_shots(shots: list, target_dur: float) -> list:
    """
    V13 Hyper-Paced Visual Beat Engine (~1.8s-2.0s per cut, 14-16 cuts total):
    Eliminates 3.5-second static photo lingers that caused mid-video drop-offs!
    """
    target_cuts = max(13, min(16, int(round(target_dur / 1.95))))
    if len(shots) >= target_cuts:
        return shots

    vid_shots = [s for s in shots if s["kind"] == "video"]
    ph_shots = [s for s in shots if s["kind"] == "photo"]
    sim_shots = [s for s in shots if s["kind"] == "sim"]
    if not vid_shots or not ph_shots:
        return shots

    expanded = []
    # Opening 5.5s: 3 high-velocity visual beats (Video Hook -> Fast Photo Zoom -> Video Angle #2)
    v0 = dict(vid_shots[0])
    v1 = dict(vid_shots[min(1, len(vid_shots) - 1)])
    if v1.get("start") == v0.get("start"):
        v1["start"] = float(v0.get("start", 1.5)) + 2.6
    expanded.append(v0)
    expanded.append({"kind": "photo", "asset": ph_shots[0]["asset"], "mode": 0})
    expanded.append(v1)

    # Body beats: interleave simulations, fresh photo angles, and offset motion video cuts
    body_pattern = [
        sim_shots[0] if sim_shots else {"kind": "sim", "start": 0.0},
        {"kind": "photo", "asset": ph_shots[min(1, len(ph_shots) - 1)]["asset"], "mode": 1},
        {"kind": "video", "asset": vid_shots[0]["asset"], "start": float(vid_shots[0].get("start", 1.5)) + 4.2},
        {"kind": "photo", "asset": ph_shots[min(2, len(ph_shots) - 1)]["asset"], "mode": 2},
        sim_shots[min(1, len(sim_shots) - 1)] if sim_shots else {"kind": "sim", "start": 2.8},
        {"kind": "video", "asset": vid_shots[-1]["asset"], "start": float(vid_shots[-1].get("start", 2.5)) + 1.8},
        {"kind": "photo", "asset": ph_shots[0]["asset"], "mode": 3},
        {"kind": "video", "asset": vid_shots[min(2, len(vid_shots) - 1)]["asset"], "start": float(vid_shots[min(2, len(vid_shots) - 1)].get("start", 5.0)) + 2.0},
        {"kind": "photo", "asset": ph_shots[min(1, len(ph_shots) - 1)]["asset"], "mode": 2},
        {"kind": "sim", "start": 1.4},
        {"kind": "photo", "asset": ph_shots[min(2, len(ph_shots) - 1)]["asset"], "mode": 0},
        {"kind": "video", "asset": vid_shots[-1]["asset"], "start": float(vid_shots[-1].get("start", 2.5))},
    ]
    for b in body_pattern:
        if len(expanded) >= target_cuts:
            break
        expanded.append(dict(b))
    return expanded


async def build_v12_short(episode: dict, persona_key: str = "andrew_warm", hook_mode: str = "split_contrast_hook", force: bool = False) -> Tuple[Path, float]:
    slug = episode["slug"]
    final_mp4 = OUT_DIR / f"{slug}_1080x1920.mp4"
    if final_mp4.exists() and not force:
        d0 = ffprobe_dur(final_mp4)
        verify_mp4_integrity(final_mp4, d0)
        return final_mp4, d0

    sdir = WORK_DIR / slug
    sdir.mkdir(parents=True, exist_ok=True)

    # V13: Always enable visual 0.00s shock hook headline (upgrade legacy pure_cinema_action -> split_contrast_hook!)
    if hook_mode == "pure_cinema_action":
        hook_mode = "split_contrast_hook"

    voice_name, tts_rate = VOICE_PERSONAS.get(persona_key, VOICE_PERSONAS["andrew_warm"])
    vo_mp3 = sdir / "vo.mp3"
    clean_script = clean_script_for_tts(episode["script"])
    raw_words = await synth_human_tts(clean_script, vo_mp3, voice_name, tts_rate)

    vo_trimmed = sdir / "vo_trimmed_48k.wav"
    dur_raw, lead_off = trim_voiceover_for_loop(vo_mp3, raw_words, vo_trimmed)
    shifted_words = [
        (max(0.0, s - lead_off), min(dur_raw, max(s - lead_off + 0.05, e - lead_off)), w)
        for s, e, w in raw_words
    ]
    vo_wav = sdir / "vo_48k.wav"
    dur, words = compact_voiceover_pauses(vo_trimmed, shifted_words, vo_wav)
    vo_trimmed.unlink(missing_ok=True)
    if dur > 56.0:
        raise RuntimeError(f"V13 DURATION GATE: {slug} is {dur:.1f}s (>56s max)")

    # V15: Never replace curated V15 bespoke multi-scene shot lists! Only expand short legacy <=10-cut lists.
    if episode.get("v15_studio"):
        shots = list(episode["shots"])
    else:
        shots = auto_expand_v13_fast_shots(episode["shots"], dur)
    sub_dur = dur / len(shots)
    cut_ticks = [round(sub_dur * k, 2) for k in range(1, min(7, len(shots)))]

    reveal_t = find_word_time(words, episode.get("reveal_keyword", "secret"), dur)
    master_wav = master_v12_audio(vo_wav, dur, reveal_t, sdir, cut_ticks=cut_ticks, audio_mood=episode.get("audio_mood", "cinema_pulse"))

    ass_path = sdir / "captions.ass"
    write_v12_pop_captions(words, ass_path, set(w.upper() for w in episode.get("power_words", [])))

    # Download & cache real HD media assets FIRST so V14 X-Ray HUD renders directly over the real machine photo!
    media_map = {}
    for m in episode["media_assets"]:
        media_map[m["id"]] = fetch_media_asset(m["url"], m["filename"])

    # Pick dedicated real machine photo for V14 X-Ray Blueprint HUD background
    sim_bg = media_map.get("ph1") or media_map.get("ph0")
    sim_mp4 = sdir / "physics_sim_v14.mp4"
    sim_mp4.unlink(missing_ok=True)
    sim.render_simulation(episode["physics_sim"], sim_mp4, dur=6.0, bg_photo=sim_bg)

    # V14: 14-16 rapid ~1.8s visual beats (Cut #0 is ALWAYS real motion video!)
    cuts = []
    for idx, sh in enumerate(shots):
        c_out = sdir / f"cut_{idx:02d}.mp4"
        kind = sh["kind"]
        if kind == "video":
            render_v12_video_cut(media_map[sh["asset"]], float(sh.get("start", 0.0)), sub_dur, c_out, is_hook_cut=(idx == 0))
        elif kind == "sim":
            render_v12_sim_cut(sim_mp4, float(sh.get("start", 0.0)), sub_dur, c_out)
        else:
            render_v12_photo_cut(media_map[sh["asset"]], sub_dur, int(sh.get("mode", idx)), c_out, is_hook_cut=(idx == 0))
        cuts.append(c_out)

    bg_mp4 = sdir / "bg_cfr.mp4"
    cmd_cat = ["ffmpeg", "-y", "-v", "error"]
    for c in cuts:
        cmd_cat.extend(["-i", str(c)])
    fc_cat = "".join(f"[{i}:v]setsar=1,fps=30,setpts=PTS-STARTPTS[c{i}];" for i in range(len(cuts)))
    fc_cat += "".join(f"[c{i}]" for i in range(len(cuts))) + f"concat=n={len(cuts)}:v=1:a=0,setsar=1,fps=30,format=yuv420p[bg]"
    cmd_cat.extend([
        "-filter_complex", fc_cat, "-map", "[bg]", "-t", f"{dur:.3f}",
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "15360",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-an",
        str(bg_mp4),
    ])
    subprocess.run(cmd_cat, check=True)

    vig_png = sdir / "vig.png"
    cta_png = sdir / "cta.png"
    use_hook_badge = (hook_mode in ("minimal_1line_hook", "split_contrast_hook")) and bool(episode.get("hook_badge"))
    hook_png = (sdir / "hook.png") if use_hook_badge else None
    make_v12_clean_overlays(
        vig_png, cta_png, hook_png,
        cta_text=episode.get("cta_text", "SUBSCRIBE · DAILY IMPOSSIBLE MACHINES"),
        hook_badge=episode.get("hook_badge"),
        hook_mode=hook_mode,
    )

    cta_s = round(min(max(2.5, dur - 5.5), max(reveal_t + 0.6, dur * 0.58)), 2)
    cta_e = round(min(dur - 2.4, cta_s + 3.0), 2)

    ass_esc = ass_path.as_posix().replace(":", r"\:")
    fdir_esc = FONT_DIR.as_posix().replace(":", r"\:")

    inputs = ["-i", str(bg_mp4), "-loop", "1", "-i", str(vig_png), "-loop", "1", "-i", str(cta_png)]
    if hook_png:
        inputs.extend(["-loop", "1", "-i", str(hook_png)])
    audio_idx = 4 if hook_png else 3
    inputs.extend(["-i", str(master_wav)])

    chain = (
        f"[0:v][1:v]overlay=0:0:shortest=1[v1];"
        f"[v1][2:v]overlay=0:0:enable='between(t,{cta_s:.2f},{cta_e:.2f})':shortest=1[v2];"
    )
    if hook_png:
        chain += f"[v2][3:v]overlay=0:0:enable='lte(t,2.25)':shortest=1[v3];[v3]"
    else:
        chain += "[v2]"
    chain += f"ass='{ass_esc}':fontsdir='{fdir_esc}',fps=30,format=yuv420p[vout]"

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        *inputs, "-t", f"{dur:.3f}",
        "-filter_complex", chain,
        "-map", "[vout]", "-map", f"{audio_idx}:a",
        "-r", "30", "-fps_mode", "cfr", "-video_track_timescale", "15360",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "19",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
        str(final_mp4),
    ], check=True)

    for c in cuts:
        c.unlink(missing_ok=True)
    bg_mp4.unlink(missing_ok=True)
    verify_mp4_integrity(final_mp4, dur)
    print(f"[V12 READY] {final_mp4.name} | {dur:.2f}s | voice={persona_key} | hook={hook_mode}")
    return final_mp4, dur
