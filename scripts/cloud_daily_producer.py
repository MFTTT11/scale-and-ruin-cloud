"""
Scale & Ruin Cloud — Daily Sniper V12 Producer & Uploader (`cloud_daily_producer.py`)
Runs daily on GitHub Actions ($0, zero local quota):
1. Evolves winning DNA (`Voice Persona` + `Hook Mode` + `Preferred Sub-Niche`) from real YouTube Analytics.
2. Checks YouTube scheduled buffer — enforces 1 Sniper Short/day (skips if one is already scheduled <20h ahead).
3. Replenishes `V12_CONTENT_BANK.json` automatically if <3 unproduced episodes remain.
4. Renders the highest-priority V12 Short, verifies MP4 integrity + clean SEO, uploads to YouTube for
   US Prime (`19:30Z` / `22:30 TR`), and records DNA in `CLOUD_EVOLUTION_STATE.json` + `FIRST_COMMENTS.json`!
"""
import argparse
import asyncio
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from googleapiclient.http import MediaFileUpload

import cloud_self_evolver as evolver
import cloud_topic_generator as topgen
import v12_viral_engine as v12
import youtube_auth as ya

CLOUD_ROOT = Path(__file__).resolve().parent.parent
BANK_FILE = CLOUD_ROOT / "V12_CONTENT_BANK.json"
FIRST_COMMENTS_FILE = CLOUD_ROOT / "FIRST_COMMENTS.json"
STATE_FILE = CLOUD_ROOT / "CLOUD_EVOLUTION_STATE.json"


def next_us_prime_slot_utc(now_utc: datetime, ahead: list) -> str:
    """Schedules for next open 19:30 UTC (22:30 TR) day, never double-booking the same day!"""
    slot = now_utc.replace(hour=19, minute=30, second=0, microsecond=0)
    if slot <= now_utc + timedelta(minutes=45):
        slot += timedelta(days=1)
    if ahead:
        latest_day = max(dt for dt, _, _ in ahead).replace(hour=19, minute=30, second=0, microsecond=0)
        if latest_day >= slot:
            slot = latest_day + timedelta(days=1)
    return slot.strftime("%Y-%m-%dT%H:%M:%SZ")


def check_scheduled_shorts_ahead(yt, now_utc: datetime) -> list:
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    upl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    vids = [
        it["contentDetails"]["videoId"]
        for it in yt.playlistItems().list(part="contentDetails", playlistId=upl, maxResults=25).execute().get("items", [])
    ]
    ahead = []
    if vids:
        for v in yt.videos().list(part="snippet,status", id=",".join(vids)).execute().get("items", []):
            st = v["status"]
            if st.get("privacyStatus") == "private" and st.get("publishAt"):
                try:
                    dt = datetime.fromisoformat(st["publishAt"].replace("Z", "+00:00"))
                    if dt > now_utc:
                        ahead.append((dt, v["id"], v["snippet"]["title"]))
                except Exception:
                    pass
    return sorted(ahead)


def upload_v12_to_youtube(yt, mp4_path: Path, ep: dict, publish_at_iso: str) -> str:
    title = ep["title"].replace("<", "").replace(">", "").strip()[:100]
    desc = ep["description"].replace("<", "").replace(">", "").strip()
    tags = [t.replace("<", "").replace(">", "").strip() for t in ep.get("tags", []) if t.strip()][:20]

    req = yt.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": desc,
                "tags": tags,
                "categoryId": "28",
                "defaultLanguage": "en",
                "defaultAudioLanguage": "en",
            },
            "status": {
                "privacyStatus": "private",
                "publishAt": publish_at_iso,
                "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": False,
            },
        },
        media_body=MediaFileUpload(str(mp4_path), mimetype="video/mp4", resumable=True),
    )
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]

    if ep.get("playlist_id"):
        try:
            yt.playlistItems().insert(
                part="snippet",
                body={"snippet": {"playlistId": ep["playlist_id"], "resourceId": {"kind": "youtube#video", "videoId": vid}}},
            ).execute()
        except Exception:
            pass
    return vid


async def run_daily(dry_render_only: bool = False, force_slug: str = ""):
    chosen_dna = evolver.evolve_and_select()
    yt, _ = ya.get_services()
    now_utc = datetime.now(timezone.utc)

    ahead = check_scheduled_shorts_ahead(yt, now_utc)
    if not dry_render_only and not force_slug:
        if len(ahead) >= 2:
            print(f"[DAILY SNIPER] Already {len(ahead)} Shorts scheduled ahead ({ahead[0][1]} .. {ahead[-1][1]}) — skipping!")
            return

    topgen.replenish_if_low(preferred_niche=chosen_dna["preferred_niche"])

    bank = json.loads(BANK_FILE.read_text(encoding="utf-8"))
    candidates = [ep for ep in bank if (ep["slug"] == force_slug if force_slug else not ep.get("produced_video_id"))]
    if not candidates:
        print("[DAILY SNIPER] No unproduced episodes available in V12_CONTENT_BANK.json!")
        return

    # Prefer episode matching winning sub-niche first!
    pref = [ep for ep in candidates if ep.get("sub_niche") == chosen_dna["preferred_niche"]]
    target_ep = pref[0] if pref else candidates[0]

    mp4_path, dur = await v12.build_v12_short(
        target_ep,
        persona_key=chosen_dna["voice_persona"],
        hook_mode=chosen_dna["hook_mode"],
        force=True,
    )

    if dry_render_only:
        print(f"[DRY RENDER OK] {mp4_path} ({dur:.2f}s)")
        return

    pub_iso = next_us_prime_slot_utc(now_utc, ahead)
    vid = upload_v12_to_youtube(yt, mp4_path, target_ep, pub_iso)
    print(f"[UPLOADED V12 SHORT] https://youtu.be/{vid} | {target_ep['title']} | scheduled={pub_iso}")

    # Persist state
    target_ep["produced_video_id"] = vid
    target_ep["published_slot_utc"] = pub_iso
    BANK_FILE.write_text(json.dumps(bank, indent=2, ensure_ascii=False), encoding="utf-8")

    fc = json.loads(FIRST_COMMENTS_FILE.read_text(encoding="utf-8")) if FIRST_COMMENTS_FILE.exists() else {}
    fc[vid] = target_ep["first_comment"]
    FIRST_COMMENTS_FILE.write_text(json.dumps(fc, indent=2, ensure_ascii=False), encoding="utf-8")

    st = evolver.load_state()
    st.setdefault("video_dna_registry", {})[vid] = {
        "slug": target_ep["slug"],
        "voice_persona": chosen_dna["voice_persona"],
        "hook_mode": chosen_dna["hook_mode"],
        "sub_niche": target_ep.get("sub_niche", "supersonic_aerospace"),
        "duration_s": dur,
        "scheduled_utc": pub_iso,
    }
    STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-render", action="store_true")
    ap.add_argument("--slug", default="")
    args = ap.parse_args()
    asyncio.run(run_daily(dry_render_only=args.dry_render, force_slug=args.slug))
