// SpikeRunner.swift: runs the feasibility checks from spec/PRODUCT_SPEC.md section 9.
//
// ⚠️ Written in a Linux cloud sandbox and NEVER COMPILED. API names come from memory plus Apple's docs.
// If Xcode flags a signature, fix it: a compile error is itself a useful spike result, so log it.
// Safety: this code only creates/deletes things named "ZZ Spike…" or colored-square test photos it makes itself.
// It never modifies, moves or deletes any of your real photos, and never writes to shared albums.

import Photos
import SwiftUI
import UIKit
import Vision

final class Box<T>: @unchecked Sendable {
    var value: T
    init(_ value: T) { self.value = value }
}

/// Returns nil if `op` has not finished after `seconds` (the op keeps running; it is not cancelled).
func withTimeout<T: Sendable>(_ seconds: Double, _ op: @escaping @Sendable () async throws -> T) async throws -> T? {
    try await withCheckedThrowingContinuation { cont in
        let lock = NSLock()
        var resumed = false
        func finish(_ r: Result<T?, Error>) {
            lock.lock(); defer { lock.unlock() }
            if resumed { return }
            resumed = true
            cont.resume(with: r)
        }
        Task { do { finish(.success(try await op())) } catch { finish(.failure(error)) } }
        Task { try? await Task.sleep(for: .seconds(seconds)); finish(.success(nil)) }
    }
}

@MainActor
final class SpikeRunner: ObservableObject {
    @Published var log = "Tap a spike. Results appear here; use “Copy log” and paste it back to Claude.\n"
    @Published var running = false
    private let prefix = "ZZ Spike"

    private func say(_ s: String) { log += s + "\n"; print(s) }

    private func run(_ title: String, _ body: @escaping () async throws -> Void) {
        guard !running else { return }
        running = true
        say("\n== \(title)   [iOS \(UIDevice.current.systemVersion), \(UIDevice.current.model)]")
        Task {
            do { try await body() } catch {
                let e = error as NSError
                say("   ✗ ERROR: \(error)  (domain \(e.domain), code \(e.code))")
            }
            running = false
        }
    }

    // MARK: Spike 0 / 4: access level (limited vs full)
    func spike0Access() {
        run("Spike 0/4: access level") {
            let s = await PHPhotoLibrary.requestAuthorization(for: .readWrite)
            self.say("   authorization = \(s.rawValue)  (3 = full, 4 = limited, 2 = denied)")
            let images = PHAsset.fetchAssets(with: .image, options: nil).count
            let videos = PHAsset.fetchAssets(with: .video, options: nil).count
            self.say("   visible assets: \(images) images, \(videos) videos")
            self.say("   To test LIMITED: iPhone Settings > this app > Photos > Selected Photos, then run Spike 1 and note what fails.")
        }
    }

    // MARK: Spike 1: folder > folder > album > asset
    func spike1Nesting() {
        run("Spike 1: nested folders") {
            let opt = PHFetchOptions(); opt.fetchLimit = 1
            guard let asset = PHAsset.fetchAssets(with: .image, options: opt).firstObject else {
                self.say("   no image in library to file"); return
            }
            try await PHPhotoLibrary.shared().performChanges {
                let top = PHCollectionListChangeRequest.creationRequestForCollectionList(withTitle: "\(self.prefix) Trip")
                let sub = PHCollectionListChangeRequest.creationRequestForCollectionList(withTitle: "\(self.prefix) Hanoi")
                let album = PHAssetCollectionChangeRequest.creationRequestForAssetCollection(withTitle: "\(self.prefix) Postable")
                album.addAssets([asset] as NSArray)
                sub.addChildCollections([album.placeholderForCreatedAssetCollection] as NSArray)
                top.addChildCollections([sub.placeholderForCreatedCollectionList] as NSArray)
            }
            self.say("   performChanges succeeded. Walking the tree PhotoKit reports:")
            let tops = PHCollectionList.fetchTopLevelUserCollections(with: nil)
            tops.enumerateObjects { c, _, _ in
                if (c.localizedTitle ?? "").hasPrefix(self.prefix) { self.dump(c, depth: 1) }
            }
            self.say("   NOW CHECK BY EYE: Photos app > Albums > \"\(self.prefix) Trip\": is Hanoi inside it, and Postable inside Hanoi, with 1 photo?")
            self.say("   Then check a second device on the same iCloud after a few minutes. Run Cleanup afterwards.")
        }
    }

    private func dump(_ c: PHCollection, depth: Int) {
        var line = String(repeating: "  ", count: depth + 1) + "• " + (c.localizedTitle ?? "?")
        if let a = c as? PHAssetCollection { line += "  [album, \(PHAsset.fetchAssets(in: a, options: nil).count) assets]" }
        if c is PHCollectionList { line += "  [folder]" }
        say(line)
        if let l = c as? PHCollectionList {
            PHCollectionList.fetchCollections(in: l, options: nil).enumerateObjects { k, _, _ in self.dump(k, depth: depth + 1) }
        }
    }

    func cleanup() {
        run("Cleanup: remove \"\(prefix)…\" folders and albums (photos untouched)") {
            var lists: [PHCollectionList] = []
            var albums: [PHAssetCollection] = []
            func walk(_ c: PHCollection) {
                if let l = c as? PHCollectionList {
                    PHCollectionList.fetchCollections(in: l, options: nil).enumerateObjects { k, _, _ in walk(k) }
                    lists.append(l)
                } else if let a = c as? PHAssetCollection { albums.append(a) }
            }
            PHCollectionList.fetchTopLevelUserCollections(with: nil).enumerateObjects { c, _, _ in
                if (c.localizedTitle ?? "").hasPrefix(self.prefix) { walk(c) }
            }
            self.say("   found \(lists.count) folders, \(albums.count) albums to remove")
            guard !lists.isEmpty || !albums.isEmpty else { return }
            try await PHPhotoLibrary.shared().performChanges {
                PHAssetCollectionChangeRequest.deleteAssetCollections(albums as NSArray)
                PHCollectionListChangeRequest.deleteCollectionLists(lists as NSArray)
            }
            self.say("   done")
        }
    }

    // MARK: Spike 2: delete behaviour (only deletes its own test photos)
    nonisolated static func testImage(_ i: Int) -> UIImage {
        let size = CGSize(width: 300, height: 300)
        return UIGraphicsImageRenderer(size: size).image { ctx in
            UIColor(hue: CGFloat(i % 20) / 20, saturation: 0.7, brightness: 0.9, alpha: 1).setFill()
            ctx.fill(CGRect(origin: .zero, size: size))
            ("SPIKE \(i)" as NSString).draw(at: CGPoint(x: 90, y: 130), withAttributes: [.font: UIFont.boldSystemFont(ofSize: 28)])
        }
    }

    func spike2Delete() {
        run("Spike 2: delete confirmation + completion handler") {
            let ids = Box<[String]>([])
            try await PHPhotoLibrary.shared().performChanges {
                for i in 0..<20 {
                    let r = PHAssetChangeRequest.creationRequestForAsset(from: SpikeRunner.testImage(i))
                    if let p = r.placeholderForCreatedAsset { ids.value.append(p.localIdentifier) }
                }
            }
            let fetched = PHAsset.fetchAssets(withLocalIdentifiers: ids.value, options: nil)
            var arr: [PHAsset] = []
            fetched.enumerateObjects { a, _, _ in arr.append(a) }
            self.say("   created \(arr.count) colored-square test photos (they are in your library now).")
            self.say("   Requesting delete. iOS SHOULD show a Delete confirmation; tap Delete. Waiting up to 90 s…")
            let start = Date()
            let done = try await withTimeout(90) {
                try await PHPhotoLibrary.shared().performChanges { PHAssetChangeRequest.deleteAssets(arr as NSArray) }
            }
            let secs = String(format: "%.1f", Date().timeIntervalSince(start))
            if done == nil {
                self.say("   ✗ completion handler did NOT fire in 90 s. Did a dialog appear? (matches iOS 26 forum reports). Test photos remain; delete the colored squares by hand.")
            } else {
                self.say("   ✓ completion fired after \(secs) s. Record: did the dialog appear, and did you have to tap Delete?")
            }
        }
    }

    // MARK: Spike 3: scale (read-only)
    func spike3Scale() {
        run("Spike 3: scale (read-only)") {
            let t0 = Date()
            let total = PHAsset.fetchAssets(with: nil).count
            self.say("   total assets: \(total); count took \(Int(Date().timeIntervalSince(t0) * 1000)) ms")
            let opt = PHFetchOptions()
            opt.sortDescriptors = [NSSortDescriptor(key: "creationDate", ascending: false)]
            opt.fetchLimit = 100
            let t1 = Date()
            let recent = PHAsset.fetchAssets(with: .image, options: opt)
            self.say("   newest-100 fetch: \(Int(Date().timeIntervalSince(t1) * 1000)) ms (\(recent.count) assets)")
            let mgr = PHCachingImageManager()
            var times: [Double] = []
            for i in 0..<recent.count {
                let t = Date()
                _ = await self.thumb(recent.object(at: i), side: 600, manager: mgr)
                times.append(Date().timeIntervalSince(t) * 1000)
            }
            guard !times.isEmpty else { return }
            times.sort()
            self.say(String(format: "   600px thumbnail latency over %d photos: median %.0f ms, p95 %.0f ms, max %.0f ms", times.count, times[times.count / 2], times[Int(Double(times.count) * 0.95)], times.last!))
            self.say("   Target: first card < 300 ms. Also watch Xcode's Memory gauge while this runs.")
        }
    }

    private func thumb(_ asset: PHAsset, side: CGFloat, manager: PHImageManager = .default()) async -> UIImage? {
        await withCheckedContinuation { c in
            let o = PHImageRequestOptions()
            o.deliveryMode = .highQualityFormat
            o.isNetworkAccessAllowed = true
            o.resizeMode = .fast
            manager.requestImage(for: asset, targetSize: CGSize(width: side, height: side), contentMode: .aspectFit, options: o) { img, info in
                if (info?[PHImageResultIsDegradedKey] as? Bool) == true { return }
                c.resume(returning: img)
            }
        }
    }

    // MARK: Spike 5: shared albums (READ-ONLY. Never writes to a shared album)
    func spike5Shared() {
        run("Spike 5: iCloud Shared Albums (read-only probe)") {
            let shared = PHAssetCollection.fetchAssetCollections(with: .album, subtype: .albumCloudShared, options: nil)
            self.say("   shared albums visible to this app: \(shared.count)")
            shared.enumerateObjects { a, _, _ in
                self.say("   • \(a.localizedTitle ?? "?")  addContent=\(a.canPerform(.addContent))  removeContent=\(a.canPerform(.removeContent))  delete=\(a.canPerform(.delete))")
            }
            self.say("   If count is 0 but you own shared albums in Photos, third-party apps likely cannot see them. Record that.")
        }
    }

    // MARK: Spike 6: "Unsorted" = in no user album (read-only)
    func spike6Unsorted() {
        run("Spike 6: Unsorted query (read-only)") {
            let t0 = Date()
            var filed = Set<String>()
            func walk(_ c: PHCollection) {
                if let l = c as? PHCollectionList {
                    PHCollectionList.fetchCollections(in: l, options: nil).enumerateObjects { k, _, _ in walk(k) }
                } else if let a = c as? PHAssetCollection {
                    PHAsset.fetchAssets(in: a, options: nil).enumerateObjects { x, _, _ in filed.insert(x.localIdentifier) }
                }
            }
            PHCollectionList.fetchTopLevelUserCollections(with: nil).enumerateObjects { c, _, _ in walk(c) }
            let total = PHAsset.fetchAssets(with: nil).count
            let secs = String(format: "%.2f", Date().timeIntervalSince(t0))
            self.say("   total \(total), in a user album \(filed.count), unsorted ≈ \(total - filed.count); took \(secs) s")
            self.say("   (if > ~2 s on a big library we need an incremental index)")
        }
    }

    // MARK: Spike 7: Resurface feasibility: Vision aesthetics scoring speed (read-only)
    func spike7Aesthetics() {
        run("Spike 7: on-device quality scoring for Resurface") {
            let opt = PHFetchOptions()
            opt.sortDescriptors = [NSSortDescriptor(key: "creationDate", ascending: false)]
            opt.fetchLimit = 40
            let imgs = PHAsset.fetchAssets(with: .image, options: opt)
            if #available(iOS 18.0, *) {
                var times: [Double] = []
                var scores: [Float] = []
                for i in 0..<imgs.count {
                    guard let ui = await self.thumb(imgs.object(at: i), side: 512), let cg = ui.cgImage else { continue }
                    let t = Date()
                    let obs = try await CalculateImageAestheticsScoresRequest().perform(on: cg)
                    times.append(Date().timeIntervalSince(t) * 1000)
                    scores.append(obs.overallScore)
                }
                guard !times.isEmpty else { self.say("   no images scored"); return }
                self.say(String(format: "   scored %d photos: avg %.0f ms each; scores min %.2f max %.2f", times.count, times.reduce(0, +) / Double(times.count), scores.min()!, scores.max()!))
                self.say("   50,000 photos at that speed ≈ \(Int(times.reduce(0, +) / Double(times.count) * 50_000 / 60_000)) min of background work (score lazily, cache results).")
                self.say("   CHECK BY EYE: do the highest/lowest scores match your sense of best/worst shots?")
            } else {
                self.say("   iOS < 18: aesthetics scoring unavailable; Resurface would need a different quality signal.")
            }
            let memories = PHAssetCollection.fetchAssetCollections(with: .moment, subtype: .any, options: nil)
            self.say("   PhotoKit .moment collections visible: \(memories.count) (record whether Apple's Memories are exposed at all)")
        }
    }
}
