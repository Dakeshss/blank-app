"""Shared plumbing: polite HTTP, the Doc record, text cleaning, JSONL storage."""
from __future__ import annotations

import html
import json
import random
import re
import threading
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
REPORTS = ROOT / "reports"

# Generic client name on purpose: no personal details leave this machine.
UA = "gallery-market-research/0.1 (public-data research script)"


def log(*args) -> None:
    print(time.strftime("%H:%M:%S"), *args, flush=True)


class Http:
    """requests wrapper: spaced-out calls, retry with backoff on 429/5xx/network errors."""

    def __init__(self, min_interval: float = 1.0, timeout: int = 30, retries: int = 4, backoff: float = 2.0):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept": "application/json,*/*"})
        self.min_interval = min_interval
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self._last = 0.0
        self._lock = threading.Lock()

    def _wait(self) -> None:
        with self._lock:
            gap = self.min_interval - (time.monotonic() - self._last)
            if gap > 0:
                time.sleep(gap)
            self._last = time.monotonic()

    def get_json(self, url: str, params: dict | None = None):
        """Return parsed JSON, or None if the call ultimately failed."""
        for attempt in range(self.retries + 1):
            self._wait()
            try:
                r = self.s.get(url, params=params, timeout=self.timeout)
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {r.status_code}")
                if r.status_code >= 400:
                    log(f"  ! HTTP {r.status_code} {url.split('?')[0]} (not retrying)")
                    return None
                return r.json()
            except (requests.RequestException, ValueError) as e:
                if attempt == self.retries:
                    log(f"  ! giving up on {url.split('?')[0]}: {e}")
                    return None
                time.sleep(min(90.0, 2 ** attempt * self.backoff + random.random()))
        return None


@dataclass
class Doc:
    """One piece of public opinion, whatever the source."""

    source: str            # appstore | reddit | hn | youtube
    kind: str              # review | post | comment | video | video_comment
    id: str
    text: str
    title: str = ""
    subject: str = ""      # what it is about (filled by analysis for social sources)
    context: str = ""      # subreddit / country / video title
    rating: int | None = None
    score: int = 0         # upvotes / likes / helpful votes / views (for video)
    date: str = ""         # ISO date
    url: str = ""
    query: str = ""        # which search surfaced it


_URL = re.compile(r"https?://\S+")
_MDLINK = re.compile(r"\[([^\]]+)\]\(https?://[^)]+\)")
_TAG = re.compile(r"<[^>]+>")


def clean_text(t: str | None) -> str:
    t = t or ""
    t = re.sub(r"<(p|br)\s*/?>", "\n", t)
    t = _TAG.sub(" ", t)
    t = html.unescape(t)
    t = _MDLINK.sub(r"\1", t)
    t = _URL.sub("", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


def iso_from_epoch(ts) -> str:
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OSError):
        return ""


def save_docs(name: str, docs: list[Doc]) -> int:
    """Write docs to data/raw/<name>.jsonl, de-duplicated on (source, id)."""
    RAW.mkdir(parents=True, exist_ok=True)
    seen: dict[tuple[str, str], Doc] = {}
    for d in docs:
        seen.setdefault((d.source, d.id), d)
    with open(RAW / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for d in seen.values():
            f.write(json.dumps(asdict(d), ensure_ascii=False) + "\n")
    return len(seen)


def load_docs(names: list[str] | None = None) -> list[Doc]:
    docs: list[Doc] = []
    for p in sorted(RAW.glob("*.jsonl")):
        if names and p.stem not in names:
            continue
        with open(p, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    docs.append(Doc(**json.loads(line)))
    return docs


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


PHOTOISH = re.compile(r"photo|picture|gallery|album|camera roll|memories|screenshot|image", re.I)
