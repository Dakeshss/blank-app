# Gallery market-research bot

Finds out what people **hate** and **love** about iPhone photo galleries (Apple Photos first, then
competitors) by reading public opinion at scale, so the new app fixes the hate and keeps the love.

```
cd research
pip install -r requirements.txt
python run.py all            # collect -> analyze -> report   (about 20 min, mostly Reddit archive latency)
python run.py all --quick    # 2-minute smoke test
python run.py collect reddit hn      # just some sources
python run.py analyze && python run.py report   # re-tag after editing scout/themes.py (seconds, no network)
```

Output: `reports/REPORT.md` (ranked complaints / praise / requests with linked quotes, competitor table,
YouTube critique videos). Raw data is in `data/raw/*.jsonl`, tagged sentences in `data/mentions.jsonl`.

## Sources

| Source | How | Notes |
|---|---|---|
| Reddit | PullPush public archive | reddit.com blocks cloud IPs; ~30 s per call. Author names are never stored. |
| Hacker News | Algolia public API | Dev-heavy audience; "Show HN" self-promo is filtered out. |
| App Store | iTunes Search/Lookup + public review RSS | Competitor metadata is reliable. The review RSS feed is patchy: coverage per app is reported. Apple Photos itself has no App Store page, so its criticism comes from the other sources. |
| YouTube | `yt-dlp` flat search (no key) / YouTube Data API v3 (with key) | Without `YOUTUBE_API_KEY` you get the list of critique videos only. With it (free, Google Cloud console) the bot also reads top comments. YouTube bot-checks datacenter IPs on video pages, so we deliberately use the official API rather than scraping. |

```
export YOUTUBE_API_KEY=...       # optional
python run.py collect youtube && python run.py analyze && python run.py report
```

## How the tagging works (and its limits)

`scout/themes.py` defines ~18 product themes (album friction, no folders, swipe triage, sharing, memories, ...).
Text is split into sentences; a sentence counts only if it is about photos (or the post is already about a
photo app), the post is not marketing ("I built an app…", Show HN), and a theme pattern matches. Polarity is
complaint / praise / request from cue words with negation handling (“not great” = complaint; questions are
never praise). `data/spotcheck.txt` is a random sample of tagged sentences for eyeballing precision.

It is a transparent keyword model, not an LLM: free, offline, reproducible, every number traces to quotes.
It misses sarcasm and long-range context. Read the quotes before betting on a number.

## Tuning

Everything lives in `config.py` (queries, subreddits, apps, look-back window) and `scout/themes.py`
(themes and cue words). Add a competitor by adding its App Store id to `SEED_APPS`.
