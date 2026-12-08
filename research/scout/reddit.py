"""Reddit collector via the public PullPush archive (reddit.com itself blocks datacenter IPs).

PullPush answers slowly (~30 s per call), so searches run in a small thread pool, spaced
out so we never hammer it. Author names are never stored; only text, score, subreddit
and permalink.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import config
from .common import DATA, PHOTOISH, Doc, Http, clean_text, iso_from_epoch, load_docs, load_json, log, save_docs, save_json

BASE = "https://api.pullpush.io/reddit/search/{kind}/"
DEAD = {"[removed]", "[deleted]", ""}
WORKERS = 2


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
    http = Http(min_interval=4.0, timeout=90, retries=4, backoff=15.0)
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
        resp = http.get_json(BASE.format(kind=kind), params)
        return job, (None if resp is None else resp.get("data", []))

    # Resumable: finished searches are remembered so a re-run only retries the failures.
    state_path = DATA / "reddit_done.json"
    done_keys = set() if quick else set(load_json(state_path, []))
    docs: list[Doc] = [] if quick else load_docs(["reddit"])
    todo = [j for j in jobs if "|".join(map(str, j)) not in done_keys]
    log(f"  reddit: {len(jobs)} searches, {len(jobs) - len(todo)} already done, {len(todo)} to run")
    done = failed = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = [pool.submit(work, j) for j in todo]
        for fut in as_completed(futs):
            job, rows = fut.result()
            kind, q, sub = job
            done += 1
            if rows is None:           # rate-limited / failed: leave it for the next run
                failed += 1
                log(f"  reddit [{done}/{len(todo)}] FAILED {kind} '{q}'{' r/' + sub if sub else ''} (will retry next run)")
                continue
            made = [d for d in (MAKERS[kind](r, q) for r in rows) if d]
            docs += made
            done_keys.add("|".join(map(str, job)))
            log(f"  reddit [{done}/{len(todo)}] {kind} '{q}'{' r/' + sub if sub else ''}: "
                f"{len(rows)} fetched, {len(made)} kept")
            if done % 10 == 0 and not quick:
                save_docs("reddit", docs)
                save_json(state_path, sorted(done_keys))
    if not quick:
        save_json(state_path, sorted(done_keys))
    if failed:
        log(f"  reddit: {failed} searches failed; run `python run.py collect reddit` again to retry only those")

    n = save_docs("reddit", docs)
    log(f"reddit: {n} unique docs saved")
    return n
