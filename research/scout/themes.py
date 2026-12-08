"""Theme taxonomy + sentiment cues.

Each theme is a product question for the new gallery app. A sentence is tagged with a
theme when any pattern matches; its polarity (complaint / praise / request) comes from
cue words in the same sentence, with simple negation handling ("not great" -> complaint).

This is a transparent keyword model on purpose: free, offline, auditable, and every
number in the report can be traced to quotes. `analyze.py` prints a precision spot-check.
"""
from __future__ import annotations

import re

I = re.IGNORECASE

# id -> (label, product question, [patterns])
THEMES: dict[str, tuple[str, str, list[str]]] = {
    "album_friction": (
        "Putting photos into albums is slow and clunky",
        "How many taps from camera roll to the right album?",
        [
            r"(add|adding|move|moving|put|putting|sort|sorting|file|filing|copy|copying)\b.{0,45}\b(to|into|in)\b.{0,20}\balbums?",
            r"(creat|mak|start|build)\w*\b.{0,20}\balbums?",
            r"\bnew albums?\b",
            r"(too many|so many|several|extra|multiple|lots of|endless) (taps?|steps?|clicks?|screens?)",
            r"\btaps?\b.{0,20}\b(to|just to)\b",
            r"select(ing)?\b.{0,30}\b(multiple|many|several|bulk|one by one|each)",
            r"\b(bulk|batch|one by one|manually)\b",
            r"drag(ging)?\b.{0,20}\b(photos?|pictures?)",
        ],
    ),
    "no_folders": (
        "No folders / nested albums / hierarchy",
        "Can I put an album inside an album (Trip > Postable)?",
        [
            r"\bfolders?\b",
            r"\bnested\b|\bnesting\b",
            r"\bsub-?albums?\b|\bsub-?folders?\b",
            r"hierarch",
            r"albums? (within|inside|in) (an? )?albums?",
            r"album (groups?|folders?)",
        ],
    ),
    "swipe_triage": (
        "Fast triage: swipe to keep / delete / file",
        "Can I clear 500 photos in five minutes?",
        [
            r"\bswip(e|es|ed|ing)\b",
            r"\btinder\b",
            r"\bcull(ing)?\b",
            r"\btriage\b",
            r"(quickly|fast|rapidly) (sort|go through|delete|organi[sz]e|clean)",
            r"(go|going|went|work|working) through (my |all |thousands|hundreds|the )",
            r"keep (or|/) ?delete|delete (or|/) ?keep",
            r"photo (cleaner|sorter|swiper|organi[sz]er)",
            r"sort(ing)? (my )?(photos|pictures|camera roll)",
        ],
    ),
    "camera_roll_clutter": (
        "Camera roll is a cluttered dumping ground",
        "Does the camera roll stay organised by itself?",
        [
            r"camera ?roll",
            r"clutter(ed)?",
            r"\bmess(y)?\b",
            r"dis-?organi[sz]ed|un-?organi[sz]ed|chaos|chaotic",
            r"(thousands|tens of thousands|\d{2,3}[,.]?\d{0,3}k?) (of )?(photos|pictures|images)",
            r"\bjunk\b",
            r"(too many|hundreds of|thousands of|so many|pile of|full of|filled with|lots of) screenshots?|screenshots? (everywhere|clutter|pile|mess)",
            r"\bbacklog\b",
        ],
    ),
    "duplicates_cleanup": (
        "Duplicates, similar shots, blurry junk, storage",
        "Does it find and clear the junk for me?",
        [
            r"duplicates?",
            r"similar (photos?|pictures?|shots?|images?)",
            r"\bblurr(y|ed)\b",
            r"\bbursts?\b",
            r"(free|freeing|clear|clearing) up (space|storage)",
            r"storage (is )?full|out of storage|not enough storage|running out of (space|storage)",
            r"clean ?up|declutter|cleaner",
        ],
    ),
    "sharing": (
        "Sharing albums & photos with other people",
        "Can I share a folder with one link, at full quality, with anyone?",
        [
            r"shared? albums?",
            r"shared library",
            r"\bairdrop\b",
            r"\bshar(e|es|ed|ing)\b",
            r"send(ing)? (the |my |some |a few )?(photos?|pictures?|album)",
            r"\binvit(e|es|ed|ing)\b",
            r"collaborat",
            r"(whatsapp|imessage|messages|text).{0,40}(quality|compress|blurry|low res)",
            r"\bcontributors?\b|\bsubscribers?\b",
        ],
    ),
    "memories": (
        "Memories, featured photos, resurfacing the past",
        "Does the app bring the good stuff back without being asked?",
        [
            r"\bmemor(y|ies)\b",
            r"featured photos?",
            r"for you\b",
            r"slideshow",
            r"photo ?shuffle",
            r"on this day|throwback|flashback|year ago",
            r"recap|highlights?|montage|movie",
            r"widgets?",
            r"\bresurfac",
        ],
    ),
    "ai_features": (
        "AI: smart albums, recognition, clean-up, suggestions",
        "What can AI do for me that I don't have to ask for?",
        [
            r"\bAI\b",
            r"apple intelligence",
            r"clean ?up tool|magic eraser|object removal|remove (people|objects?)",
            r"(face|facial|people|pets?) (recogni|detect|tag|album)|people (&|and) pets|\bfaces?\b",
            r"auto(matic(ally)?)?[- ](sort|organi[sz]|categori[sz]|album|tag)",
            r"\bsmart (albums?|search|suggest)",
            r"suggest(s|ed|ions?)?\b",
            r"machine learning|on-?device",
            r"natural language",
        ],
    ),
    "search": (
        "Search and finding a specific photo",
        "Can I find 'Vietnam sunset' in under three seconds?",
        [
            r"\bsearch(ing|es|ed)?\b",
            r"find(ing)? (a |my |that |the |specific |old )?(photo|picture|image|screenshot)",
            r"can'?t find|couldn'?t find|hard to find|impossible to find",
            r"\btags?\b|\btagging\b|\bkeywords?\b|\bcaptions?\b",
        ],
    ),
    "sync_storage_cloud": (
        "iCloud / sync / backup / storage cost",
        "Will it sync reliably and not hold my photos hostage?",
        [
            r"icloud",
            r"\bsync(s|ed|ing)?\b",
            r"\bback(ed)? ?up\b",
            r"optimi[sz]e storage|originals?\b",
            r"\bupload(s|ed|ing)?\b",
            r"\b(5|50)\s?gb\b|\b(200|2)\s?tb\b|\b\d+\s?(gb|tb)\b",
            r"storage (plan|tier|cost|price)|pay(ing)? for (icloud|storage)",
            r"lock-?in|ecosystem",
        ],
    ),
    "performance_bugs": (
        "Slow, laggy, buggy, crashes, battery",
        "Is it instant on a 50,000-photo library?",
        [
            r"\blag(gy|ging|s)?\b",
            r"\bslow(s|er|ly|ness)?\b",
            r"crash(es|ed|ing)?",
            r"\bbugg?(y|s|ed)?\b|glitch(y|es)?",
            r"freez(e|es|ing)|frozen|stuck|spinner|spinning|hangs?\b|unresponsive|lock ?-?ups?",
            r"battery|overheat|\bhot\b|\bwarm\b",
            r"\bloading\b|takes (forever|ages|so long)",
        ],
    ),
    "redesign_ui": (
        "Interface / redesign / ease of use",
        "Is it obvious without a tutorial?",
        [
            r"redesign|re-design|revamp|overhaul",
            r"\bios ?(18|26)\b",
            r"new (photos? )?(app|layout|design|ui|look|interface|version)",
            r"\bui\b|\bux\b|interface|layout",
            r"\bintuitive|unintuitive|confusing|confused|clunky|cumbersome|convoluted|hidden away|buried",
            r"(bring|go) back|used to be|used to (be|work)|\bold (photos|version|design|layout)\b",
            r"carousel|collections? (view|tab)|\btabs?\b|menu",
            r"easy to use|user[- ]friendly|simple|clean (design|look|interface)",
        ],
    ),
    "sorting_dates_metadata": (
        "Sort order, dates, location, metadata",
        "Can I trust date order and fix wrong dates?",
        [
            r"sort(ed)? by|sort order|\border(ed|ing)?\b|chronolog",
            r"date added|date taken|capture date|creation date",
            r"(edit|change|fix|wrong|incorrect) (the )?(date|time|location|timestamp)",
            r"metadata|exif|geotag|timestamps?",
            r"\brenam(e|ing)\b|file ?names?",
            r"out of order|wrong order|scrambled",
        ],
    ),
    "privacy_security": (
        "Privacy, hidden / locked photos, data use",
        "Can I lock a folder and trust where the data goes?",
        [
            r"privacy|private\b",
            r"hidden (album|folder|photos?)|\bhide\b|hiding",
            r"\block(ed|ing)? (album|folder|photos?|pictures?|down)|face ?id|passcode|\block screen\b.{0,30}photos?",
            r"\btrack(ing|ed|er|ers)?\b|\btelemetry\b",
            r"train(s|ed|ing)? (their |its |the )?(ai|models?)|data (harvest|mining|collection)",
            r"encrypt|e2e|end[- ]to[- ]end|self-?host",
        ],
    ),
    "editing": (
        "Editing tools",
        "Is editing good enough that people don't leave for another app?",
        [
            r"\bedit(s|ing|or|ed)?\b",
            r"\bfilters?\b",
            r"\bcrop(ping)?\b",
            r"non-?destructive|\brevert\b",
            r"\braw\b|proraw|\bhdr\b",
            r"\badjust(ment|ments)?\b|exposure|colou?r grad",
        ],
    ),
    "deletion_data_loss": (
        "Accidental deletion, missing or lost photos",
        "Can I always undo, and nothing ever vanishes?",
        [
            r"recently deleted",
            r"accident(ally|al)",
            r"(lost|losing|loss of) (my |all |the )?(photos?|pictures?|memories|albums?)",
            r"disappear(ed|ing|s)?|vanish(ed|es)?|went missing|missing (photos?|pictures?|albums?)",
            r"\bdata loss\b|corrupt(ed|ion)?",
            r"\bundo\b",
            r"deleted (my |all |the )?(photos?|pictures?)",
        ],
    ),
    "pricing_ads_paywall": (
        "Subscriptions, paywalls, ads, surprise charges",
        "Is the price fair and the paywall honest?",
        [
            r"subscription|subscri(be|bed|bing)",
            r"paywall|pay ?wall",
            r"\bads?\b|advert",
            r"\bscam(s|med)?\b|rip-?off|deceptive|misleading",
            r"charg(e|ed|es|ing)\b",
            r"free trial|trial",
            r"\bcancel(l?ed|l?ing)?\b",
            r"per (week|month|year)|/ ?(week|month|year)|\$\s?\d",
            r"expensive|pricey|overpriced",
            r"refund",
        ],
    ),
    "media_formats_quality": (
        "Live Photos, video, formats, quality loss",
        "Does it keep every pixel, Live Photo and video intact?",
        [
            r"live photos?",
            r"\bvideos?\b|\bclips?\b",
            r"heic|heif|jpe?g|\bformat(s)?\b",
            r"compress(ed|ion|es)?|quality|resolution|lossy",
            r"proraw|\braw\b",
        ],
    ),
    "export_portability": (
        "Getting photos out / import / switching",
        "Can I leave any time with my albums intact?",
        [
            r"\bexport(s|ed|ing)?\b",
            r"\bimport(s|ed|ing)?\b",
            r"\btransfer(s|red|ring)?\b|migrat(e|ed|ion|ing)",
            r"download(ing)? (all|my|everything)",
            r"takeout",
        ],
    ),
}

# ------------------------------------------------------------------ sentiment
# (pattern, flips_on_negation). Contractions are already negative; they never flip.
NEG_CUES = [
    (r"\bhat(e|es|ed|ing)\b", True), (r"\bawful\b", True), (r"\bterrible\b", True), (r"\bhorrible\b", True),
    (r"\bworst\b", True), (r"\buseless\b", True), (r"\bbroken\b", True), (r"\bannoy(ing|ed|s)?\b", True),
    (r"\bfrustrat\w+", True), (r"\bclunky\b", True), (r"\btedious\b", True), (r"\bpainful\b", True),
    (r"\bridiculous\b", True), (r"\bdisappoint\w*", True), (r"\bbugg?y\b", True), (r"\bsucks?\b", True),
    (r"\bgarbage\b", True), (r"\btrash\b", True), (r"\bconfus(ing|ed)\b", True), (r"\bmess(y)?\b", True),
    (r"\bnightmare\b", True), (r"\bimpossible\b", True), (r"\bstupid\b", True), (r"\bwtf\b", True),
    (r"\bnonsense\b", True), (r"\bbloated\b", True), (r"\bruin(ed|s)?\b", True), (r"\bdowngrade\b", True),
    (r"\bworse\b", True), (r"\bregret\w*", True), (r"\bwaste\b", True), (r"\bscam\b", True),
    (r"\bcrash(es|ed|ing)?\b", True), (r"\bstuck\b", True), (r"\blacks?\b|\black of\b", True),
    (r"\blimited\b", True), (r"\btired of\b|\bfed up\b", True), (r"\bunusable\b", True),
    (r"\bcumbersome\b", True), (r"\bconvoluted\b", True), (r"\btoo many\b", True), (r"\bslow\b", True),
    (r"\blaggy?\b", True), (r"\bunintuitive\b", True), (r"\bcluttered\b", True), (r"\bpain\b", True),
    (r"\bproblems?\b|\bissues?\b", True), (r"\bmissing\b", True), (r"\bdisappear\w*", True),
    (r"\bcan'?t\b", False), (r"\bcannot\b", False), (r"\bdoesn'?t (work|let|allow|have|support|show|sync)", False),
    (r"\bwon'?t\b", False), (r"\bno way to\b|\bno option\b|\bno way\b", False), (r"\bunable\b", False),
    (r"\bdon'?t (work|let|allow|have|support)", False), (r"\bnot (possible|working|available|supported)\b", False),
    (r"\bwhy (is|does|can'?t|isn'?t|doesn'?t|won'?t|are|do|would)\b", False),
    (r"\bfailed?\b|\bfails\b", True), (r"\bforce[sd]?\b", True), (r"\bannoying\b", True),
]
POS_CUES = [
    (r"\blov(e|es|ed|ing)\b", True), (r"\bgreat\b", True), (r"\bbest\b", True), (r"\bamazing\b", True),
    (r"\bawesome\b", True), (r"\bperfect(ly)?\b", True), (r"\bfantastic\b", True), (r"\bexcellent\b", True),
    (r"\bwonderful\b", True), (r"\bfavou?rite\b", True), (r"\bgame ?changer\b", True),
    (r"\b(so|super|really|very) easy\b|\beasy to use\b|\beasier\b|\bmakes it easy\b", True),
    (r"\bintuitive\b", True), (r"\bsmooth(ly)?\b", True), (r"\bfast\b|\bquick(ly)?\b|\binstant\b", True),
    (r"\bclean\b", True), (r"\bbeautiful(ly)?\b|\bgorgeous\b", True), (r"\bimpress(ed|ive)\b", True),
    (r"\brecommend\w*", True), (r"\bhandy\b", True), (r"\blife ?saver\b", True), (r"\bnice\b", True),
    (r"\bhelpful\b", True), (r"\buseful\b", True), (r"\bworth (it|every|the)\b", True),
    (r"\baddictive\b|\bsatisfying\b|\bfun\b", True), (r"\bmagic(al)?\b", True),
    (r"\bjust works\b|\bworks (great|well|perfectly|flawlessly|like a charm)\b", False),
    (r"\bthank(s| you)\b", True), (r"\bwow\b", True), (r"\b(really|actually) (good|solid)\b|\bpretty good\b|\bso good\b", True),
    (r"\bsolved?\b", True), (r"\bgood\b", True),
]
REQ_CUES = [
    r"\bwish\b", r"\bshould (be able|let|have|add|allow|really)\b", r"\bwhy (can'?t|isn'?t|doesn'?t|won'?t|couldn'?t)\b",
    r"\bplease (add|make|let|fix|allow|bring)\b", r"\bwould (love|be (nice|great|awesome|cool|amazing|helpful))\b",
    r"\bi'?d (love|like|want|kill for)\b", r"\bif only\b", r"\b(it|they|apple|app|photos|this|that|there) (really )?needs? (to|a|an|better|more|some)\b", r"\bi need (a way|an? (app|option|way|feature))\b",
    r"\bfeature request\b", r"\badd (a|an|the) (option|ability|way|feature|button)\b", r"\bability to\b",
    r"\boption to\b", r"\bneed(s)? a way\b", r"\bwant(ed)? (to be able|a way|an? option)\b",
    r"\bwhy (does|do) (it|apple|they) (not|never)\b", r"\bhope (they|apple|it)\b", r"\bwould like\b",
]
NEGATION = re.compile(r"\b(not|never|no|hardly|barely|isn'?t|wasn'?t|aren'?t|weren'?t|don'?t|doesn'?t|didn'?t|nothing)\b"
                      r"[\w' ]{0,18}$", I)

# A social-media sentence only counts if it (or the sentence before it) is about photos.
PHOTO_TERM = re.compile(r"\bphotos?\b|\balbums?\b|gallery|galleries|camera ?roll|memories|icloud photos|live photo|"
                        r"photo ?library|slidebox|swipewipe|immich|\bente\b|google photos|\bpictures?\b", I)

# Marketing, not opinion: "I built an app...", Show HN, "check it out".
PROMO = re.compile(
    r"^(show|launch) hn|\b(i|we)('ve| have| just| recently)? ?(built|made|created|developed|launched|released|shipped|open-?sourced|"
    r"started building)\b.{0,80}\b(app|tool|extension|project|platform|service|software)\b|"
    r"\bmy (new |latest |own )?(app|startup|project)\b|\bcheck (it |this )?out\b|available (now )?on the app ?store|"
    r"\b(free|download) (to try|on ios|here)\b|\bwaitlist\b|\bbeta (testers?|signup)\b|\bfeedback (is )?(welcome|appreciated)\b",
    I)

_THEME_RE = {t: [re.compile(p, I) for p in pats] for t, (_, _, pats) in THEMES.items()}
_NEG = [(re.compile(p, I), f) for p, f in NEG_CUES]
_POS = [(re.compile(p, I), f) for p, f in POS_CUES]
_REQ = [re.compile(p, I) for p in REQ_CUES]


def themes_in(sentence: str) -> list[str]:
    return [t for t, res in _THEME_RE.items() if any(r.search(sentence) for r in res)]


def polarity(sentence: str) -> tuple[int, int, bool]:
    """Return (negative_score, positive_score, is_request) after negation handling."""
    sentence = re.sub(r"\bloved ones\b", "family", sentence, flags=I)
    neg = pos = 0
    for rx, flips in _NEG:
        for m in rx.finditer(sentence):
            if flips and NEGATION.search(sentence[max(0, m.start() - 22):m.start()]):
                pos += 1
            else:
                neg += 1
    for rx, flips in _POS:
        for m in rx.finditer(sentence):
            if flips and NEGATION.search(sentence[max(0, m.start() - 22):m.start()]):
                neg += 1
            else:
                pos += 1
    if sentence.rstrip().endswith("?"):
        pos = 0   # "What's the best photo app?" is a question, not praise
    req = any(r.search(sentence) for r in _REQ)
    return neg, pos, req
