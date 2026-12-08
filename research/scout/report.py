"""Render data/summary.json (+ apps.json, youtube_videos.json) into reports/REPORT.md."""
from __future__ import annotations

from .common import DATA, REPORTS, load_json, log

SRC = {"reddit": "Reddit", "hn": "HN", "appstore": "App Store", "youtube": "YouTube"}


def _q(q: dict, width: int = 260) -> str:
    s = " ".join(q["sentence"].split())
    if len(s) > width:
        s = s[: width - 1].rstrip() + "…"
    src = SRC.get(q["source"], q["source"])
    where = q.get("context") or ""
    if where == "Hacker News":
        where = ""
    if q["source"] == "appstore":
        where = f"{q.get('subject', '')} review, {q['rating']}★"
    meta = f"{src}, {where}" if where else src
    if q.get("date"):
        meta += f", {q['date']}"
    link = f"[{meta}]({q['url']})" if q.get("url") else meta
    return f"> “{s}” — {link}"


def _theme_table(themes: dict, group: str, pol: str, top: int) -> list[tuple[str, dict]]:
    rows = [(t, v["groups"].get(group, {}).get(pol)) for t, v in themes.items()]
    rows = [(t, b) for t, b in rows if b]
    rows.sort(key=lambda r: (-r[1]["weight"], -r[1]["docs"]))
    return rows[:top]


def _section_ranked(summary: dict, group: str, pol: str, title: str, intro: str, top: int, quotes: int) -> list[str]:
    themes = summary["themes"]
    rows = _theme_table(themes, group, pol, top)
    out = [f"## {title}", "", intro, ""]
    if not rows:
        return out + ["_No data for this section yet._", ""]
    out += ["| # | Theme | Posts/reviews | Weighted score | Sources |", "|---|---|---:|---:|---|"]
    for i, (t, b) in enumerate(rows, 1):
        srcs = ", ".join(f"{SRC.get(s, s)} {n}" for s, n in sorted(b["by_source"].items(), key=lambda x: -x[1]))
        out.append(f"| {i} | **{themes[t]['label']}** | {b['docs']} | {b['weight']} | {srcs} |")
    out.append("")
    for t, b in rows:
        out += [f"### {themes[t]['label']}", f"*Product question: {themes[t]['question']}*", ""]
        out += [_q(q) for q in b["quotes"][:quotes]]
        out.append("")
    return out


def _apps_table(apps: list[dict], review_stats: dict) -> list[str]:
    out = ["| App | Rating | # ratings | Price | Last update | Features in its own marketing copy | Sample reviews read |",
           "|---|---:|---:|---|---|---|---:|"]
    import config
    for a in [x for x in apps if x['trackName'] not in config.EXCLUDE_APPS][:25]:
        rs = review_stats.get(a["trackName"], {})
        sample = f"{rs['n']} (avg {rs['avg']}, {rs['pct_low']}% ≤2★)" if rs else "—"
        out.append(
            f"| [{a['trackName'][:42]}]({a.get('trackViewUrl', '')}) | {float(a.get('averageUserRating') or 0):.2f} | "
            f"{int(a.get('userRatingCount') or 0):,} | {a.get('formattedPrice', '')} | "
            f"{(a.get('currentVersionReleaseDate') or '')[:10]} | {', '.join(a.get('features', [])) or '—'} | {sample} |"
        )
    return out + [""]


def _per_subject(summary: dict, names: list[str], themes: dict) -> list[str]:
    out = []
    for n in names:
        s = summary["per_subject"].get(n)
        if not s:
            continue
        out += [f"### {n.replace('_', ' ').title()} ({s['docs']} posts/reviews tagged)", ""]
        for pol, label in (("complaint", "Complaints"), ("praise", "Praise"), ("request", "Requests")):
            items = s["top"].get(pol, [])[:3]
            if not items:
                continue
            out.append(f"**{label}:** " + "; ".join(themes[i["theme"]]["label"] for i in items))
            for i in items[:2]:
                out += [_q(q) for q in i["quotes"][:1]]
            out.append("")
    return out


def run() -> str:
    summary = load_json(DATA / "summary.json")
    if not summary:
        raise SystemExit("No summary. Run `python run.py analyze` first.")
    apps = load_json(DATA / "apps.json", [])
    videos = load_json(DATA / "youtube_videos.json", [])
    cover = load_json(DATA / "review_coverage.json", {})
    themes = summary["themes"]

    L = [
        "# iPhone photo-gallery market research (auto-generated)",
        "",
        f"Generated {summary['generated']} · {summary['total_docs']:,} public posts/reviews/comments · "
        f"{summary['total_mentions']:,} tagged opinion sentences · data window {' → '.join(summary['date_range'])}",
        "",
        "**How to read this:** every number is a count of real sentences from public sources, tagged by a keyword "
        "model (see `scout/themes.py`). *Weighted score* = mentions weighted by upvotes/likes/helpful votes. "
        "Treat it as a strong signal on *what* people care about, not a precise poll. Every quote links to its source.",
        "",
        "## Coverage",
        "",
        "| Source / type | Docs |", "|---|---:|",
    ]
    L += [f"| {k} | {v:,} |" for k, v in summary["coverage"].items()]
    L.append("")

    L += _section_ranked(
        summary, "incumbent", "complaint", "1. What people hate about Apple Photos & gallery apps (fix these)",
        "Sentences about Apple Photos / the iPhone camera roll (and generic gallery talk), ranked by weighted complaints.",
        top=12, quotes=3)
    L += _section_ranked(
        summary, "incumbent", "praise", "2. What people love (keep / copy these)",
        "Same sources, praise only.", top=8, quotes=3)
    L += _section_ranked(
        summary, "incumbent", "request", "3. What people explicitly ask for (“I wish…”, “why can’t…”)",
        "Phrased as wishes or ‘why can’t it…’ questions: the clearest feature-request signal.", top=10, quotes=3)

    L += ["## 4. Competitors: who already does this?", ""]
    L += _apps_table(apps, summary.get("review_stats", {}))
    L += ["### Swipe-to-sort / cleaner apps (closest to your idea)", "",
          "What users of these apps complain about and love is the direct blueprint for what to beat.", ""]
    L += _section_ranked(summary, "swipe_apps", "complaint", "4a. Complaints about swipe-sort / cleaner apps",
                         "Where the closest existing competitors fail their users.", top=8, quotes=3)
    L += _section_ranked(summary, "swipe_apps", "praise", "4b. Praise for swipe-sort / cleaner apps",
                         "Why people adopt them.", top=6, quotes=2)
    L += ["### Other gallery apps (Google Photos, Immich, Ente, Amazon, Lightroom…)", ""]
    L += _per_subject(summary, ["google_photos", "immich", "ente", "amazon_photos", "photomator", "lightroom", "flickr"], themes)

    L += ["## 5. YouTube: the critique / review / comparison videos found", "",
          "| Views | Video | Channel | Search that found it |", "|---:|---|---|---|"]
    for v in videos[:40]:
        title = v["title"].replace("|", "/")[:90]
        L.append(f"| {int(v.get('views') or 0):,} | [{title}](https://www.youtube.com/watch?v={v['id']}) | "
                 f"{v.get('channel', '')[:30]} | {v.get('query', '')} |")
    L.append("")
    if not any(k.startswith("youtube/video_comment") for k in summary["coverage"]):
        L += ["> YouTube comments were **not** collected (no `YOUTUBE_API_KEY`). Set one and re-run "
              "`python run.py collect youtube` to add viewer comments to the analysis.", ""]

    L += ["## 6. Honest limits", ""]
    zero = [n for n, c in cover.items() if c["reviews"] == 0]
    L += [
        "- Reddit is read through the PullPush archive (reddit.com blocks cloud IPs), so very recent posts may be missing.",
        "- Apple Photos has no App Store reviews of its own; its criticism comes from Reddit, HN and YouTube only.",
        "- The public App Store review feed is patchy"
        + (f"; no reviews could be fetched for: {', '.join(zero)}." if zero else "."),
        "- Sentiment is keyword-based; sarcasm and long-range context are missed. Spot-check quotes before betting on a number.",
        "- Samples skew toward people who post online: power users and the annoyed.",
        "",
    ]
    text = "\n".join(L)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "REPORT.md").write_text(text, encoding="utf-8")
    log(f"report -> reports/REPORT.md ({len(text):,} chars)")
    return text
