"""YouTube collector.

Two modes:
  * No key  -> public search metadata only (title, channel, views, duration) via yt-dlp's
               flat search. This produces the "critique video" list but no comment text.
  * With YOUTUBE_API_KEY (free, Google Cloud console, YouTube Data API v3) -> official API:
               search + top comments per video. Comments are where viewers vent.

We do NOT scrape video pages (YouTube bot-checks datacenter IPs) and do not use cookies.
"""
from __future__ import annotations

import os

import config
from .common import DATA, Doc, Http, clean_text, log, save_docs, save_json

API = "https://www.googleapis.com/youtube/v3"


def _flat_search(query: str, n: int) -> list[dict]:
    try:
        import yt_dlp
    except ImportError:
        log("  yt-dlp not installed; `pip install yt-dlp` for keyless video search")
        return []
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            info = y.extract_info(f"ytsearch{n}:{query}", download=False)
    except Exception as e:  # noqa: BLE001 - network/extractor errors are expected here
        log(f"  ! yt-dlp search failed for '{query}': {str(e)[:120]}")
        return []
    out = []
    for e in (info or {}).get("entries", []) or []:
        if not e or not e.get("id"):
            continue
        out.append({
            "id": e["id"], "title": e.get("title") or "", "channel": e.get("channel") or e.get("uploader") or "",
            "views": e.get("view_count") or 0, "duration": e.get("duration") or 0,
            "description": (e.get("description") or "")[:300], "query": query,
        })
    return out


def _api_search(http: Http, key: str, query: str, n: int) -> list[dict]:
    r = http.get_json(f"{API}/search", {
        "key": key, "q": query, "type": "video", "part": "snippet",
        "maxResults": min(n, 50), "order": "relevance", "relevanceLanguage": "en",
    })
    ids = [i["id"]["videoId"] for i in (r or {}).get("items", []) if i.get("id", {}).get("videoId")]
    if not ids:
        return []
    v = http.get_json(f"{API}/videos", {"key": key, "id": ",".join(ids), "part": "snippet,statistics"})
    out = []
    for it in (v or {}).get("items", []):
        sn, st = it["snippet"], it.get("statistics", {})
        out.append({
            "id": it["id"], "title": sn.get("title", ""), "channel": sn.get("channelTitle", ""),
            "views": int(st.get("viewCount", 0) or 0), "comment_count": int(st.get("commentCount", 0) or 0),
            "published": (sn.get("publishedAt") or "")[:10],
            "description": clean_text(sn.get("description"))[:300], "query": query,
        })
    return out


def _api_comments(http: Http, key: str, video: dict, limit: int) -> list[Doc]:
    docs: list[Doc] = []
    token = None
    while len(docs) < limit:
        params = {"key": key, "videoId": video["id"], "part": "snippet", "maxResults": 100,
                  "order": "relevance", "textFormat": "plainText"}
        if token:
            params["pageToken"] = token
        r = http.get_json(f"{API}/commentThreads", params)
        if not r:
            break  # comments disabled or quota hit
        for it in r.get("items", []):
            c = it["snippet"]["topLevelComment"]["snippet"]
            text = clean_text(c.get("textDisplay"))
            if len(text) < 30:
                continue
            docs.append(Doc(
                source="youtube", kind="video_comment", id=f"yt_{it['id']}", text=text,
                title=video["title"], context=video["title"][:80], score=int(c.get("likeCount", 0) or 0),
                date=(c.get("publishedAt") or "")[:10], url=f"https://www.youtube.com/watch?v={video['id']}",
                query=video.get("query", ""),
            ))
        token = r.get("nextPageToken")
        if not token:
            break
    return docs[:limit]


def run(quick: bool = False) -> int:
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    http = Http(min_interval=0.4)
    queries = config.YOUTUBE_QUERIES[:4] if quick else config.YOUTUBE_QUERIES
    n = config.YOUTUBE_RESULTS_PER_QUERY

    videos: dict[str, dict] = {}
    for q in queries:
        found = _api_search(http, key, q, n) if key else _flat_search(q, n)
        for v in found:
            videos.setdefault(v["id"], v)
        log(f"  youtube '{q}': {len(found)} videos ({'API' if key else 'keyless'})")

    ranked = sorted(videos.values(), key=lambda v: -(v.get("views") or 0))
    save_json(DATA / "youtube_videos.json", ranked)

    docs = [Doc(source="youtube", kind="video", id=f"yv_{v['id']}", title=v["title"],
                text=v.get("description", ""), context=v.get("channel", ""), score=v.get("views", 0),
                date=v.get("published", ""), url=f"https://www.youtube.com/watch?v={v['id']}",
                query=v.get("query", "")) for v in ranked]

    if key:
        top = ranked[: (8 if quick else config.YOUTUBE_COMMENT_VIDEOS)]
        for i, v in enumerate(top, 1):
            got = _api_comments(http, key, v, config.YOUTUBE_COMMENTS_PER_VIDEO)
            docs += got
            log(f"  comments [{i}/{len(top)}] {v['title'][:60]!r}: {len(got)}")
    else:
        log("  no YOUTUBE_API_KEY set -> video list only. Set one to also pull viewer comments.")

    saved = save_docs("youtube", docs)
    log(f"youtube: {len(videos)} videos, {saved} docs saved")
    return saved
