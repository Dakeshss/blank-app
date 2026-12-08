"""Reddit collector via the public PullPush archive (reddit.com itself blocks datacenter IPs).

PullPush answers slowly (~30 s per call), so searches run in a small thread pool, spaced
out so we never hammer it. Author names are never stored; only text, score, subreddit
and permalink.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import config
from .common import PHOTOISH, Doc, Http, clean_text, iso_from_epoch, log, save_docs

BASE = "https://api.pullpush.io/reddit/search/{kind}/"
DEAD = {"[removed]", "[deleted]", ""}
WORKERS = 5


def _post_doc(p: dict, query: str) -> Doc | None:
    if p.get("over_18"):
        return None
    body = clean_text(p.get("selftext"))
    title = clean_text(p.get("title"))
    if body in DEAD:
        body = ""
    if not PHOTOISH.search(f"{title} {body}"):
        return None
    return Doc(
        source="reddit", kind="post", id=f"t3_{p['id']}", title=title, text=body,
        context=f"r/{p.get('subreddit', '?')}", score=int(p.get("score") or 0),
        date=iso_from_epoch(p.get("created_utc")),
        url=f"https://reddit.com{p.get('permalink', '')}", query=query,
    )


def _comment_doc(c: dict, query: str) -> Doc | None:
    body = clean_text(c.get("body"))
    if body in DEAD or c.get("author") in ("AutoModerator", "[deleted]"):
        return None
    if not PHOTOISH.search(body) or len(body) < 40:
        return None
    return Doc(
        source="reddit", kind="comment", id=f"t1_{c['id']}", text=body,
        context=f"r/{c.get('subreddit', '?')}", score=int(c.get("score") or 0),
        date=iso_from_epoch(c.get("created_utc")),
        url=f"https://reddit.com{c.get('permalink', '')}", query=query,
    )


MAKERS = {"submission": _post_doc, "comment": _comment_doc}


def run(quick: bool = False) -> int:
    http = Http(min_interval=1.5, timeout=90, retries=2)
    after = int(time.time() - config.LOOKBACK_YEARS * 365 * 86400)

    jobs: list[tuple[str, str, str | None]] = []   # (kind, query, subreddit)
    for q in (config.REDDIT_QUERIES[:6] if quick else config.REDDIT_QUERIES):
        jobs += [("submission", q, None), ("comment", q, None)]
    if not quick:
        for sub in config.REDDIT_SUBS:
            for q in config.REDDIT_SUB_QUERIES:
                jobs += [("submission", q, sub), ("comment", q, sub)]

    def work(job):
        kind, q, sub = job
        params = {"q": q, "after": after, "size": 100, "sort": "desc", "sort_type": "score"}
        if sub:
            params["subreddit"] = sub
        rows = (http.get_json(BASE.format(kind=kind), params) or {}).get("data", [])
        return job, rows

    docs: list[Doc] = []
    done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = [pool.submit(work, j) for j in jobs]
        for fut in as_completed(futs):
            (kind, q, sub), rows = fut.result()
            made = [d for d in (MAKERS[kind](r, q) for r in rows) if d]
            docs += made
            done += 1
            log(f"  reddit [{done}/{len(jobs)}] {kind} '{q}'{' r/' + sub if sub else ''}: "
                f"{len(rows)} fetched, {len(made)} kept")
            if done % 15 == 0:
                save_docs("reddit", docs)   # checkpoint

    n = save_docs("reddit", docs)
    log(f"reddit: {n} unique docs saved")
    return n
