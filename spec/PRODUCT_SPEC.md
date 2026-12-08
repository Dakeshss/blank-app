# Product spec v0.1: swipe-to-folder photo organiser for iPhone

Working name: **TBD** (see Open decisions). Status: draft for review. Decisions so far: Resurface is in v1; testing on a personal iPhone with a free Apple ID until TestFlight. Evidence behind every requirement is in
`research/reports/FINDINGS.md`. Technical claims marked ⚠️ are **unverified** and must be proven in a prototype
spike (section 9) before they are relied on. I cannot compile or run iOS code from the cloud environment this was
written in; all of section 9 needs a Mac with Xcode and a physical iPhone.

## 1. Pitch

Your camera roll stays the camera roll. This app is a fast lane on top of it: swipe a photo into the right
folder (or a folder inside a folder) in one gesture, from the camera roll itself. Everything it creates is a real
album/folder in Apple Photos, so it syncs, shares and AirDrops like anything else. No copies, no lock-in, no
surprise bills.

Primary user: someone with thousands of unsorted photos who wants trips and projects sorted into a hierarchy
(e.g. `Vietnam › Postable / Digi / Landscapes / Funny`). Secondary: creators who need a "postable" pile.

## 2. Principles (each is a competitor's documented failure)

| Principle | Evidence |
|---|---|
| **Never lose a photo.** | Reviews of Cleanup/Slidebox report wrongly deleted or "lost" photos. |
| **Price before effort.** Show the full price before the first swipe; never throttle sorting. | #1 complaint about swipe apps: $4.99/week, $38 surprise charge, paywall *after* sorting, "1 month of photos per 8 hours". |
| **Work on the real library.** | Slidebox reviewer: "doesn't actually delete stuff from my camera roll; it … puts all my saved ones in a folder". |
| **Stable, boring navigation.** | iOS 18/26 Photos redesign backlash: "harder to find", "muscle memory went out of the window". |
| **Hierarchy is first-class.** | Repeated requests for albums within albums across Apple, Google, Proton. |

## 3. Core loop: Triage

1. Open app → **Unsorted** stack: photos not yet in any user album and not yet reviewed, newest first (toggle: oldest first, by month, by place).
2. Header shows the **Working Folder** (e.g. `Vietnam`). Below the photo: **destination chips** for its sub-folders
   (`Postable`, `Digi`, `Landscapes`, `Funny`).
3. Gestures (defaults; remappable, see Open decisions):
   - **Swipe up** → file into the Working Folder's default album.
   - **Tap one or more chips, then swipe up** → file into those sub-albums (multi-destination: a photo can be `Postable` *and* `Funny`).
   - **Swipe left** → skip (mark reviewed, leave untouched).
   - **Swipe down** → send to **Bin** (staged only; nothing is deleted yet).
   - **Long-press a chip** → drill into deeper levels (`Vietnam › Hanoi › Food`).
4. Haptic + one-line toast with **Undo** after every action; unlimited undo within the session.
5. Counter: "412 left · ~6 min at your pace". Resume exactly where you stopped.

Success target: 500 photos sorted into a 2-level hierarchy in under 10 minutes.

## 4. Library model

- **Folders** are Photos collection lists; **albums** are Photos asset collections. Both live in the user's real library, so they sync via iCloud and appear in Apple Photos.
- Filing a photo = adding it to an album. The photo is **never moved or copied**; "All Photos" always still contains it. (iOS has no way to remove a photo from the camera roll other than deleting it, so "Unsorted" is a *view we compute*, not a place.)
- App-local state (SwiftData): reviewed flags, Working Folder, pinned destinations, Bin contents, an **action journal** (every file/skip/bin with timestamp and asset id) powering 30-day undo. Optional CloudKit sync of this state (v1.1).
- ⚠️ Nesting: Apple documents `PHCollectionListChangeRequest` for creating folders and managing child collections. Creating a folder inside a folder and an album inside that folder was **not confirmed** in my research; spike 1.

## 5. Safety model (the trust feature)

- **Bin, not delete.** Swiping down only stages. "Empty Bin" performs one batched delete through PhotoKit, which always shows iOS's own confirmation; there is no documented silent delete. Our Bin also lists exactly what will be removed, with thumbnails.
- Deleted photos land in iOS **Recently Deleted** (30 days), a second safety net. We surface this in the confirm screen.
- ⚠️ Forum reports say on iOS 26.0.1/26.1 `performChanges` delete requests sometimes never show the dialog or call the completion handler. Add a timeout, a clear "nothing was deleted" state, and test on current iOS (spike 2).
- Filing and skipping are non-destructive and fully undoable; the journal can reverse any batch.
- Dry-run onboarding: first 20 swipes show "nothing is deleted or moved" until the user opts in to Bin deletion.

## 6. Features by release

**v1 (MVP, ship to TestFlight)**
- Full-library access onboarding with a clear explanation; folder/album create, rename, nest, reorder.
- Triage stack (photos, Live Photos, videos with tap-to-play), Working Folder, chips, multi-destination, Bin, undo, journal.
- Browse: Years › Months › Folders. Folder tree view with counts.
- Honest pricing screen (section 7).
- Handles iCloud-only originals (show thumbnail, fetch on demand with progress).
- **Resurface (memories-style), decided as a launch requirement.** Scoped to what a third-party app can really build:
  an "On this day" row, a per-folder "Highlights" reel (best shots in `Vietnam`, auto-playing slideshow with music), a
  home-screen widget, and an optional daily notification. Built on-device from capture dates, places, and
  quality/similarity scoring (Vision). Apple's own Memories engine and search are not available to us, so this will
  be simpler than Apple's at launch; the differentiator is that it understands **your folders** (Apple's Memories
  has no concept of `Vietnam › Postable`). ⚠️ I believe newer Vision releases include an image-aesthetics scoring
  request, and that the Photos framework exposes only limited Memory/moment collections; both must be confirmed
  in spike 7 before we commit to the exact feature set.

**v1.1**
- Duplicate / near-duplicate / blurry finder feeding the same swipe UI (Vision feature prints).
- Resurface upgrades: richer themes (people, pets, trips), shareable highlight videos. ("Apple-quality memories" remains a stretch goal; Apple's engine is not available to third parties.)
- Metadata sync via CloudKit; Share Sheet export of any folder (AirDrop, Messages, Files) at full quality.

**Later / needs research**
- Sharing links and collaborative folders. ⚠️ Whether third-party apps can create or write to iCloud *Shared Albums* is unverified; we may have to run our own link-based sharing.
- Private space for sensitive photos (e.g. work or patient images mixed with family photos), implemented via our own lock rather than relying on Apple's Hidden album. Needs a privacy/legal review.
- On-device semantic search; Mac companion; iPad.

## 7. Business model (hypothesis to test, not a decision)

- **Free forever:** unlimited triage, unlimited folders/albums, undo, Bin. No time or photo-count throttle.
- **Pro:** duplicate finder, Resurface widgets, CloudKit state sync, private space. Candidates: ~$24–40/year or ~$60–80 one-time. ⚠️ These numbers are placeholders; test with a paywall experiment before launch.
- Rules: full price and billing period on one screen *before* any swipe; no trial that auto-converts silently; one-tap cancel link inside the app; no fake urgency; never ask for a review immediately after a paywall.

## 8. Technical approach

- SwiftUI, iOS 17+ (open decision), Swift 6. PhotoKit (`PHPhotoLibrary`, `PHAsset`, `PHCollectionList`, `PHAssetCollection`, `PHCachingImageManager`), SwiftData, Vision, WidgetKit.
- **Requires full library access.** In *limited* mode iOS does not let apps create or fetch user albums, so the product cannot work; onboarding must explain this and deep-link to Settings. Never silently degrade.
- Performance budget: first card < 300 ms, 60 fps swiping, smooth on a 50,000-photo library (prefetch next 10 with `PHCachingImageManager`, fetch with `fetchLimit`/predicates, never load all assets into memory).
- Observe library changes with `PHPhotoLibraryChangeObserver` so edits made in Apple Photos appear without relaunch.
- Privacy: all processing on-device; no photo leaves the phone in v1; no third-party analytics SDKs that see photo metadata.
- Testing: unit tests for the journal/undo logic and the Unsorted query; XCUITest for the swipe flow; manual device matrix (iOS current and current-1, small and large libraries, iCloud-optimised storage on/off).

## 9. Prototype spikes (do these before building the full app)

1. **Folders and nesting:** create `Trip` folder → `Postable` album inside → add one asset. Confirm it appears nested in Apple Photos on the same device and on a second device via iCloud. Also create a folder inside a folder.
2. **Delete behaviour on current iOS:** batch-delete 20 assets; record whether the confirmation appears, timing, and failure modes (stalled handler, RAW/DNG, Live Photos).
3. **Scale:** 50k-asset library; measure memory and card latency.
4. **Limited access:** confirm exactly what works and what throws; design the explainer.
5. **Shared albums:** can a third-party app read, write, or create iCloud Shared Albums? Decides the sharing roadmap.
7. **Resurface feasibility:** does Vision's aesthetics scoring exist on our minimum iOS and run fast enough on-device for 50k photos (score lazily, cache in SwiftData)? What does PhotoKit expose of Apple's own memories/moments, if anything?
6. **Unsorted query:** efficient "in no user album" computation (likely by iterating user collections once and subtracting) on a large library.

Exit criterion: all of 1–3 pass (and 7 passes or is descoped); otherwise the architecture changes (e.g. own library mirror) and this spec is revised.

## 10. Metrics

Time-to-first-filed-photo < 60 s from install · median time to sort 500 photos < 10 min · D7 retention ≥ 25% · App Store 1–2★ reviews mentioning billing/charges ≈ 0 · zero reported lost photos.

## 11. Competitive position

Crowded: swipe-to-clean (Swipewipe, Clever Cleaner, Cleaner Kit, Picnic). Small: swipe-to-album (Slidebox, flat albums). Emerging: AlbumSleek, Furiwake (brand new, unverified). Open: swipe + nested folders + camera-roll-first + trust. None of this is hard to copy; the durable advantages are execution quality, trust, and retention. A same-day Apple acquisition is not something to plan around: Slidebox has held this niche for ten years without one. Build for the person who uses it every week.

## 12. Open decisions for you

1. **Gesture map:** up = file; left = skip; down = Bin. Do you want right = favourite, or "keep + file to Working Folder"?
2. **Minimum iOS** (17 vs 18 vs 26) and whether iPad is in scope.
3. **Name** and App Store category (Photo & Video vs Productivity).
4. **Pricing:** subscription vs one-time vs both.
5. **Do you have a Mac with Xcode and an Apple Developer account ($99/yr)?** Without a Mac I can write the Swift code but nobody can compile or test it, and TestFlight needs the account.
6. ~~Scope of v1: is Resurface a launch requirement?~~ **Decided: yes, in v1** (scoped as above). Cost: v1 is larger; the MVP timeline should be sized with spike 7's result.

## Sources

- [PHCollectionListChangeRequest](https://developer.apple.com/documentation/photos/phcollectionlistchangerequest.md) · [PHAssetCollectionChangeRequest](https://developer.apple.com/documentation/photos/phassetcollectionchangerequest.md) · [Requesting changes to the photo library](https://developer.apple.com/documentation/photokit/requesting-changes-to-the-photo-library.md)
- [PHAuthorizationStatus.limited](https://developer.apple.com/documentation/photos/phauthorizationstatus/limited.md) · [WWDC20: Handle the limited photos library](https://developer.apple.com/videos/play/wwdc2020/10641/)
- Delete-dialog bug reports: [iOS 26 thread](https://developer.apple.com/forums/thread/806349) · [48MP DNG thread](https://developer.apple.com/forums/thread/840122)
