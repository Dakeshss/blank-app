"""App Store collector: competitor discovery, metadata, and public customer reviews.

Uses only Apple's public iTunes Search/Lookup API and the public customer-review
RSS feed. That feed is patchy (often returns zero entries for a given app/country),
so coverage per app is recorded and surfaced in the report instead of hidden.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed

import config
from .common import DATA, Doc, Http, clean_text, log, save_docs, save_json

SEARCH = "https://itunes.apple.com/search"
LOOKUP = "https://itunes.apple.com/lookup"
REVIEWS = "https://itunes.apple.com/{cc}/rss/customerreviews/page={page}/id={id}/sortby={sort}/json"

KEEP_FIELDS = [
    "trackId", "trackName", "sellerName", "price", "formattedPrice", "averageUserRating",
    "userRatingCount", "currentVersionReleaseDate", "releaseNotes", "description",
    "genres", "version", "trackViewUrl", "contentAdvisoryRating",
]

# Feature flags read out of each app's own marketing copy.
FEATURE_PATTERNS = {
    "swipe sorting": r"swipe",
    "folders": r"\bfolders?\b",
    "albums": r"\balbums?\b",
    "duplicates/cleanup": r"duplicate|similar photos|clean ?up|free up (space|storage)",
    "AI features": r"\bAI\b|artificial intelligence|machine learning|smart",
    "sharing": r"\bshar(e|ing)\b|airdrop",
    "memories": r"memories|throwback|on this day",
    "privacy/vault": r"private|vault|hidden|face ?id|passcode|encrypt",
    "subscription": r"subscription|per (week|month|year)|free trial|auto-?renew",
}


def _slim(app: dict) -> dict:
    out = {k: app.get(k) for k in KEEP_FIELDS}
    desc = app.get("description") or ""
    out["features"] = [name for name, pat in FEATURE_PATTERNS.items() if re.search(pat, desc, re.I)]
    out["description"] = desc[:1200]
    out["releaseNotes"] = (app.get("releaseNotes") or "")[:400]
    return out


def lookup(http: Http, ids: list[int]) -> list[dict]:
    apps: list[dict] = []
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        r = http.get_json(LOOKUP, {"id": ",".join(map(str, chunk)), "country": "us"})
        apps += (r or {}).get("results", [])
    return apps


def discover(http: Http) -> list[dict]:
    found: dict[int, dict] = {}
    for q in config.DISCOVERY_QUERIES:
        r = http.get_json(SEARCH, {"term": q, "entity": "software", "country": "us", "limit": 15})
        for a in (r or {}).get("results", []):
            if (a.get("userRatingCount") or 0) >= config.DISCOVERY_MIN_RATINGS:
                found[a["trackId"]] = a
        log(f"  discover '{q}': {len(found)} candidate apps so far")
    return list(found.values())


def collect_apps(http: Http) -> list[dict]:
    """Seed + discovered apps, ranked; saves data/apps.json."""
    seeds = lookup(http, list(config.SEED_APPS.values()))
    by_id = {a["trackId"]: a for a in seeds}
    for a in discover(http):
        by_id.setdefault(a["trackId"], a)
    apps = [_slim(a) for a in by_id.values()]
    seed_ids = set(config.SEED_APPS.values())
    for a in apps:
        a["seed"] = a["trackId"] in seed_ids
    apps.sort(key=lambda a: (not a["seed"], -(a["userRatingCount"] or 0)))
    save_json(DATA / "apps.json", apps)
    log(f"apps: {len(apps)} total ({sum(a['seed'] for a in apps)} seeds) -> data/apps.json")
    return apps


def _entries(payload) -> list[dict]:
    if not payload:
        return []
    e = payload.get("feed", {}).get("entry", [])
    if isinstance(e, dict):
        e = [e]
    return [x for x in e if "im:rating" in x]


def collect_reviews(http: Http, apps: list[dict], quick: bool = False) -> tuple[list[Doc], dict]:
    docs: list[Doc] = []
    coverage: dict[str, dict] = {}
    countries = config.REVIEW_COUNTRIES[:3] if quick else config.REVIEW_COUNTRIES
    pages = 2 if quick else config.REVIEW_PAGES
    sorts = config.REVIEW_SORTS[:1] if quick else config.REVIEW_SORTS
    targets = apps[: (6 if quick else config.MAX_REVIEW_APPS)]

    def one_app(app: dict) -> tuple[str, int, dict, list[Doc]]:
        name, aid = app["trackName"], app["trackId"]
        out: list[Doc] = []
        by_cc: dict[str, int] = {}
        for cc in countries:
            for sort in sorts:
                for page in range(1, pages + 1):
                    entries = _entries(http.get_json(REVIEWS.format(cc=cc, page=page, id=aid, sort=sort)))
                    if not entries:
                        break
                    for e in entries:
                        try:
                            rating = int(e["im:rating"]["label"])
                        except (KeyError, ValueError):
                            continue
                        text = clean_text(e.get("content", {}).get("label", ""))
                        title = clean_text(e.get("title", {}).get("label", ""))
                        if not text and not title:
                            continue
                        out.append(Doc(
                            source="appstore", kind="review",
                            id=f"{aid}:{e.get('id', {}).get('label', '')}",
                            title=title, text=text, subject=name, context=cc,
                            rating=rating,
                            score=int(e.get("im:voteSum", {}).get("label", 0) or 0),
                            date=(e.get("updated", {}).get("label", "") or "")[:10],
                            url=app.get("trackViewUrl") or "",
                            query=sort,
                        ))
                        by_cc[cc] = by_cc.get(cc, 0) + 1
        return name, aid, by_cc, out

    with ThreadPoolExecutor(max_workers=4) as pool:
        for fut in as_completed([pool.submit(one_app, a) for a in targets]):
            name, aid, by_cc, got = fut.result()
            docs += got
            coverage[name] = {"app_id": aid, "reviews": len(got), "by_country": by_cc}
            log(f"  reviews {name}: {len(got)}")
    save_json(DATA / "review_coverage.json", coverage)
    return docs, coverage


def run(quick: bool = False) -> int:
    http = Http(min_interval=1.5)
    apps = collect_apps(http)
    docs, _ = collect_reviews(http, apps, quick=quick)
    n = save_docs("appstore", docs)
    if n == 0:
        log("WARNING: the public review feed returned no reviews at all (Apple serves it "
            "inconsistently). Metadata was still saved; re-run later or from another network.")
    return n
