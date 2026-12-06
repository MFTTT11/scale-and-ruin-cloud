"""
Scale & Ruin Cloud — Autonomous Topic Replenisher (`cloud_topic_generator.py`)
When `V12_CONTENT_BANK.json` drops below 3 unproduced episodes, uses GitHub Models (`GITHUB_TOKEN`, $0)
+ live Wikimedia Commons API HD asset verification to autonomously write & validate new V12 episodes
in whichever `sub_niche` currently leads in `CLOUD_EVOLUTION_STATE.json`!
"""
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

CLOUD_ROOT = Path(__file__).resolve().parent.parent
BANK_FILE = CLOUD_ROOT / "V12_CONTENT_BANK.json"
HEADERS = {"User-Agent": "ScaleAndRuinEngine/12.0 (https://www.youtube.com/@ScaleAndRuin)"}


def search_verified_wikimedia(query: str, filetype: str = "video", limit: int = 6) -> list:
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"{query} filetype:{filetype}", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime", "iiurlwidth": 1600,
    })
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    out = []
    for p in data.get("query", {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        w, h = ii.get("width") or 0, ii.get("height") or 0
        furl = ii.get("url") if filetype == "video" else (ii.get("thumburl") or ii.get("url"))
        if not furl:
            continue
        path_l = urllib.parse.urlparse(furl).path.lower()
        if filetype == "video" and w >= 640 and path_l.endswith((".webm", ".ogv", ".mp4")):
            out.append({"url": furl, "w": w, "h": h, "title": p.get("title", "")})
        elif filetype == "bitmap" and w >= 1000 and path_l.endswith((".jpg", ".jpeg", ".png")):
            out.append({"url": furl, "w": w, "h": h, "title": p.get("title", "")})
    return out


def replenish_if_low(preferred_niche: str = "supersonic_aerospace"):
    bank = json.loads(BANK_FILE.read_text(encoding="utf-8")) if BANK_FILE.exists() else []
    unproduced = [ep for ep in bank if not ep.get("produced_video_id")]
    if len(unproduced) >= 3:
        return

    gh_token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not gh_token:
        print("[REPLENISHER] <3 items left, but no GITHUB_TOKEN set; skipping cloud generation.")
        return

    existing_titles = [ep["title"] for ep in bank[-20:]]
    prompt = (
        f"You are the Lead Viral Shorts Writer for 'Scale & Ruin' (@ScaleAndRuin). Winning sub-niche: {preferred_niche}.\n"
        f"Already covered (DO NOT REPEAT): {existing_titles}\n"
        "Generate 2 brand-new 36-42 second (~95-110 words) high-retention engineering Shorts in strict JSON:\n"
        "{\"episodes\": [{\n"
        "  \"slug\": \"v12_auto_<short_slug>\",\n"
        "  \"sub_niche\": \"" + preferred_niche + "\",\n"
        "  \"title\": \"<curiosity gap title <= 68 chars ending with #shorts, NO < or > symbols>\",\n"
        "  \"hook_badge\": \"<3-4 word uppercase shock phrase>\",\n"
        "  \"script\": \"<95-110 words: instant 5-word life-or-death shock opener -> 'Most people think X. Wrong.' -> vivid physics mechanism -> cliffhanger bridge ending with 'which is the exact reason'>\",\n"
        "  \"reveal_keyword\": \"<single lowercase climax word from script>\",\n"
        "  \"power_words\": [\"<8 uppercase impact words>\"],\n"
        "  \"video_search_query\": \"<2-3 word Wikimedia Commons search for real action video, e.g. 'fighter jet afterburner'>\",\n"
        "  \"photo_queries\": [\"<query 1>\", \"<query 2>\", \"<query 3>\"],\n"
        "  \"first_comment\": \"<natural 18-28 word debate-sparking comment>\",\n"
        "  \"description_summary\": \"<2-sentence factual AEO summary + 3 bullet facts>\",\n"
        "  \"tags\": [\"<12 specific engineering SEO tags>\"],\n"
        "  \"physics_sim\": {\"type\": \"pressure_cutaway\", \"accent\": \"cyan\", \"tag\": \"EXTREME PHYSICS\", \"title_before\": \"<28 char danger>\", \"title_after\": \"<28 char solution>\", \"metric_label\": \"PEAK LOAD\", \"start_val\": 100, \"end_val\": 5000, \"unit\": \"PSI\", \"core_label\": \"HULL\", \"footer\": \"<36 char takeaway>\"}\n"
        "}]}"
    )

    parsed = None
    for endpoint in ("https://models.github.ai/inference/chat/completions", "https://models.inference.ai.azure.com/chat/completions"):
        try:
            body = json.dumps({
                "model": "openai/gpt-4o-mini" if "github.ai" in endpoint else "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
                "max_tokens": 1600,
                "response_format": {"type": "json_object"},
            }).encode("utf-8")
            req = urllib.request.Request(
                endpoint, data=body,
                headers={"Authorization": f"Bearer {gh_token}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=35) as r:
                resp = json.loads(r.read().decode("utf-8"))
            parsed = json.loads(resp["choices"][0]["message"]["content"])
            break
        except Exception as e:
            print(f"[REPLENISHER WARN] {endpoint}: {e}")

    if not parsed or not parsed.get("episodes"):
        return

    added = 0
    for cand in parsed["episodes"]:
        slug = re.sub(r"[^a-z0-9_]+", "_", cand["slug"].lower())
        vids = search_verified_wikimedia(cand["video_search_query"], "video", 6)
        photos = []
        for pq in cand.get("photo_queries", [])[:3]:
            found = search_verified_wikimedia(pq, "bitmap", 4)
            if found:
                photos.append(found[0])
        if not vids or len(photos) < 2:
            continue

        media_assets = [{"id": "vid0", "url": vids[0]["url"], "filename": f"{slug}_v0.webm"}]
        for idx, ph in enumerate(photos):
            ext = ".png" if urllib.parse.urlparse(ph["url"]).path.lower().endswith(".png") else ".jpg"
            media_assets.append({"id": f"ph{idx}", "url": ph["url"], "filename": f"{slug}_p{idx}{ext}"})

        shots = [
            {"kind": "video", "asset": "vid0", "start": 2.0},
            {"kind": "photo", "asset": "ph0", "mode": 0},
            {"kind": "video", "asset": "vid0", "start": 6.5},
            {"kind": "sim", "start": 0.0},
            {"kind": "photo", "asset": "ph1", "mode": 1},
            {"kind": "sim", "start": 2.8},
            {"kind": "photo", "asset": f"ph{min(2, len(photos)-1)}", "mode": 2},
            {"kind": "video", "asset": "vid0", "start": 3.5},
        ]

        title = cand["title"].replace("<", "").replace(">", "").strip()
        if "#shorts" not in title.lower():
            title = f"{title[:88]} #shorts"

        desc = (
            f"{cand['description_summary']}\n\n"
            "Media Credits: Wikimedia Commons (Public Domain / CC BY-SA) + Scale & Ruin 30fps Physics Engine.\n"
            "Watch The Global Chokepoints Series: https://www.youtube.com/playlist?list=PLIklhA7hst_c\n"
            "Subscribe to Scale & Ruin: https://www.youtube.com/@ScaleAndRuin?sub_confirmation=1\n\n"
            "#Engineering #ImpossibleMachines #Aerospace #Physics #Shorts"
        ).replace("<", "").replace(">", "")

        bank.append({
            "slug": slug,
            "sub_niche": cand.get("sub_niche", preferred_niche),
            "title": title,
            "hook_badge": cand.get("hook_badge", "IMPOSSIBLE PHYSICS"),
            "cta_text": "FOLLOW FOR DAILY IMPOSSIBLE MACHINES",
            "script": cand["script"],
            "reveal_keyword": cand.get("reveal_keyword", "wrong"),
            "power_words": cand.get("power_words", ["WRONG", "EXPLODES", "IMPOSSIBLE"]),
            "media_assets": media_assets,
            "physics_sim": cand["physics_sim"],
            "shots": shots,
            "description": desc,
            "tags": cand.get("tags", ["engineering", "impossible machines", "shorts"]),
            "first_comment": cand.get("first_comment", "Which extreme machine should we break down next?"),
            "playlist_id": "PLIklhA7hst_c",
            "produced_video_id": "",
        })
        added += 1

    if added:
        BANK_FILE.write_text(json.dumps(bank, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[REPLENISHER] Added {added} verified cloud V12 episodes to bank!")
