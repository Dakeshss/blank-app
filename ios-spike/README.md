# Photo spike app

Runs the feasibility checks in `spec/PRODUCT_SPEC.md` section 9 on your own iPhone. About 15 minutes of setup, then each
spike is one tap.

**Not compiled yet.** It was written without Xcode. Expect a few compile errors on first build; paste them to Claude.

## Safety
- Only creates/deletes items it names `ZZ Spike…` and 20 colored-square test photos it generates itself.
- Never modifies, moves or deletes your real photos. Spike 5 only *reads* shared albums.
- The test folders/albums sync to iCloud like any album. Tap **Cleanup** when finished (removes only `ZZ Spike…`).

## Setup (Mac with Xcode, free)
1. Install Xcode from the Mac App Store. Open it, Settings › Accounts, sign in with your Apple ID (free).
2. File › New › Project › iOS › **App**. Product name `PhotoSpike`, Interface **SwiftUI**, Language **Swift**. Pick a Team: your *Personal Team*.
3. Delete the generated `PhotoSpikeApp.swift` and `ContentView.swift`. Drag in `SpikeApp.swift` and `SpikeRunner.swift` from this folder (tick *Copy items*).
4. Target › **Build Settings**: search "Swift Language Version" and set **Swift 5** (avoids strict-concurrency errors).
5. Target › **Info** tab › add two keys (any text):
   - `Privacy - Photo Library Usage Description`
   - `Privacy - Photo Library Additions Usage Description`
6. On the iPhone: Settings › Privacy & Security › **Developer Mode** on (restarts the phone). Plug it in, trust the Mac.
7. Choose your iPhone as the run destination and press Run. First launch: Settings › General › VPN & Device Management › trust your developer certificate.
   (Free accounts: the app expires after 7 days; just press Run again.)

## Run order
Spike 0 (grant **Full Access** when asked) → 1 → check Apple Photos by eye → 2 (tap Delete when iOS asks) → 3 → 5 → 6 → 7 → **Cleanup**.
Then change this app's access to *Selected Photos* in iPhone Settings and rerun 0 and 1 (spike 4).
Tap **Copy log** after each and paste it to Claude, plus anything you saw by eye.

Simulator is OK for a quick compile check, but results that matter (iCloud sync, delete dialog, shared albums, speed on a real
library) only count on a physical iPhone.
