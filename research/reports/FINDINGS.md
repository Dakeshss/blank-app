# Findings: iPhone photo galleries (curated by reading the evidence)

Source data: 5,176 tagged sentences from 2,193 App Store reviews (competitors), ~2,200 Reddit posts/comments
(15 of 166 planned searches; PullPush rate-limited the rest), 880 Hacker News items, 158 YouTube videos
(titles only, no comments). Auto-generated stats are in `REPORT.md`; **this file is what I verified by reading quotes.**
Keyword tagging is directional only: in the Reddit sample roughly half of "Apple Photos" matches were off-topic,
so I used the counts to find evidence and then read it. Dates are post dates.

## 1. Does this app already exist?

| Idea | Already exists? | Who |
|---|---|---|
| Swipe to delete / keep | **Yes, crowded** | Swipewipe (106k ratings), Clever Cleaner (86k), Cleaner Kit (358k), Picnic, Photo & Video Cleaner: Slider, PickBox, SwipeNow, Swibum |
| Swipe to file into an album | **Yes, small** | Slidebox (16.8k ratings, since 2015, flat albums), Swipe: Photos & Videos (8 ratings, abandoned 2023), Furiwake (new, 0 ratings, unverified) |
| Nested folders | **Mostly no** | AlbumSleek (new, 0 ratings) auto-groups albums into folders; HashPhotos / Utiful have folders but are not swipe-first |
| Swipe + nested folders + camera-roll-first + memories | **No app found** | This is the gap |

## 2. What people hate (evidence)

**Apple Photos redesign (iOS 18, still in iOS 26)**
- "Absolutely hate the iOS 18 Photos app." (r/apple, 2024-07)
- "…the newly released 'Redesigned Photos App for iOS 18' that is objectively an abomination with regards to UX." (r/narwhalapp, 2025-02)
- "Am I the only one who still finds the iOS 26 Photos app cluttered?" (r/ios26beta, 2025-09)
- "Without proper tab bar, navigation in Photos … is more cumbersome and muscle memory went out of the window because the new interface constantly changes." (r/ios, 2026-01)
- "everything suddenly felt harder to find compared to before" (r/TechNook, 2026-05)
- Counter-signal: one user likes the iOS 26 "Library / Collections" toggle ("feels much easier to find photos now", 2026-04).

**Albums / folders**
- Nested albums are asked for across gallery apps, not just Apple's (so the demand is real but not Apple-specific):
  "Is there a photos app that has folders/albums within albums? … It's not a feature in Google Photos and it's super annoying." (r/AndroidQuestions, 2026-05);
  "albums within albums within albums: 'family' -> 'birthday' -> 'Jean' / 'Paul'" (r/ProtonDrive, 2025-05).
- "after the new update there is no option to see all photos in a folder without clicking on all individual albums" (r/ios, 2024-11)
- "There used to be an option to HIDE a photo from camera roll AND move it to album." (r/ios, 2024-09)
- Slidebox reviewer: "Sorting photos into albums in the native Photos app on iOS was really irritating and time-consuming." (App Store, 2019)

**Camera roll as one undifferentiated pile**
- "…patient photos lived in the same camera roll as my kids, all syncing to iCloud Photos together." (r/VetTech, 2026-08)
- "handing my phone to someone to show them one photo, and quietly praying they didn't swipe." (r/AppGiveaway, 2026-08)
- "useless AI suggestions cluttering-out actually useful functionality" (r/ios, 2025-08)

**Sharing / iCloud**
- "creating a new shared album or adding media seems to force the files to count directly against my available iCloud storage" (r/iOSBeta, 2026-06)
- "Cannot join a Shared Album in iOS 18" (r/ios, 2024-09)
- Wishlist: shared-album expiry, Android/Windows participation, access requests, richer link previews (r/apple, 2026-06)
- "I Regret the Blood Pact I Have Made with iCloud Photos" (HN, 2026-03); "you can only download 1000 photos from icloud at once" (Reddit, 2026-01)

## 3. What people hate about the swipe apps (the people you must beat)

- **Predatory pricing is the #1 complaint by volume.** "Predatory Subscription Service + Deletes Negative Reviews" (Swipewipe, 2024-12); "$4.99/week premium plan" (Swipewipe, 2024-01); "a charge of $38 that I didn't agree to" (Cleanup, 2022); "free… after downloading, you have to pay… I call that a scam" (Cleanup, 2021); paywall appears only *after* you finish sorting (Cleanup/Slidebox).
- **Artificial limits:** "needing to buy a subscription to go through more than one month of pictures every 8 hours" (Swipewipe).
- **Data loss / distrust:** "it deleted a bunch of my pictures that weren't duplicates" (Cleanup, 2022); "I've LOST huge amo[unts]…" (Slidebox, 1★, 2025-07). Both are single reviews: a signal, not a rate.
- **Doesn't match the phone's reality:** "doesn't actually delete stuff from my camera roll; it deletes it from the app and puts all my saved ones in a folder" (Slidebox); can't swipe-trash photos already favourited (Slidebox).
- **Missing organisation:** "wish there was a way to add each photo to multiple albums without … going in to that one photo" (Slidebox, 2019); "swipe tags/keywords onto photos instead of putting them in separate folders" (Slidebox, 2018); "start at the beginning of my photo collecting journey and work my way up to present day" (Slidebox, 2022).
- Perf: "Images, when swiping after a few minutes, get blurry and the operation system starts getting slow" (Swipewipe).

## 4. What people love (keep / copy)

- **Speed of triage:** "took me days and sometimes weeks… for the first time I've managed to delete/organize my pics/videos in 2 days." (Slidebox, 5★, 2021). A 2025 Slidebox reviewer has "organized over 17k photos with this app" but rates it 2★ because premium keeps expiring. Swipe sorting itself is validated; the business model is what annoys people.
- **Ease:** "extremely easy to use, highly user friendly" (App Store, 2024).
- **Shared albums:** valued, and the iOS 26 wishlist is mostly about making them better (easier invites, expiry, Android/Windows participation; r/iphone and r/iOSBeta, 2026-06). I have no strong *praise* quote for Apple's current sharing; evidence here is wishlist-shaped.
- **Search / collections that surface things:** an iOS 18 user: "Pinned collections at the top… The good thing about pinned collections is that you can also select what you want at the front and center of searching" (r/iphone, 2024-09). Another likes the iOS 26 Library/Collections toggle (2026-04).
- **Memories:** I found no strong praise *or* complaint in this sample, so I cannot back "people love Memories" with data here. Photo Shuffle customization is the main request (r/iOSBeta, 2026-06).

## 5. Product implications (hypotheses from the evidence, not facts)

1. Core loop: swipe up / tap a destination → nested folder in ≤ 2 gestures, working on the **real camera roll** (no copy that diverges from Photos).
2. Never lose a photo: soft delete, undo for 30+ days, a clear "this only moves/files, nothing leaves your library" mode. Trust is the swipe apps' weak spot.
3. **Honest pricing:** show price before sorting begins, no per-session throttling. Most competitor 1★ reviews are about this.
4. Multi-destination filing (a photo in "Vietnam › Postable" *and* "Funny").
5. Stable, boring navigation (fixed tab bar). The redesign backlash is a real opening.
6. Private spaces for sensitive photos (work/patient vs family), a repeated unmet need.
7. Technical to verify in Xcode: Photos framework (PhotoKit) exposes folders (`PHCollectionList`) and album changes, so filing could write into the user's real library and sync via iCloud. Needs a Mac and a device test; untested here.

## 6. Limits

- Reddit: 15 of 166 searches (archive throttled); r/photography-style noise remains.
- No YouTube comments (needs a free `YOUTUBE_API_KEY`); video list only.
- Apple Photos has no App Store reviews; its criticism is Reddit/HN only.
- Review feed coverage is uneven (e.g. Slidebox 63 reviews, Swipewipe 294, Photos 0).
- Posters skew to power users and the annoyed.
