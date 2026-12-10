# RhythmDesk · 鼓谱工作台

- `RhythmDesk-Win11/` — Windows 11 edition: `RhythmDesk.exe` opens `RhythmDesk.html` in Edge. Readable sources in `RhythmDesk-Win11/source/ui`; `source/build_ui.py` rebuilds the page and `source/build_web.py` the iPhone web, offline and home-screen packages.
- `android/` — Android edition: the signed APK and `index.html`, the editor page packed as `assets/index.html` in the APK. `android/source/` holds its Android-only page parts (app module, six help entries, storage and inbox bridge); `tools/build_android_page.py` assembles the page from them and the shared sources. `android/shell/src/` holds the Java source of the shell classes added since 1.73 (`classes2.dex`: the receiving activity, and since 1.74 the share bridge), `android/shell/test/` a desktop-JVM check of the share file provider; the original shell `classes.dex` is unchanged.
- `ios/` — iOS edition (since 1.75, test build): `RhythmDesk-iOS-1.78.ipa` (unsigned, for sideloading) and `index.html`, the editor page bundled in the app. `ios/source/` holds its iOS-only page parts (six help entries and the share/open bridge); `tools/build_ios_page.py` assembles the page from them and the shared sources. `ios/app/` is the Swift app (a WKWebView around the page) with its XcodeGen spec; `.github/workflows/ios.yml` builds the .ipa on a GitHub macOS runner.
- `releases/` — the current Windows 11 and iPhone packages (`RhythmDesk-Win11-1.78.zip`; `RhythmDesk-iPhone-Web-1.78.zip`, `RhythmDesk-iPhone-Offline-PWA-1.78.zip` and `RhythmDesk-iPhone-Offline-1.78.html`) with `SHA256SUMS.txt` (which also lists the APK and the .ipa); the APK is in `android/`, the .ipa in `ios/`.
- `tools/` — the per-release patch lists (`patch160.py` … `patch168.py`, `patch171.py` … `patch178.py`), Android and iOS page builds (`build_android_page.py`, `build_ios_page.py`), shell class build (`build_inbox.py`), binary manifest writer (`android_manifest.py`), APK repack, signing, verification and handoff-document scripts.
- `docs/RhythmDesk-交接文档-1.59至1.78.txt` — developer handoff (Chinese): every request so far, what changed for each, and before/after code for every changed passage.
- `docs/RhythmDesk-handoff-1.78.md` — continuation record in the format of the 1.70 record (what changed, deliverables, retests), with the 1.77, 1.76, 1.75, 1.74, 1.73, 1.72, 1.71 and 1.70 records appended.

The Android signing key is kept outside this repository (`*.pem` is ignored).

## 1.78

**Synchronized line breaks for three or more tracks.** A pair of tracks that break lines together (1.77) can now grow into a group of any size: from the top or bottom track of a group, *与上方「…」同步换行 / Sync Line Breaks with “…” Above* (or *Below*) links the next track as well, for example Kenkeni, Sangba, Dununba and their Bells. Below all the group's headers the lines alternate row by row (line 1 of each track, then line 2 of each track, …), each line with its track name on the left and one continuous brace down each row. When the neighbour is already in another group, the two groups join. The JPG and PDF score export shows the same rows.

- Linking passes the line breaks of the track whose menu was used (and of its group) to the rest; without any it takes the other side's. After that, a line break added or removed on any track (barline menu: *在此换行（同步的 N 条轨道）*) and a measure inserted into or deleted from one track give the whole group the same line breaks; a longer track keeps its own breaks after the shorter tracks end, and its extra lines come last. Notices name every track of the group.
- In a group of three or more the track menu offers *清除同步的 N 条轨道的换行 / Clear Line Breaks (N Synced Tracks)*, *退出同步换行（仅本轨） / Leave Synced Line Breaks (This Track)* (the tracks above and below stay groups where two or more remain together; a track left alone is unlinked) and *取消全部 N 条轨道的同步换行 / Stop Syncing Line Breaks for All N Tracks*; a group of two keeps the 1.77 items. Every track keeps its current line breaks when it leaves.
- A group moves up and down as one block; a duplicated track is not linked and goes below the whole group; removing a track keeps the remaining neighbours grouped (a track left alone is unlinked). Display only: playback and audio export are unchanged.
- File format: every track of a group stores the same `"lineGroup": "<label>"` (`g1`, `g2`, …) instead of 1.77's `"lineLink"`. The file version is unchanged; 1.77 scores open with their pairs as groups of two (two neighbouring pairs stay separate), and 1.77 opens 1.78 scores without the groups. When a score is read, a label left on a single track is dropped and a label used again further down gets a new one (`restoreLineGroups`, `model.js`); `syncLineGroups` keeps the breaks equal after every edit (the one track whose breaks changed leads, otherwise the top track). On screen the tracks of a group share one `div.staff-link` and their lines are ordered with CSS `order`; `row-first` / `row-last` start and end each row's brace.
- `editor177.e2e.cjs` was updated for 1.78: it reads a track's partner from its group, and a linked track now also offers to link with its neighbour outside the pair. `editor176.e2e.cjs` no longer checks the About text, which now covers 1.78 and 1.77; it still checks the sound library's guide entries.
- Windows 11, Android, iPhone web and iOS all get the same change (shared sources); the Android shell and the iOS app only change their version.
- Checked in Chromium on the Windows 11, Android, iOS and iPhone offline pages (`editor178.e2e.cjs`): growing and joining groups, the group menus, the row order and braces on screen, line breaks and measures in middle tracks, leaving, stopping, clearing, moving, duplicating and removing, saving and reopening, 1.77 files and odd labels, and the export geometry. Not yet tried on a device.

## 1.77

**Synchronized line breaks: two tracks wrap together and their lines alternate.** In a track header's ⋯ menu, *与上方「…」同步换行 / Sync Line Breaks with “…” Above* (or *Below*) locks two neighbouring tracks together, for example Dununba and its Bell. Below both headers their lines then alternate (upper line 1, lower line 1, upper line 2, lower line 2, …), so the matching lines of the two parts sit right next to each other, each with its track name on the left and a brace joining each pair of lines. The JPG and PDF score export (*导出谱面*) follows the same layout, so the exported score shows how the two instruments fit together.

- Linking gives the other track the line breaks of the track whose menu was used (or takes the other's when it has none). After that, a line break added or removed on either track (barline menu: *在此换行（与「…」同步）*), and a measure inserted into or deleted from one track only, give the other track the same line breaks; when the tracks have different lengths, the longer one keeps its own breaks after the shorter one's last measure. *清除两轨换行 / Clear Line Breaks (Both Linked Tracks)* clears both; *取消与「…」同步换行 / Stop Syncing Line Breaks with “…”* unlinks them, and both keep their current breaks. A track links with one neighbour at a time.
- A linked pair moves up and down as one block (joined with a Bell/Drum pair where they meet); a duplicated track is not linked and goes below the pair; removing one of the two ends the link. Display only: playback and audio export are unchanged.
- File format: both tracks store `"lineLink": "<partner id>"`. The file version is unchanged; older versions ignore the field. When a score is read, links that are one-sided or whose tracks are not neighbours are dropped, and the upper track's line breaks win (`syncLineLinks`, `model.js`; after every edit it also decides which track's breaks the other takes). On screen the two `section.staff` of a pair get `display: contents` inside one `div.staff-link` flex column and are ordered with CSS `order`; `score-export.js` takes the pair's position from that box and adds the line names and braces.
- Windows 11, Android, iPhone web and iOS all get the same change (shared sources); the Android shell and the iOS app only change their version.
- Checked in Chromium on the Windows 11, Android, iOS and iPhone offline pages (`editor177.e2e.cjs`): menus, line breaks on both tracks, the alternating order on screen, moving, duplicating, removing, saving and reopening, score files and the export geometry. Not yet tried on a device.

## 1.76

**Sound library: export and import the numbered presets.** Numbered presets (the WAV recordings uploaded in *Upload or manage presets…*, slots 1–10 per instrument) are stored only in the browser storage of one device, so removing the app, clearing browsing data or changing devices lost them, and they had to be recorded again. They can now be saved as one file and loaded back:

- *导出音色库 / Export Library* at the bottom of the *Upload or manage presets…* panel, or *导出音色库… / Export Sound Library…* in the Home ⋯ menu, writes every recorded slot to `RhythmDesk-音色库-YYYY-MM-DD.sounds.json` (English: `RhythmDesk-sound-library-YYYY-MM-DD.sounds.json`). It is saved the same way as Download: Windows asks for a folder, iPhone and iOS open the share sheet (Save to Files), Android opens the system save sheet.
- *导入音色库 / Import Library* (same panel) or *导入音色库… / Import Sound Library…* (Home ⋯) restores the slots. A slot that already holds different recordings asks first: *Overwrite* replaces the whole slot, *Keep existing* imports only into empty slots; identical slots are skipped. A library file opened with *Import Rhythm…*, or in the Android and iOS apps with *Open with* / *Open in*, is imported the same way and never becomes a score.
- File format: JSON `{"format": "rhythm-desk-sounds", "version": 1, "exported": ISO time, "presets": [{"instrument", "slot", "strokes": {stroke: {"name", "rate", "pcm"}}}]}`, the same sample fields as the track samples in a score file. `readSoundLibrary()` (`model.js`) checks it with the score file's sample check (`readSamples`) and refuses files from a newer format version; `writePresetSlots()` (`presets.js`) writes all slots in one IndexedDB transaction. Even a full library (17 strokes × 10 slots, all 1.5 s at 48 kHz) stays under the 32 MiB size limit for files the Android and iOS apps receive through *Open with*.
- Track-only samples (本轨专用) stay in their score and are not part of the library. Windows 11, Android, iPhone web and iOS all get the same change (shared sources); the Android shell and the iOS app only change their version.
- Checked in Chromium on the Windows 11, Android, iOS and iPhone offline pages (`editor176.e2e.cjs`): exported content, restore after the preset database is deleted, conflicts, refused files, the platforms' save and open routes (mocked native side). Not yet tried on a device.

## 1.75

**iOS app (test build).** RhythmDesk now also comes as an iPhone and iPad app: `ios/RhythmDesk-iOS-1.75.ipa` (now `RhythmDesk-iOS-1.78.ipa`), unsigned, to be sideloaded with your own Apple ID (Sideloadly, AltStore and the like; with a free Apple ID the app must be re-signed every 7 days). It needs iOS 15.4 or later. The editor is the same page as the iPhone web edition, so every editing and playback feature is the same; what the app adds is the native file handling that Safari lacks or does poorly:

- *Download*, the image, PDF, ZIP and audio exports, *Export Follow Diagnostics* and *Share Rhythm…* open the iOS share sheet (Save to Files, AirDrop, WeChat, QQ, Mail…); *Save* writes to the app's local library. The page sees the share sheet as `navigator.share`, so it runs the iPhone web code unchanged; `<a download>` blob links (audio export) go to the same sheet.
- A `.rhythm.json` (or other `.json`) file opened from another app with *Open in* / *Share* → RhythmDesk joins the local library and opens, as on Android (1.73).
- The page is loaded at `https://rhythmdesk.invalid/` like the Android app, so the library lives in the app's own storage; audio plays through the silent switch (`AVAudioSession` category `playback`, mixing with other audio).
- The .ipa is built on a GitHub macOS runner (Xcode 16.4, iOS 18.5 SDK; `.github/workflows/ios.yml`); its page is checked byte for byte against `ios/index.html`. Windows 11, Android and the iPhone web edition only change their version and About text.
- Not yet tried on an iPhone or iPad: the bridge was tested in Chromium with a mock of the native side (`editor175.e2e.cjs`), the Swift side only compiled.

## 1.74

**Share scores to other apps (Android).** *Share Rhythm…* (library card menu and the editor's ⋯ menu) now opens the system share sheet, so a score goes straight to a chat app, email or cloud drive; the recipient opens the `.rhythm.json` file in RhythmDesk (1.73). Until 1.73 the Android app could only save the file, because the WebView has no `navigator.share` and the shell offered only the save bridge.

- `classes.dex` is still unmodified. `classes2.dex` gains `App` (the manifest's `Application`: once `Main` has built its WebView, it adds the JavaScript interface `rhythmDeskShare`, before the page loads), `Share` (`share(name, text, title)` writes the file to the cache and opens `ACTION_SEND` through a chooser that leaves out RhythmDesk's own Inbox) and `SharedFiles` (a private, read-only content provider; the receiving app reads only the granted file).
- `shareScore()` uses the bridge when it is there and saves the file as before when it is missing, reports false or throws. Windows 11 and iPhone are unchanged.
- Not yet tried on an Android device: that the interface reaches the page is inferred from how WebView injects interfaces.

## 1.73

**Open scores from other apps (Android).** In a chat app or file manager, choose *Open with* or *Share* on a `.rhythm.json` file and pick RhythmDesk: the score joins the local library as a new score and opens (several shared files are all added; the last one opens). A file that is not a score is reported and not added. No storage permission is needed: the sending app grants read access to that one file.

- The original shell `classes.dex` is not modified. A new activity, `org.rhythmdesk.app.Inbox` (`android/shell/src`, compiled by `tools/build_inbox.py` into `classes2.dex`), receives `VIEW` (`application/json`, `text/json`, `application/octet-stream`, `text/plain`) and `SEND` / `SEND_MULTIPLE` (the same without `text/plain`). `tools/android_manifest.py` writes the binary manifest; it first re-encodes the 1.72 manifest byte for byte as a check.
- Inbox loads a small hidden writer page at the editor's origin (`https://rhythmdesk.invalid/`), which stores the files in IndexedDB `rhythmdesk-inbox` and announces them on a BroadcastChannel; Inbox then brings the editor forward like the launcher icon. The page (`android/source/bridge.js`) takes and deletes waiting files on load, when it becomes visible and on the broadcast, and opens each with `openScoreText()`, the function Import now uses on every platform.
- Not yet tried on an Android device: the manifest was not checked with aapt2, and the shared storage between the two WebViews is inferred from the shell's load URL.

## 1.72

**Tempo dialog above the on-screen keyboard.** Touching the BPM box of a tempo dialog (score, track, measure or group) moves the dialog to the top of the screen, centred, so the keyboard no longer covers it. The Android shell sets no `windowSoftInputMode`, so its WebView is neither resized nor told the keyboard height; the page therefore handles it in the shared `tempo-editor.js` (`keepAboveKeyboard`):

- Where the browser reports a smaller visible area (iPhone Safari, Android Chrome, or a page that gets shorter), the dialog fits inside it; otherwise it fits above a keyboard of usual size (45 % of the page upright, 60 % on its side). A short dialog scrolls to keep the BPM row in sight; Enter saves.
- The move happens after the tap completes, so the tap still lands on the box. The dialog stays up until it closes, so closing the keyboard never moves a button under the finger. Mouse clicks move nothing.

## 1.71

Built on the user's 1.70 (1.69 and 1.70 were made outside this repository; imported unchanged in the commit before 1.71).

1. **Locked tempo ratios**: adjusting a measure, track or group tempo by hand locks its ratio to the score tempo of that moment; later changes to the score or to other measures move it by that ratio until it is adjusted by hand again. Ratios are stored exactly (since 1.70), so repeated changes never add rounding error. New in 1.71: choosing Done without changing the value no longer writes a ratio (an inheriting measure keeps following its track).
2. **Thousandths row** (小数点后三位) in the Swing panel and in every tempo dialog: −0.001 / +0.001 buttons (hold to repeat after 0.4 s, every 60 ms) around a .000–.999 slider. The Swing panel's main slider now moves whole BPM and keeps the decimals. A hold or a drag is one undo step.
3. **8/8 and 12/8**: 8/8 has groups of 8 equal cells (like 7/8), 12/8 four groups of 3 (like 6/8 and 9/8; compound swing applies). Scores using either are saved as file version 12.
4. **One row of meter buttons**: the twelve buttons stay on one row; each button is a size container, so the numbers and slash shrink with narrow buttons (about 8.5 px at 320 px wide) and look as before elsewhere.

## 1.68

1. **Keyboard row**: the Rest key is longer again (2.85fr) and the 点按输入 / Tap entry key is half as wide as in 1.67 (0.95fr, about one arrow key), showing a tapping-finger icon (`#i-tap-entry`) instead of words; its name stays in the tooltip and accessible label.

## 1.67

1. **0.3-second holds**: every hold menu (score menus and the rhythm-card menu) and the note-key lock take 0.3 s.
2. **Double-tap within 0.5 s**: two taps on the same control up to 0.5 s apart open its menu (was 0.25 s).
3. **点按输入 / Tap entry key**: the Rest key is half as wide, and a Tap entry key sits beside it (1.68: longer Rest, narrower icon key). Press Tap entry, then a note key (or Rest), to enter that note by tapping stems; press the locked note key or Tap entry again to stop. Holding a note key for 0.3 s still locks it directly.

## 1.66

1. **0.1-second holds everywhere** (0.3 s since 1.67): every menu opened by holding (score menus and the rhythm-card menu) and the note-key lock now take a 0.1 s hold, including the beat menu from a stem while a note is locked. A press longer than 0.1 s counts as a hold, so tap lightly to select stems or enter notes.

## 1.65

1. **0.2-second hold menus** (0.1 s, lock included, since 1.66): every menu opened by holding — the score menus (beat, sticking, barline, group meter, group tempo) and the rhythm-card menu on the home page — opens after 0.2 s. Locking a note key keeps 0.5 s, and so does opening the beat menu from a stem while a note is locked, so ordinary taps still enter notes instead of locking a key or opening a menu.

## 1.64

1. **Translucent pick frame**: in multi-selection a picked stem is framed in translucent blue, so its stem and note stay visible (the slot lies above the drawn staff, and the old opaque fill hid them). The paste preview is translucent as well.

## 1.63

1. **Preset loop counts**: every track loop can store how many times it plays in total (1–999, including the first pass) — *Times for Loop Starting/Ending Here…* in the barline menu, or *Loop Times for This Measure…* in the track ⋯ menu. Playback plays that many passes and continues by itself; several loops on one track keep their own counts. A preset loop shows ×N beside its closing barline, and counts are saved in the score (`loops[].times`). Blank means loop until stopped, as before. The ↻ Repeat… chip and the square still override a preset for the current playback.
2. **0.5-second hold**: every hold (menus and the note-key lock) takes 0.5 s instead of 1 s (menus 0.2 s in 1.65; everything 0.1 s since 1.66).
3. **Double-tap menus keep clear of the tap**: menus and the tempo box opened by a double-tap are placed away from the tapped point, like those opened by a hold.
4. Guide, about text, readmes and the handoff document updated.

## 1.62

1. **Free repeat count**: the ↻ Repeat… chip opens a box where any count from 1 to 999 is typed (−/+ adjust, Enter or Done confirms, Cancel changes nothing; Keep looping cancels a pending continue). The chip and the Stop tooltip count down at every pass (fixes a 1.61 display bug).
2. **Docs checked against the editor**: the selection frame is called the blue selection frame, and the English guide states that a group's notes must be cleared before changing its meter.
3. **Tall playing box**: the playing note of every track is covered by a 22 px wide blue box from the beam down past the note head, covering the stem.

## 1.61

1. **↻ 再循环… / Repeat…**: while a track loop plays, a chip above the Stop square plays the loop more times before continuing (a 1–8 menu in 1.61; a typed count since 1.62), shows the passes left, and can cancel a pending continue. The square alone still continues after the current pass.
2. **Playing position on every track**: the playing note of each track is marked in blue (a 28 px square in 1.61; a tall box over the stem since 1.62). Pausing keeps the marks; stopping clears them.
3. **Note lock**: hold a stroke key (or Rest) to lock it (1 s in 1.61–1.62, 0.5 s in 1.63–1.65, 0.1 s in 1.66, 0.3 s since 1.67; since 1.67 also via the Tap entry key); tapping stems then enters that note in place without moving on (tap again to clear; locked Rest clears). Tap the locked key or press Esc to unlock. While locked, a hold on a stem still opens the beat menu.

## 1.60

1. **复制本轨道 / Duplicate Track** in the track ⋯ menu: copies the track with all of its content — notes, sticking (L/R), measures and group meters, split cells, tempo, loops, line breaks, custom sounds, preset and mix — into a new track named “… 副本” directly below the track (below its Bell/Drum pair for paired drums). One undo step.
2. **Split with notes written**: the ♫ key, digit keys 1–4, the beat menu’s 拆分为… and 切换 3/4 细分, the measure/track/score 统一拆分 menus and the score “all groups to 3/4” no longer ask you to clear notes first. Notes move to the nearest new cell; if two notes land on one cell you are asked before they are merged.
3. **Hold to open double-tap menus** (1 s in 1.60–1.62, 0.5 s in 1.63–1.64, 0.2 s in 1.65, 0.1 s in 1.66, 0.3 s since 1.67): stem → beat menu, blue dot → sticking, barline → measure menu, group meter, group tempo, with finger, pen or mouse. The menu keeps at least 40 px clear of the held point (shortening and scrolling a tall menu if needed), and the release that ends the hold never activates a menu item. Moving more than 10 px or adding a second finger cancels the hold; multi-selection keeps its own 0.5 s whole-group hold.

## Rebuild

```sh
# Windows 11 page from the readable sources
python3 RhythmDesk-Win11/source/build_ui.py

# Android page from the shared sources and android/source
python3 tools/build_android_page.py RhythmDesk-Win11 android/source android/index.html

# iPhone web, offline single file and home-screen offline package
python3 RhythmDesk-Win11/source/build_web.py --assets RhythmDesk-Win11 --dist web --downloads downloads

# Android receiver (classes2.dex) and manifest; android.jar is Android SDK platform 34, r8.jar is com.android.tools:r8:8.13.25
python3 tools/build_inbox.py android/shell/src android.jar r8.jar classes2.dex
python3 tools/android_manifest.py 1.78 AndroidManifest.xml old/AndroidManifest.xml 1.77   # re-encodes the 1.77 APK's manifest byte for byte first, as a check

# Android: replace the page and manifest in the previous APK (1.75 to 1.78 keep the 1.74 classes2.dex), then sign with the release key (APK Signature Scheme v2)
python3 tools/repack_apk.py RhythmDesk-Android-1.77.apk android/index.html unsigned.apk 1.78 \
     --manifest AndroidManifest.xml
java --add-exports java.base/sun.security.x509=ALL-UNNAMED --add-exports java.base/sun.security.pkcs=ALL-UNNAMED \
     --add-exports java.base/sun.security.util=ALL-UNNAMED -cp apksig-2.3.0.jar tools/SignApk.java \
     RhythmDesk-Android-signing.pem unsigned.apk RhythmDesk-Android-1.78.apk
python3 tools/verify_v2.py RhythmDesk-Android-1.78.apk

# iOS page from the shared sources and ios/source
python3 tools/build_ios_page.py RhythmDesk-Win11 ios/source ios/index.html

# iOS app (on a Mac with Xcode 16 and XcodeGen; .github/workflows/ios.yml does this on every push to ios/app or ios/index.html)
xcodegen generate --spec ios/app/project.yml
xcodebuild -project ios/app/RhythmDesk.xcodeproj -target RhythmDesk -configuration Release -sdk iphoneos \
     SYMROOT="$PWD/build" CODE_SIGNING_ALLOWED=NO build
mkdir -p out/Payload && cp -R build/Release-iphoneos/RhythmDesk.app out/Payload/ && (cd out && zip -qry RhythmDesk-iOS-1.78.ipa Payload)
```

`tools/patch160.py` (1.59 → 1.60), `patch161.py` (→ 1.61), `patch162.py` (→ 1.62), `patch163.py` (→ 1.63), `patch164.py` (→ 1.64), `patch165.py` (→ 1.65), `patch166.py` (→ 1.66), `patch167.py` (→ 1.67), `patch168.py` (→ 1.68), `patch171.py` (1.70 → 1.71), `patch172.py` (→ 1.72), `patch173.py` (→ 1.73), `patch174.py` (→ 1.74), `patch175.py` (→ 1.75), `patch176.py` (→ 1.76), `patch177.py` (→ 1.77) and `patch178.py` (→ 1.78) are the exact edit sets applied to the Win11 sources and the Android page; every edit had to match in both, so both editions received identical changes (1.73 and 1.74 also have Android-only edits, applied to the page and to `android/source`). The iOS page is not patched: it is rebuilt from the patched shared sources with `build_ios_page.py`. For 1.71 to 1.78 the patched APK page is also byte-identical to the page `build_android_page.py` assembles from that release's sources (and that script rebuilds the 1.70 APK page byte for byte from the 1.70 sources). `tools/make_handoff.py` builds the handoff document from them. `apksig-2.3.0.jar` is `com.android.tools.build:apksig:2.3.0` from Maven Central.

## Tests

```sh
cd RhythmDesk-Win11/source/tests
node interaction178.cjs
node playback178.cjs ../../../android/index.html ../../RhythmDesk.html
node tempo178.cjs ../../RhythmDesk.html ../../../android/index.html          # tempo ratios, locked ratios, 8/8 and 12/8 (file version 12)
node offline178.cjs WEB_DIST/offline                                         # after build_web.py
node editor160.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.60 features; needs Playwright + Chromium
node editor161.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.61/1.62 features
node editor163.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.63 features
node editor164.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.64 (pixel check of the pick frame)
node editor165.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # hold timings (all 0.3 s since 1.67)
node editor167.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.67: double-tap window, Tap entry key
node editor168.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.68: key widths and icon
node editor171.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.71: ratio lock, ±0.001 controls, 8/8 and 12/8, one-row meters
node editor172.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.72: tempo dialog above the on-screen keyboard
node editor173.e2e.cjs --inbox ../../../android/shell/src/org/rhythmdesk/app/Inbox.java \
     ../../RhythmDesk.html ../../../android/index.html                     # 1.73: files shared from other apps (Android page), Import
node editor174.e2e.cjs ../../RhythmDesk.html ../../../android/index.html   # 1.74: Share Rhythm… through the Android share bridge, save fallback
node editor175.e2e.cjs ../../../ios/index.html ../../RhythmDesk.html ../../../android/index.html
                                                                           # 1.75: iOS share/download/open bridge (mock native side); the other pages must not contain it
node editor176.e2e.cjs ../../RhythmDesk.html ../../../android/index.html ../../../ios/index.html
                                                                           # 1.76: sound library export/import on each platform's save and open route
node editor177.e2e.cjs ../../RhythmDesk.html ../../../android/index.html ../../../ios/index.html
                                                                           # 1.77: two tracks with synchronized line breaks (menus, alternating lines, files, export)
node editor178.e2e.cjs ../../RhythmDesk.html ../../../android/index.html ../../../ios/index.html
                                                                           # 1.78: line groups of three or more tracks (growing, joining, leaving, rows, files, export)
```

Every editor test from `editor160` to `editor174` also takes `../../../ios/index.html` as a further page and passes on it.

The share file provider's naming and path rules (1.74) run on a desktop JVM, from the repository root:

```sh
javac -d out -cp android.jar android/shell/src/org/rhythmdesk/app/*.java android/shell/test/org/rhythmdesk/app/SharedFilesTest.java
LC_ALL=C.UTF-8 java -cp out:android.jar org.rhythmdesk.app.SharedFilesTest
```
