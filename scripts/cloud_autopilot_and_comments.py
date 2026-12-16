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
    "fake video", "terrible",
)

POSITIVE_PATTERNS = (
    "awesome", "amazing", "cool", "love", "insane", "crazy", "wild", "wow",
    "great", "thanks", "thank you", "interesting", "mind blown", "fascinating",
    "never knew", "didn't know", "didnt know", "respect", "incredible", "genius",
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


def generate_natural_reply_and_idea(video_title: str, viewer_handle: str, comment_text: str) -> tuple[str, str]:
    """
    Uses GitHub Models (`GITHUB_TOKEN`) with strict negative/troll protection:
    - Never outputs tone-deaf generic praise on negative, hostile, or sarcastic comments!
    - Returns ("", "") to skip replying when silence is smarter than a robotic fallback.
    """
    neg = is_negative_or_troll(comment_text)
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_token:
        prompt = (
            f"You run the engineering YouTube channel 'Scale & Ruin'. Video: '{video_title}'. "
            f"Viewer {viewer_handle} commented: '{comment_text}'.\n"
            "Rules:\n"
            "- If the comment is hostile, calling the video 'AI slop', saying 'don't recommend', or pure trolling/sarcasm, "
            "set should_reply=false (unless it has specific polite technical feedback worth a brief humble 6-10 word acknowledgment).\n"
            "- Otherwise write a natural, grounded, witty or insightful 6-14 word human reply referencing the ACTUAL comment (no generic 'Appreciate you watching', no hashtags, no corporate tone).\n"
            "Return strict JSON: {\"should_reply\": true/false, \"reply\": \"...\", \"topic_request\": \"<empty OR concise engineering topic requested by viewer>\"}"
        )
        for model_id in ("openai/gpt-4o-mini", "gpt-4o-mini"):
            try:
                body = json.dumps({
                    "model": model_id,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.55,
                    "max_tokens": 160,
                    "response_format": {"type": "json_object"},
                }).encode("utf-8")
                req = urllib.request.Request(
                    "https://models.github.ai/inference/chat/completions",
                    data=body,
                    headers={
                        "Authorization": f"Bearer {gh_token}",
                        "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28",
                        "Content-Type": "application/json",
                        "User-Agent": "ScaleAndRuinBot/12.2",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=20) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                msg = resp["choices"][0]["message"]
                raw = (msg.get("content") or "").strip()
                s_idx, e_idx = raw.find("{"), raw.rfind("}")
                if s_idx == -1 or e_idx <= s_idx:
                    raise ValueError(f"Non-JSON content ({raw[:80]!r})")
                parsed = json.loads(raw[s_idx : e_idx + 1])
                if not parsed.get("should_reply", True):
                    return "", ""
                rep = str(parsed.get("reply", "")).strip()
                idea = str(parsed.get("topic_request", "")).strip()
                if 3 <= len(rep.split()) <= 24:
                    return rep, idea
            except Exception as e:
                print(f"[AI MODEL WARN] {model_id}: {e}")
                continue

    # Safe zero-API fallback: NEVER post generic praise on negative, sarcastic, or ambiguous comments!
    if neg:
        return "", ""
    cl = comment_text.lower()
    if any(k in cl for k in ("please do", "can you cover", "make a video on", "what about", "next do", "explain how")):
        return "Great suggestion—adding that machine to our upcoming breakdown list!", comment_text[:140]
    if any(k in cl for k in POSITIVE_PATTERNS):
        return "Glad you enjoyed it—the real physics behind these machines gets wild fast!", ""
    # Ambiguous/sarcastic comment without live LLM -> stay silent instead of looking robotic!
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
