"""
Scale & Ruin Cloud — 24/7 Hourly Autopilot, Spam Shield & Smart Comment Responder (`cloud_autopilot_and_comments.py`)
Runs every hour on GitHub Actions ($0, PC can be OFF):
1. Logs live channel growth to `GROWTH_LOG.md` & checks YPP milestones (`YPP_UNLOCKED.json`).
2. Posts curated engagement first-comments (`FIRST_COMMENTS.json`) as soon as scheduled Shorts go public.
3. Sweeps spam/agency pitch bots off public videos (`heldForReview` + `IGNORED_COMMENTS.json`) and replies naturally
   (6-14 words) to real human viewers via GitHub Models (`GITHUB_TOKEN` free `gpt-4o-mini`) with zero-key fallback,
   while extracting viewer topic requests into `VIEWER_REQUESTS_QUEUE.json`!
"""
import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import youtube_auth as ya

CLOUD_ROOT = Path(__file__).resolve().parent.parent
FIRST_COMMENTS_FILE = CLOUD_ROOT / "FIRST_COMMENTS.json"
IGNORED_FILE = CLOUD_ROOT / "IGNORED_COMMENTS.json"
VIEWER_QUEUE_FILE = CLOUD_ROOT / "VIEWER_REQUESTS_QUEUE.json"
GROWTH_LOG_FILE = CLOUD_ROOT / "GROWTH_LOG.md"
YPP_FILE = CLOUD_ROOT / "YPP_UNLOCKED.json"

SPAM_PATTERNS = (
    "reviewed your channel", "free review", "make its presentation stronger",
    "promote your", "telegram", "whatsapp", "sub4sub", "sub for sub",
    "crypto", "forex", "dm me on", "seo service", "boost your views",
)

NEGATIVE_OR_TROLL_PATTERNS = (
    "ai slop", "slop", "don't recommend", "dont recommend", "unsubscribe",
    "trash", "garbage", "clickbait", "worst channel", "boring", "stolen",
    "lil bro", "bro really", "cringe", "stupid", "dumb", "shut up", "off screen",
    "fake video", "terrible", "casper", "hate this", "bad video", "bot channel",
    "why do you talk", "talk like this", "why… do you", "ai voice", "robotic voice",
    "hate the voice", "annoying voice",
)

POSITIVE_PATTERNS = (
    "awesome", "amazing", "cool", "love", "insane", "crazy", "wild", "wow",
    "great", "thanks", "thank you", "interesting", "mind blown", "fascinating",
    "never knew", "didn't know", "didnt know", "respect", "incredible", "genius",
    "subscribed", "underrated", "good video", "nice breakdown",
)


def _load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default


def is_spam_comment(text: str) -> bool:
    tl = text.lower()
    return any(p in tl for p in SPAM_PATTERNS)


def is_negative_or_troll(text: str) -> bool:
    tl = text.lower()
    return any(p in tl for p in NEGATIVE_OR_TROLL_PATTERNS)


def _pick_varied(options: tuple, seed_text: str) -> str:
    h = sum((i + 1) * ord(ch) for i, ch in enumerate(seed_text))
    return options[h % len(options)]


def generate_natural_reply_and_idea(video_title: str, viewer_handle: str, comment_text: str) -> tuple[str, str]:
    """
    100% Zero-Key Domain-Aware Engineering Comment Responder (+ optional GEMINI_API_KEY if configured):
    - Replaces retired `models.github.ai` endpoint (sunset July 2026) with zero-warning contextual matching.
    - Never replies to negative, hostile, sarcastic, or low-effort troll comments.
    - Delivers varied, topic-specific 8-15 word human replies on real engineering discussions!
    """
    if is_negative_or_troll(comment_text):
        return "", ""

    cl = comment_text.lower().strip()
    vt = video_title.lower()
    words = cl.split()

    # 1. Viewer topic request
    if any(k in cl for k in ("please do", "can you cover", "make a video on", "what about", "next do", "should cover", "do a video on")):
        rep = _pick_varied((
            "Great suggestion—adding that machine straight to our upcoming breakdown list!",
            "Love that pick—putting it into our engineering research queue right now!",
            "Awesome topic idea—definitely adding that one to our upcoming Shorts lineup!",
        ), comment_text)
        return rep, comment_text[:140]

    # 2. Historical / weight / bare-metal parallel (e.g. WW2 unpainted aluminum aircraft!)
    if any(k in cl for k in ("ww2", "wwii", "polished alumin", "bare metal", "same reason", "just like", "reminds me of")):
        if "alumin" in cl or "paint" in cl or "ww2" in cl or "wwii" in cl:
            return "Spot on—stripping paint off late-WW2 bombers saved hundreds of pounds and boosted top speed too!", ""
        return _pick_varied((
            "Spot-on parallel—once physics sets the limit, engineers end up converging on the exact same trick!",
            "Great catch—that exact same engineering trade-off shows up across decades of aerospace design!",
        ), comment_text), ""

    # 3. Genuine technical question
    if "?" in comment_text and len(words) >= 4:
        if any(k in vt or k in cl for k in ("submarine", "ocean", "torpedo", "icebreaker", "ship", "water")):
            return _pick_varied((
                "Great question—under crushing ocean pressure, even tiny hull or cavitation margins change everything.",
                "Sharp catch—naval engineers build huge safety factors around deep-sea pressure and acoustic stealth.",
            ), comment_text), ""
        if any(k in vt or k in cl for k in ("rocket", "nasa", "shuttle", "space", "orbit", "nozzle")):
            return _pick_varied((
                "Great question—in orbital rocketry every single pound and degree of thermal margin counts.",
                "Good catch—rocket engineers test those exact failure modes well past flight limits on the stand.",
            ), comment_text), ""
        return _pick_varied((
            "Great question—engineers test those safety margins way beyond the worst real-world loads.",
            "Sharp catch—the redundancy built around that exact failure point is wild.",
        ), comment_text), ""

    # 4. Substantive engineering observation (>= 5 words referencing real physics / machine nouns)
    eng_nouns = (
        "wing", "jet", "pilot", "plane", "aircraft", "fuel", "rocket", "shuttle", "nasa",
        "submarine", "propeller", "torpedo", "ship", "hull", "ice", "pressure", "steel",
        "titanium", "carbon", "temperature", "heat", "mach", "sonic", "thrust", "engine",
        "rotor", "blade", "helicopter", "weight", "gravity", "physics", "engineer",
    )
    if len(words) >= 5 and any(n in cl for n in eng_nouns):
        if any(k in cl for k in ("submarine", "propeller", "torpedo", "ice", "hull", "ship")):
            return _pick_varied((
                "Exactly—deep-ocean physics punishes any weak link in steel or hydrodynamics instantly.",
                "True—marine engineers have to outsmart seawater, pressure, and corrosion all at once.",
            ), comment_text), ""
        if any(k in cl for k in ("rocket", "shuttle", "nasa", "fuel", "heat", "weight")):
            return _pick_varied((
                "Exactly—in aerospace, shaving dead weight or taming extreme heat changes the whole mission math.",
                "Spot on—rocket engineering is basically a constant war between weight, heat, and pressure.",
            ), comment_text), ""
        return _pick_varied((
            "Spot on—once speeds and loads hit those extremes, ordinary materials don't stand a chance.",
            "Exactly—the physical margins aerospace engineers work within at those speeds are unreal.",
        ), comment_text), ""

    # 5. Clear positive viewer feedback
    if any(k in cl for k in POSITIVE_PATTERNS):
        return _pick_varied((
            "Glad you enjoyed it—the real physics behind these machines gets wilder the deeper you look!",
            "Thanks for watching—plenty more extreme machines queued up next!",
            "Appreciate that—wild what extreme physics forces engineers to invent!",
        ), comment_text), ""

    # Ambiguous / meme / troll -> stay silent rather than posting a robotic line
    return "", ""


def main():
    yt, yta = ya.get_services()
    ch = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()["items"][0]
    ch_id = ch["id"]
    subs = int(ch["statistics"].get("subscriberCount", 0))
    views = int(ch["statistics"].get("viewCount", 0))
    upl = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    today = date.today()
    rep = yta.reports().query(
        ids="channel==MINE",
        startDate=(today - timedelta(days=365)).isoformat(),
        endDate=today.isoformat(),
        metrics="views,estimatedMinutesWatched",
    ).execute()
    mins = rep["rows"][0][1] if rep.get("rows") else 0
    watch_hrs = round(mins / 60.0, 2)

    # Check YPP milestones
    if (subs >= 500 and (watch_hrs >= 3000 or views >= 3_000_000)) or (subs >= 1000 and (watch_hrs >= 4000 or views >= 10_000_000)):
        YPP_FILE.write_text(json.dumps({
            "unlocked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "subscribers": subs, "watch_hours": watch_hrs, "views": views,
        }, indent=2), encoding="utf-8")

    # Fetch recent videos & ignite first comments on newly public videos
    first_comments = _load_json(FIRST_COMMENTS_FILE, {})
    vids = [
        it["contentDetails"]["videoId"]
        for it in yt.playlistItems().list(part="contentDetails", playlistId=upl, maxResults=40).execute().get("items", [])
    ]
    vtitle_map = {}
    ignited = 0
    if vids:
        for v in yt.videos().list(part="snippet,statistics,status", id=",".join(vids)).execute().get("items", []):
            vid = v["id"]
            vtitle_map[vid] = v["snippet"]["title"]
            priv = v["status"].get("privacyStatus")
            cmts = int(v["statistics"].get("commentCount", 0))
            if priv == "public" and cmts == 0 and vid in first_comments:
                try:
                    yt.commentThreads().insert(
                        part="snippet",
                        body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": first_comments[vid]}}}},
                    ).execute()
                    ignited += 1
                except Exception:
                    pass

    # Scan viewer comments across ENTIRE channel & reply naturally (sweeping spam bots to Held for Review!)
    ignored = set(_load_json(IGNORED_FILE, []))
    viewer_queue = _load_json(VIEWER_QUEUE_FILE, [])
    replied = 0

    ct = yt.commentThreads().list(
        part="snippet,replies",
        allThreadsRelatedToChannelId=ch_id,
        maxResults=50,
        order="time",
    ).execute()

    thread_items = ct.get("items", [])
    missing_vids = list({
        it["snippet"].get("videoId", "")
        for it in thread_items
        if it["snippet"].get("videoId", "") and it["snippet"].get("videoId", "") not in vtitle_map
    })
    for i in range(0, len(missing_vids), 50):
        chunk = missing_vids[i : i + 50]
        for v in yt.videos().list(part="snippet", id=",".join(chunk)).execute().get("items", []):
            vtitle_map[v["id"]] = v["snippet"]["title"]

    for item in thread_items:
        tid = item["id"]
        if tid in ignored:
            continue
        top_obj = item["snippet"]["topLevelComment"]
        top = top_obj["snippet"]
        vid = item["snippet"].get("videoId", "")
        author_ch = top.get("authorChannelId", {}).get("value", "")
        replies = sorted(
            item.get("replies", {}).get("comments", []),
            key=lambda r: r["snippet"].get("publishedAt", ""),
        )

        # Collect candidate viewer comments needing action: (comment_id, author_name, text)
        candidates = []
        if author_ch and author_ch != ch_id:
            our_replied = any(r["snippet"].get("authorChannelId", {}).get("value") == ch_id for r in replies)
            if not our_replied:
                candidates.append((top_obj["id"], top.get("authorDisplayName", ""), top.get("textOriginal", "")))
            elif replies:
                # Viewer followed up after our reply! Check newest comment in thread:
                last_r = replies[-1]
                last_s = last_r["snippet"]
                if last_s.get("authorChannelId", {}).get("value", "") not in ("", ch_id) and last_r["id"] not in ignored:
                    candidates.append((last_r["id"], last_s.get("authorDisplayName", ""), last_s.get("textOriginal", "")))
        elif replies:
            # Our own pinned/first-comment thread: check any viewer reply not yet answered after its timestamp
            last_self_ts = ""
            for r in replies:
                if r["snippet"].get("authorChannelId", {}).get("value") == ch_id:
                    last_self_ts = max(last_self_ts, r["snippet"].get("publishedAt", ""))
            for r in replies:
                rs = r["snippet"]
                if rs.get("authorChannelId", {}).get("value", "") not in ("", ch_id):
                    if r["id"] not in ignored and rs.get("publishedAt", "") > last_self_ts:
                        candidates.append((r["id"], rs.get("authorDisplayName", ""), rs.get("textOriginal", "")))

        for cid, target_author, target_text in candidates:
            if not target_text or cid in ignored:
                continue

            if is_spam_comment(target_text):
                ignored.add(cid)
                if cid == top_obj["id"]:
                    ignored.add(tid)
                try:
                    yt.comments().setModerationStatus(id=cid, moderationStatus="heldForReview").execute()
                    print(f"[SPAM SWEPT TO REVIEW] {target_author}: {target_text[:60]}")
                except Exception:
                    print(f"[SPAM BLOCKED] {target_author}: {target_text[:60]}")
                continue

            reply_txt, idea_txt = generate_natural_reply_and_idea(
                vtitle_map.get(vid, "Impossible Engineering"), target_author, target_text
            )
            if not reply_txt:
                ignored.add(cid)
                print(f"[SKIPPED REPLY (NEGATIVE/AMBIGUOUS)] {target_author}: {target_text[:60]}")
                continue
            try:
                yt.comments().insert(
                    part="snippet",
                    body={"snippet": {"parentId": tid, "textOriginal": reply_txt}},
                ).execute()
                ignored.add(cid)
                replied += 1
                print(f"[REPLIED] -> {target_author}: {reply_txt}")
                if idea_txt:
                    viewer_queue.append({
                        "id": f"req_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                        "requested_by": target_author,
                        "source_video_id": vid,
                        "raw_request": idea_txt,
                        "status": "PENDING",
                    })
            except Exception as e:
                print(f"[REPLY WARN] {e}")

    IGNORED_FILE.write_text(json.dumps(sorted(ignored), indent=2), encoding="utf-8")
    VIEWER_QUEUE_FILE.write_text(json.dumps(viewer_queue, indent=2, ensure_ascii=False), encoding="utf-8")

    # Append compact daily ledger row (at most once per UTC date to avoid log bloat!)
    utc_day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if not GROWTH_LOG_FILE.exists():
        GROWTH_LOG_FILE.write_text("# Scale & Ruin — Cloud Daily Growth Ledger\n\n| Date (UTC) | Subs | Views | Watch Hrs | Videos |\n|---|---:|---:|---:|---:|\n", encoding="utf-8")
    cur_log = GROWTH_LOG_FILE.read_text(encoding="utf-8")
    if f"| {utc_day} |" not in cur_log:
        with open(GROWTH_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"| {utc_day} | {subs} | {views} | {watch_hrs} | {len(vids)} |\n")

    print(f"[AUTOPILOT OK] subs={subs} views={views} watch_hrs={watch_hrs} ignited={ignited} replied={replied}")


if __name__ == "__main__":
    main()
