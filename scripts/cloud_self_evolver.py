"""
Scale & Ruin Cloud — Closed-Loop Multi-Armed Bandit Self-Evolver (`cloud_self_evolver.py`)
Runs before every daily cloud production:
1. Queries real YouTube Analytics (`views`, `engagedViews`, `STAY%`, `AVP%`, `subscribersGained`, `likes`).
2. Scores every video's `ViralIndex = (STAY_PCT * 1.5) + (min(AVP_PCT, 130) * 0.8) + (SUBS_PER_1K * 30) + (LIKE_PCT * 8)`.
3. Updates `CLOUD_EVOLUTION_STATE.json` & `EVOLUTION_SCOREBOARD.md` so the channel continuously evolves
   its Voice Persona, Hook Style, Duration Target, and Sub-Niche weights toward 75%+ STAY% and 100K+ breakouts!
"""
import json
import math
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import youtube_auth as ya

CLOUD_ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = CLOUD_ROOT / "CLOUD_EVOLUTION_STATE.json"
SCOREBOARD_MD = CLOUD_ROOT / "EVOLUTION_SCOREBOARD.md"

DEFAULT_STATE = {
    "updated_utc": "",
    "channel_summary": {},
    "dna_arms": {
        "voice_persona": {
            "andrew_warm": {"trials": 3, "avg_viral_index": 215.0},
            "brian_crisp": {"trials": 2, "avg_viral_index": 205.0},
            "steffan_bold": {"trials": 1, "avg_viral_index": 195.0},
        },
        "hook_mode": {
            "split_contrast_hook": {"trials": 2, "avg_viral_index": 225.0},
            "minimal_1line_hook": {"trials": 2, "avg_viral_index": 215.0},
        },
        "sub_niche": {
            "supersonic_aerospace": {"trials": 5, "avg_viral_index": 162.0},
            "naval_nuclear": {"trials": 4, "avg_viral_index": 158.0},
            "chip_megamachines": {"trials": 4, "avg_viral_index": 151.0},
            "extreme_civil": {"trials": 4, "avg_viral_index": 139.0},
        },
    },
    "video_dna_registry": {},
}


def classify_sub_niche(title: str) -> str:
    tl = title.lower()
    if any(k in tl for k in ("jet", "concorde", "sr-71", "pilot", "rocket", "space", "plane", "helicopter", "mach", "boeing", "wing")):
        return "supersonic_aerospace"
    if any(k in tl for k in ("submarine", "carrier", "ship", "ocean", "navy", "torpedo", "propeller", "icebreaker")):
        return "naval_nuclear"
    if any(k in tl for k in ("asml", "chip", "nvidia", "tsmc", "laser", "mirror", "telescope", "collider", "cern")):
        return "chip_megamachines"
    return "extreme_civil"


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_STATE))


def evolve_and_select() -> dict:
    state = load_state()
    # V13: Retire flat christopher_deep & no-headline pure_cinema_action so every Short uses native human prosody + 0.00s shock headline!
    state["dna_arms"]["voice_persona"].pop("christopher_deep", None)
    state["dna_arms"]["voice_persona"].setdefault("steffan_bold", {"trials": 1, "avg_viral_index": 195.0})
    state["dna_arms"]["hook_mode"].pop("pure_cinema_action", None)
    state["dna_arms"]["hook_mode"].setdefault("split_contrast_hook", {"trials": 2, "avg_viral_index": 225.0})
    state["dna_arms"]["hook_mode"].setdefault("minimal_1line_hook", {"trials": 2, "avg_viral_index": 215.0})
    yt, yta = ya.get_services()

    ch = yt.channels().list(part="statistics,contentDetails", mine=True).execute()["items"][0]
    subs = int(ch["statistics"].get("subscriberCount", 0))
    total_views = int(ch["statistics"].get("viewCount", 0))
    upl = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    vids = []
    tok = None
    while True:
        pl = yt.playlistItems().list(part="contentDetails", playlistId=upl, maxResults=50, pageToken=tok).execute()
        vids.extend(it["contentDetails"]["videoId"] for it in pl.get("items", []))
        tok = pl.get("nextPageToken")
        if not tok or len(vids) >= 200:
            break

    vmeta = {}
    for i in range(0, len(vids), 50):
        for v in yt.videos().list(part="snippet,statistics,status", id=",".join(vids[i : i + 50])).execute().get("items", []):
            vmeta[v["id"]] = v

    end_d = date.today().isoformat()
    start_d = (date.today() - timedelta(days=60)).isoformat()
    rows = yta.reports().query(
        ids="channel==MINE",
        startDate=start_d,
        endDate=end_d,
        dimensions="video",
        metrics="views,engagedViews,averageViewDuration,averageViewPercentage,likes,subscribersGained",
        sort="-views",
        maxResults=150,
    ).execute().get("rows", [])

    niche_buckets = {}
    persona_buckets = {}
    hook_buckets = {}
    scored_videos = []

    reg = state.setdefault("video_dna_registry", {})
    for row in rows:
        vid, an_v, eng_v, avd, avp, lk, sub_g = row
        if an_v < 25 or vid not in vmeta:
            continue
        title = vmeta[vid]["snippet"]["title"]
        if "#shorts" not in title.lower():
            continue

        stay_pct = round((eng_v / max(1, an_v)) * 100.0, 1)
        avp_f = round(float(avp), 1)
        actual_views = int(vmeta[vid]["statistics"].get("viewCount", an_v))
        # V13 Bayesian shrinkage prevents 1 lucky sub on a 190-view flop from beating a 4,133-view breakout!
        bayesian_subs_per_1k = (sub_g / (max(1, an_v) + 1000.0)) * 1000.0
        like_pct = (lk / max(1, an_v)) * 100.0
        reach_bonus = math.log10(max(50.0, float(actual_views))) * 26.0
        viral_idx = round(
            (stay_pct * 1.8) + (min(avp_f, 135.0) * 0.9) + (bayesian_subs_per_1k * 35.0) + (like_pct * 10.0) + reach_bonus,
            1,
        )

        niche = reg.get(vid, {}).get("sub_niche") or classify_sub_niche(title)
        niche_buckets.setdefault(niche, []).append(viral_idx)

        if vid in reg:
            vp = reg[vid].get("voice_persona")
            hm = reg[vid].get("hook_mode")
            if vp:
                persona_buckets.setdefault(vp, []).append(viral_idx)
            if hm:
                hook_buckets.setdefault(hm, []).append(viral_idx)

        scored_videos.append({
            "id": vid, "title": title, "views": int(vmeta[vid]["statistics"].get("viewCount", an_v)),
            "stay_pct": stay_pct, "avp_pct": avp_f, "subs": int(sub_g), "viral_index": viral_idx, "niche": niche,
        })

    # Update bandit arm scores from live evidence
    for niche, vals in niche_buckets.items():
        if niche in state["dna_arms"]["sub_niche"]:
            state["dna_arms"]["sub_niche"][niche] = {
                "trials": len(vals),
                "avg_viral_index": round(sum(vals) / len(vals), 1),
            }
    for vp, vals in persona_buckets.items():
        if vp in state["dna_arms"]["voice_persona"]:
            state["dna_arms"]["voice_persona"][vp] = {
                "trials": len(vals),
                "avg_viral_index": round(sum(vals) / len(vals), 1),
            }
    for hm, vals in hook_buckets.items():
        if hm in state["dna_arms"]["hook_mode"]:
            state["dna_arms"]["hook_mode"][hm] = {
                "trials": len(vals),
                "avg_viral_index": round(sum(vals) / len(vals), 1),
            }

    # V13 Top-2 Focused Bandit: 65% #1 winner, 25% #2 contender, 10% explore!
    def pick_arm(arm_dict: dict) -> str:
        ranked = sorted(arm_dict.items(), key=lambda kv: kv[1]["avg_viral_index"], reverse=True)
        if len(ranked) == 1:
            return ranked[0][0]
        r = random.random()
        if r < 0.65:
            return ranked[0][0]
        if r < 0.90 or len(ranked) == 2:
            return ranked[1][0]
        return random.choice([k for k, _ in ranked[2:]])

    chosen = {
        "voice_persona": pick_arm(state["dna_arms"]["voice_persona"]),
        "hook_mode": pick_arm(state["dna_arms"]["hook_mode"]),
        "preferred_niche": pick_arm(state["dna_arms"]["sub_niche"]),
    }

    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    state["updated_utc"] = now_iso
    state["channel_summary"] = {"subscribers": subs, "total_views": total_views, "last_choice": chosen}
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write human-readable scoreboard
    scored_videos.sort(key=lambda x: x["viral_index"], reverse=True)
    md = [
        "# Scale & Ruin — V12 Cloud Self-Evolution Scoreboard",
        f"> **Updated (UTC):** `{now_iso}` | **Subs:** `{subs}` | **Views:** `{total_views:,}` | **Next DNA:** `{chosen['voice_persona']}` + `{chosen['hook_mode']}` + `{chosen['preferred_niche']}`\n",
        "## 1. Sub-Niche Bandit Rankings",
        "| Sub-Niche | Videos | Avg Viral Index |",
        "|---|---:|---:|",
    ]
    for k, v in sorted(state["dna_arms"]["sub_niche"].items(), key=lambda kv: kv[1]["avg_viral_index"], reverse=True):
        md.append(f"| `{k}` | {v['trials']} | **{v['avg_viral_index']}** |")
    md.extend([
        "\n## 2. Top Shorts by Viral Index (`STAY%` × `AVP%` × `Subs`)",
        "| Video | Views | STAY% (No-Swipe) | AVP% | Subs+ | Viral Index | Title |",
        "|---|---:|---:|---:|---:|---:|---|",
    ])
    for sv in scored_videos[:15]:
        md.append(f"| `{sv['id']}` | {sv['views']:,} | **{sv['stay_pct']}%** | {sv['avp_pct']}% | +{sv['subs']} | **{sv['viral_index']}** | {sv['title'][:52]} |")
    SCOREBOARD_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[SELF-EVOLVER] Winner DNA selected: {chosen}")
    return chosen


if __name__ == "__main__":
    evolve_and_select()
