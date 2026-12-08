"""Turn raw docs into tagged mentions and a ranked summary (data/summary.json)."""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter, defaultdict

import config
from .common import DATA, Doc, load_docs, load_json, log, save_json
from .themes import PHOTO_TERM, PROMO, THEMES, polarity, themes_in

_SUBJECTS = [(name, re.compile(p, re.I)) for name, p in config.SUBJECT_PATTERNS]
_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
POLS = ("complaint", "praise", "request")


def detect_subject(doc: Doc) -> str:
    if doc.source == "appstore":
        return doc.subject  # the app the review belongs to
    blob = f"{doc.title} {doc.text}"
    if doc.kind == "video_comment":
        blob += f" {doc.context}"
    for name, rx in _SUBJECTS:
        if rx.search(blob):
            return name
    return "general"


def group_of(subject: str, doc: Doc) -> str:
    if doc.source == "appstore":
        key = re.sub(r"[^a-z0-9]+", "", subject.lower())
        if any(re.sub(r"[^a-z0-9]+", "", s) in key for s in ("slidebox", "swipewipe", "cleanup", "cleaner", "slider")):
            return "swipe_apps"
        return "other_apps"
    if subject in config.INCUMBENT_SUBJECTS:
        return "incumbent"
    if subject in config.SWIPE_SUBJECTS:
        return "swipe_apps"
    return "other_apps"


def sentences(doc: Doc) -> list[str]:
    parts = []
    if doc.title:
        parts.append(doc.title)
    parts += _SPLIT.split(doc.text)
    out = []
    for s in parts:
        s = s.strip(" -*>•\t")
        if 20 <= len(s) <= 600:
            out.append(s)
    return out


def weight_of(doc: Doc) -> float:
    return 1.0 + math.log1p(max(doc.score, 0))


def usable(d: Doc) -> bool:
    """Social docs must be genuine opinion about photo libraries, not marketing or off-topic."""
    if d.kind == "video":
        return False
    if d.source == "appstore":
        return d.subject not in config.EXCLUDE_APPS
    blob = f"{d.title}\n{d.text}"
    if PROMO.search(blob):
        return False
    return bool(PHOTO_TERM.search(d.title)) or len(PHOTO_TERM.findall(d.text)) >= 2


def tag(docs: list[Doc]) -> list[dict]:
    mentions: list[dict] = []
    for d in docs:
        if not usable(d):
            continue
        subject = detect_subject(d)
        if subject == "general" and d.source != "appstore":
            continue   # fuzzy archive search returns off-topic text; only count posts that name a photo product
        grp = group_of(subject, d)
        w = weight_of(d)
        sents = sentences(d)
        for i, s in enumerate(sents):
            if d.source != "appstore":
                # untethered "general" talk must name photos in the sentence itself;
                # posts already about Apple Photos / a named app may carry over one sentence
                prev = sents[i - 1] if (i and subject != "general") else ""
                if not (PHOTO_TERM.search(s) or PHOTO_TERM.search(prev)):
                    continue
            ths = themes_in(s)
            if not ths:
                continue
            neg, pos, req = polarity(s)
            pols = []
            if neg > pos:
                pols.append("complaint")
            elif pos > neg:
                pols.append("praise")
            elif d.kind == "review" and d.rating is not None:
                # no cue words: fall back to the star rating, but only at the extremes
                if d.rating <= 2:
                    pols.append("complaint")
                elif d.rating >= 4:
                    pols.append("praise")
            if req:
                pols.append("request")
            for th in ths:
                for pol in pols:
                    mentions.append({
                        "doc_id": d.id, "source": d.source, "kind": d.kind, "subject": subject,
                        "group": grp, "theme": th, "pol": pol, "sentence": s, "weight": round(w, 3),
                        "date": d.date, "url": d.url, "rating": d.rating, "context": d.context,
                    })
    return mentions


def _quality(m: dict) -> float:
    n = len(m["sentence"])
    shape = 1.0 if 50 <= n <= 280 else 0.6
    return m["weight"] * shape


def _top_quotes(ms: list[dict], k: int = 5) -> list[dict]:
    seen_docs, seen_text, out = set(), set(), []
    for m in sorted(ms, key=_quality, reverse=True):
        key = re.sub(r"\W+", " ", m["sentence"].lower())[:60]
        if m["doc_id"] in seen_docs or key in seen_text:
            continue
        seen_docs.add(m["doc_id"])
        seen_text.add(key)
        out.append({k2: m[k2] for k2 in ("sentence", "source", "context", "date", "url", "rating", "weight", "subject")})
        if len(out) >= k:
            break
    return out


def _bucket(ms: list[dict]) -> dict:
    return {
        "docs": len({m["doc_id"] for m in ms}),
        "mentions": len(ms),
        "weight": round(sum(m["weight"] for m in ms), 1),
        "by_source": dict(Counter(m["source"] for m in ms)),
        "quotes": _top_quotes(ms),
    }


def summarise(docs: list[Doc], mentions: list[dict]) -> dict:
    by = defaultdict(list)
    for m in mentions:
        by[(m["group"], m["theme"], m["pol"])].append(m)

    themes = {}
    for th, (label, question, _) in THEMES.items():
        themes[th] = {"label": label, "question": question, "groups": {}}
        for grp in ("incumbent", "swipe_apps", "other_apps"):
            themes[th]["groups"][grp] = {
                pol: _bucket(by[(grp, th, pol)]) for pol in POLS if by.get((grp, th, pol))
            }

    # per-subject view (competitor deep dive)
    per_subject = {}
    subj_ms = defaultdict(list)
    for m in mentions:
        subj_ms[m["subject"]].append(m)
    for subj, ms in subj_ms.items():
        if len(ms) < 8:
            continue
        top = {}
        for pol in ("complaint", "praise", "request"):
            c = Counter()
            for m in ms:
                if m["pol"] == pol:
                    c[m["theme"]] += m["weight"]
            top[pol] = [{"theme": t, "weight": round(w, 1),
                         "quotes": _top_quotes([m for m in ms if m["theme"] == t and m["pol"] == pol], 2)}
                        for t, w in c.most_common(5)]
        per_subject[subj] = {"mentions": len(ms), "docs": len({m["doc_id"] for m in ms}), "top": top}

    # review stats per app
    review_stats = {}
    for d in docs:
        if d.kind == "review" and d.rating:
            s = review_stats.setdefault(d.subject, {"n": 0, "sum": 0, "low": 0, "high": 0})
            s["n"] += 1
            s["sum"] += d.rating
            s["low"] += d.rating <= 2
            s["high"] += d.rating >= 4
    for s in review_stats.values():
        s["avg"] = round(s["sum"] / s["n"], 2)
        s["pct_low"] = round(100 * s["low"] / s["n"], 1)

    cov = Counter((d.source, d.kind) for d in docs)
    dates = sorted(d.date for d in docs if d.date)
    return {
        "generated": __import__("datetime").date.today().isoformat(),
        "coverage": {f"{s}/{k}": n for (s, k), n in sorted(cov.items())},
        "date_range": [dates[0], dates[-1]] if dates else [],
        "total_docs": len(docs),
        "total_mentions": len(mentions),
        "themes": themes,
        "per_subject": per_subject,
        "review_stats": review_stats,
        "subject_doc_counts": dict(Counter(detect_subject(d) for d in docs if d.kind != "video")),
    }


def spotcheck(mentions: list[dict], n: int = 60) -> None:
    rnd = random.Random(7)
    sample = rnd.sample(mentions, min(n, len(mentions)))
    with open(DATA / "spotcheck.txt", "w", encoding="utf-8") as f:
        for i, m in enumerate(sample, 1):
            f.write(f"{i:02d}. [{m['theme']} / {m['pol']} / {m['subject']}] {m['sentence'][:300]}\n")


def run() -> dict:
    docs = load_docs()
    if not docs:
        raise SystemExit("No data yet. Run `python run.py collect` first.")
    log(f"analyzing {len(docs)} docs ...")
    mentions = tag(docs)
    with open(DATA / "mentions.jsonl", "w", encoding="utf-8") as f:
        for m in mentions:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    summary = summarise(docs, mentions)
    save_json(DATA / "summary.json", summary)
    spotcheck(mentions)
    log(f"{len(mentions)} tagged mentions -> data/summary.json (precision sample: data/spotcheck.txt)")
    return summary
