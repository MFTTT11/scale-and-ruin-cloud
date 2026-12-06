"""
Scale & Ruin Cloud — 24/7 Autopilot, Spam Shield & Smart Comment Responder (`cloud_autopilot_and_comments.py`)
Runs every 3 hours on GitHub Actions ($0, PC can be OFF):
1. Logs live channel growth to `GROWTH_LOG.md` & checks YPP milestones (`YPP_UNLOCKED.json`).
2. Posts curated engagement first-comments (`FIRST_COMMENTS.json`) as soon as scheduled Shorts go public.
3. Permanently filters spam/agency pitch bots (`IGNORED_COMMENTS.json`) and replies naturally (6-14 words)
   to real human viewers via GitHub Models (`GITHUB_TOKEN` free `gpt-4o-mini`) with zero-key fallback,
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


def generate_natural_reply_and_idea(video_title: str, viewer_handle: str, comment_text: str) -> tuple[str, str]:
    """Uses GitHub Models (`GITHUB_TOKEN`) if available, with clean human fallback ($0!)."""
    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if gh_token:
        prompt = (
            f"You run the engineering YouTube channel 'Scale & Ruin'. Video: '{video_title}'. "
            f"Viewer {viewer_handle} commented: '{comment_text}'.\n"
            "Return strict JSON: {\"reply\": \"<natural, witty or insightful 6-14 word human reply, no hashtags, no corporate tone>\", "
            "\"topic_request\": \"<empty string OR concise engineering machine topic if viewer asked to cover something>\"}"
        )
        for endpoint in (
            "https://models.github.ai/inference/chat/completions",
            "https://models.inference.ai.azure.com/chat/completions",
        ):
            try:
                body = json.dumps({
                    "model": "openai/gpt-4o-mini" if "github.ai" in endpoint else "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.6,
                    "max_tokens": 120,
                    "response_format": {"type": "json_object"},
                }).encode("utf-8")
                req = urllib.request.Request(
                    endpoint,
                    data=body,
                    headers={
                        "Authorization": f"Bearer {gh_token}",
                        "Content-Type": "application/json",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=20) as r:
                    resp = json.loads(r.read().decode("utf-8"))
                raw = resp["choices"][0]["message"]["content"]
                parsed = json.loads(raw)
                rep = str(parsed.get("reply", "")).strip()
                idea = str(parsed.get("topic_request", "")).strip()
                if 3 <= len(rep.split()) <= 24:
                    return rep, idea
            except Exception:
                continue

    # Clean zero-API natural human fallback
    cl = comment_text.lower()
    idea = ""
    if any(k in cl for k in ("please do", "can you cover", "make a video on", "what about", "next do", "explain how")):
        idea = comment_text[:140]
        return "Love that idea—adding it straight to our engineering breakdown list!", idea
    if "?" in comment_text:
        return "Great catch—the safety margins engineers build around that are wild.", ""
    return "Appreciate you watching—wild what extreme physics forces engineers to invent!", ""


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

    # Scan viewer comments & reply naturally (filtering spam!)
    ignored = set(_load_json(IGNORED_FILE, []))
    viewer_queue = _load_json(VIEWER_QUEUE_FILE, [])
    replied = 0

    ct = yt.commentThreads().list(
        part="snippet,replies",
        allThreadsRelatedToChannelId=ch_id,
        maxResults=50,
        order="time",
    ).execute()

    for item in ct.get("items", []):
        tid = item["id"]
        if tid in ignored:
            continue
        top = item["snippet"]["topLevelComment"]["snippet"]
        vid = item["snippet"].get("videoId", "")
        author_ch = top.get("authorChannelId", {}).get("value", "")
        replies = item.get("replies", {}).get("comments", [])

        target_text = None
        target_author = None
        if author_ch and author_ch != ch_id:
            our_replied = any(r["snippet"].get("authorChannelId", {}).get("value") == ch_id for r in replies)
            if not our_replied:
                target_text = top.get("textOriginal", "")
                target_author = top.get("authorDisplayName", "")
        elif replies:
            last_r = replies[-1]["snippet"]
            if last_r.get("authorChannelId", {}).get("value", "") not in ("", ch_id):
                rid = replies[-1]["id"]
                if rid not in ignored:
                    target_text = last_r.get("textOriginal", "")
                    target_author = last_r.get("authorDisplayName", "")
                    tid = item["id"]

        if not target_text:
            continue

        if is_spam_comment(target_text):
            ignored.add(tid)
            print(f"[SPAM BLOCKED] {target_author}: {target_text[:60]}")
            continue

        reply_txt, idea_txt = generate_natural_reply_and_idea(vtitle_map.get(vid, "Impossible Engineering"), target_author, target_text)
        try:
            yt.comments().insert(
                part="snippet",
                body={"snippet": {"parentId": item["id"], "textOriginal": reply_txt}},
            ).execute()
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
