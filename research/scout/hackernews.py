"""Hacker News collector via the public Algolia search API."""
from __future__ import annotations

import time

import config
from .common import PHOTOISH, Doc, Http, clean_text, iso_from_epoch, log, save_docs

URL = "https://hn.algolia.com/api/v1/search"


def run(quick: bool = False) -> int:
    http = Http(min_interval=0.6)
    since = int(time.time() - config.LOOKBACK_YEARS * 365 * 86400)
    queries = config.HN_QUERIES[:3] if quick else config.HN_QUERIES
    docs: list[Doc] = []
    for q in queries:
        for tag in ("story", "comment"):
            r = http.get_json(URL, {
                "query": q, "tags": tag, "hitsPerPage": 100,
                "numericFilters": f"created_at_i>{since}",
            })
            kept = 0
            for h in (r or {}).get("hits", []):
                if tag == "story":
                    title = clean_text(h.get("title"))
                    body = clean_text(h.get("story_text"))
                    if not PHOTOISH.search(f"{title} {body}"):
                        continue
                    docs.append(Doc(
                        source="hn", kind="post", id=f"hn_{h['objectID']}", title=title, text=body,
                        context="Hacker News", score=int(h.get("points") or 0),
                        date=iso_from_epoch(h.get("created_at_i")),
                        url=f"https://news.ycombinator.com/item?id={h['objectID']}", query=q,
                    ))
                else:
                    body = clean_text(h.get("comment_text"))
                    if len(body) < 60 or not PHOTOISH.search(body):
                        continue
                    docs.append(Doc(
                        source="hn", kind="comment", id=f"hn_{h['objectID']}", text=body,
                        title=clean_text(h.get("story_title")), context="Hacker News",
                        score=0, date=iso_from_epoch(h.get("created_at_i")),
                        url=f"https://news.ycombinator.com/item?id={h['objectID']}", query=q,
                    ))
                kept += 1
            log(f"  hn '{q}' {tag}: kept {kept}")
    n = save_docs("hn", docs)
    log(f"hn: {n} unique docs saved")
    return n
