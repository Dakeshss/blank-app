"""Every knob for the research bot lives here. Edit, then re-run `python run.py all`.

The goal of the bot: find out what people hate and love about iPhone photo
galleries (Apple Photos first, then competitors) so the new app can fix the
hate and keep the love.
"""

# How far back to look for Reddit / Hacker News posts (years).
LOOKBACK_YEARS = 2.5

# ---------------------------------------------------------------- App Store
# Known competitors (App Store trackId). Verified via the iTunes lookup API.
SEED_APPS = {
    "Google Photos": 962194608,
    "Amazon Photos": 621574163,
    "Slidebox": 984305203,
    "Swipewipe": 1583884012,
    "Cleanup": 1510944943,
    "Clever Cleaner": 1666645584,
    "Photo Cleaner": 6473627334,
    "Photo & Video Cleaner: Slider": 6444738335,
    "Flickr": 328407587,
    "Lightroom": 878783582,
    "Photomator": 1444636541,
    "Ente Photos": 1542026904,
    "Immich": 1613945652,
}

# Extra apps are discovered by searching the App Store with these terms.
DISCOVERY_QUERIES = [
    "photo organizer",
    "swipe to sort photos",
    "photo albums organizer",
    "camera roll organizer",
    "gallery app",
    "photo manager",
    "photo sorter",
]
DISCOVERY_MIN_RATINGS = 500
MAX_REVIEW_APPS = 18
# Discovered by search but not photo-gallery products (colouring book, general cloud drive).
EXCLUDE_APPS = {"Gallery: Coloring book & decor", "Google Drive"}

# The public review feed is patchy: some countries/apps return nothing.
# We try all of these and report real coverage per app.
REVIEW_COUNTRIES = ["us", "gb", "au", "ca", "ie", "nz", "in", "sg", "za"]
REVIEW_PAGES = 10          # feed max is 10 pages x 50 reviews per country
REVIEW_SORTS = ["mostrecent", "mosthelpful"]

# ------------------------------------------------------------------- Reddit
# Reddit blocks datacenter IPs, so we read the public PullPush archive.
REDDIT_QUERIES = [
    "photos app organize",
    "camera roll organize",
    "camera roll messy",
    "photos app albums annoying",
    "iphone photos folders",
    "nested albums iphone",
    "move photos to album",
    "add to album tedious",
    "shared album problems",
    "shared albums limit",
    "shared library photos",
    "photos memories feature",
    "featured photos",
    "photos app redesign",
    "ios 18 photos app",
    "ios 26 photos app",
    "photos app alternative",
    "best gallery app iphone",
    "swipe to sort photos",
    "tinder style photos",
    "photo organizer app",
    "slidebox",
    "swipewipe",
    "google photos vs apple photos",
    "duplicate photos iphone",
    "screenshots camera roll",
    "iphone storage full photos",
    "photos app search",
    "recently deleted photos",
    "hidden album photos",
    "airdrop photos quality",
    "icloud photos sync stuck",
    "apple intelligence photos clean up",
    "immich ios app",
    "ente photos",
]
# A few queries are repeated inside these subreddits for denser coverage.
REDDIT_SUBS = ["iphone", "ios", "apple", "applehelp", "photography", "ipad", "googlephotos", "immich"]
REDDIT_SUB_QUERIES = [
    "photos app",
    "albums",
    "organize photos",
    "photo app alternative",
    "memories",
    "shared album",
]

# ------------------------------------------------------------- Hacker News
HN_QUERIES = [
    "iphone photos app",
    "apple photos organize",
    "photo organizer ios",
    "swipe photos app",
    "google photos alternative",
    "immich",
    "apple photos albums",
    "icloud photos",
]

# ----------------------------------------------------------------- YouTube
# Videos that critique / review / compare photo apps. Without a
# YOUTUBE_API_KEY we only get video metadata (title, channel, views).
# With one we also pull top comments, which is where viewers vent.
YOUTUBE_QUERIES = [
    "iPhone Photos app problems",
    "iPhone Photos app review",
    "iOS 18 Photos app redesign",
    "iOS 26 Photos app",
    "best photo gallery app iPhone",
    "Apple Photos alternative",
    "Google Photos vs Apple Photos",
    "how to organize iPhone photos",
    "iPhone camera roll organize albums",
    "Slidebox review",
    "swipe photo cleaner app review",
    "iCloud shared album problems",
    "Apple Photos memories",
    "Immich iPhone app review",
    "Ente Photos review",
    "worst Apple app Photos",
]
YOUTUBE_RESULTS_PER_QUERY = 12
YOUTUBE_COMMENT_VIDEOS = 40       # videos to pull comments from (API mode)
YOUTUBE_COMMENTS_PER_VIDEO = 150

# --------------------------------------------------- Who is a text talking about?
# First match wins; order matters (specific brands before generic Apple Photos).
SUBJECT_PATTERNS = [
    ("slidebox", r"slidebox"),
    ("swipewipe", r"swipe ?wipe"),
    ("gemini_photos", r"gemini photos"),
    ("cleanup_apps", r"clever ?clean|cleanup:|clean ?my ?phone|photo cleaner|cleaner app"),
    ("google_photos", r"google photos|gphotos"),
    ("amazon_photos", r"amazon photos"),
    ("immich", r"immich"),
    ("ente", r"\bente\b"),
    ("flickr", r"flickr"),
    ("lightroom", r"lightroom"),
    ("photomator", r"photomator|pixelmator"),
    ("onedrive", r"onedrive"),
    ("apple_photos", r"apple photos|photos app|iphone photos|ios photos|icloud photos|camera roll|"
                     r"iphone gallery|native photos|stock photos|shared albums?|photos on (my )?iphone|"
                     r"apple.{0,10}memories|ios ?(18|26).{0,20}photos"),
]

# Subjects that count as "the incumbent we want to beat".
INCUMBENT_SUBJECTS = {"apple_photos"}
# Subjects that are swipe-to-sort / cleaner apps (our closest direct competitors).
SWIPE_SUBJECTS = {"slidebox", "swipewipe", "gemini_photos", "cleanup_apps"}
