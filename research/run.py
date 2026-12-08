#!/usr/bin/env python3
"""Gallery market-research bot.

    python run.py collect            # pull everything (Reddit, HN, App Store, YouTube)
    python run.py collect reddit hn  # or just some sources
    python run.py analyze            # tag themes + sentiment, write data/summary.json
    python run.py report             # write reports/REPORT.md
    python run.py all                # collect -> analyze -> report

Add --quick for a fast smoke test (small slice of every source).
Optional: export YOUTUBE_API_KEY=... to also pull YouTube comments.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scout import analyze, appstore, hackernews, reddit, report, youtube  # noqa: E402
from scout.common import log  # noqa: E402

COLLECTORS = {
    "appstore": appstore.run,
    "reddit": reddit.run,
    "hn": hackernews.run,
    "youtube": youtube.run,
}


def collect(sources: list[str], quick: bool) -> None:
    for name in sources or COLLECTORS:
        log(f"== collecting {name}")
        try:
            n = COLLECTORS[name](quick=quick)
            log(f"== {name}: {n} docs")
        except KeyboardInterrupt:
            raise
        except Exception as e:  # noqa: BLE001 - one broken source must not kill the run
            log(f"== {name} FAILED: {type(e).__name__}: {e}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["collect", "analyze", "report", "all"])
    ap.add_argument("sources", nargs="*", help=f"with `collect`: any of {', '.join(COLLECTORS)} (default all)")
    ap.add_argument("--quick", action="store_true", help="small slice of every source")
    args = ap.parse_args()
    bad = [s for s in args.sources if s not in COLLECTORS]
    if bad:
        ap.error(f"unknown source(s): {', '.join(bad)}; choose from {', '.join(COLLECTORS)}")

    if args.command in ("collect", "all"):
        collect(args.sources, args.quick)
    if args.command in ("analyze", "all"):
        analyze.run()
    if args.command in ("report", "all"):
        report.run()


if __name__ == "__main__":
    main()
