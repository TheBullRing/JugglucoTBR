# JugglucoTBR

Two Wear OS 5 watch faces built with **Watch Face Format (WFF v2)** from the same repo. Both are resource-only
packages (no code, no Bluetooth, no service, no companion app), AMOLED black, and read glucose from the existing
Juggluco complication providers. They share the same five complication slots, bezel freshness halo and colour themes.

| Face | Module | Package | Picker name |
| --- | --- | --- | --- |
| Digital | `app-digital` | `com.juggluco.tbr.digital` | JugglucoTBR Digital |
| Analog | `app-analog` | `com.juggluco.tbr.analog` | JugglucoTBR Analog |

| Digital | Analog |
| :---: | :---: |
| <img src="docs/previews/preview_round.png" width="260" alt="Digital preview"> | <img src="docs/previews/analog_preview_round.png" width="260" alt="Analog preview"> |

Previews are drawn mock-ups of the intended layouts (`docs/previews`), not emulator captures.

A WFF package holds exactly one face, hence one module (APK) per face. Fonts and common strings (themes, slot labels)
live in `shared/res` and are added to both modules; the generators share `tools/wff_common.py`.

## Digital face

Calm medical-device style layout on a single central axis.

```text
     SAT 15 NOV                 <- date (native, uppercase, bold 32)
 (|  17:51   :32          |)    <- hh:mm centred on the axis; seconds smaller, to its right (hidden in AOD)
 (|   128 [arrow]         |)    <- glucose digits centred on the axis (slot 13), trend arrow floats right (slot 18)
 (|     0 min             |)    <- reading age (slot 15), directly below glucose
 (|  slot 11    slot 12   |)    <- two secondary slots side by side (editable), defaults: battery | step count
```

The bezel carries a closed 7 px **freshness halo**: green when the last reading is under 7 min old, amber up to 15 min,
red beyond, dim grey without data; hidden in AOD. It cannot show the glucose range because the original Juggluco never
exposes the glucose as a number (only the reading age is numeric); see `docs/WFF.md`, "Bezel halo".

Hierarchy: 1 time, 2 glucose, 3 trend arrow, 4 reading age, 5 complications. Complications are secondary (22 px,
light grey, icon + value + small caption, no containers); all five slots are editable (long-press the face >
Complications) and are named by position in the editor: Bottom left, Center - glucose, Center right - trend arrow,
Center bottom - reading age (it also draws the bezel halo), Bottom right. Only glucose and the arrow use the theme
accent; the halo has its own status colours. Weather is not
native: pick it in either bottom slot. Always-on display keeps only hh:mm (regular weight, no seconds), the
glucose slot and the trend arrow. Eight accent themes are selectable in the watch-face editor.

## Analog face

Classic dial with the glucose in the upper half, drawn over the hands so it stays legible.

```text
  (|      128 [arrow]       |)    <- glucose (slot 13) + trend arrow (slot 18), upper half
  (|        0 min           |)    <- reading age (slot 15), also draws the bezel halo
  (|   hour / min / sec     |)    <- AnalogClock on the centre, 12 hour ticks (3/6/9/12 longer)
  (|  slot 11     slot 12   |)    <- two secondary slots (defaults: battery | step count)
  (|      SAT 15 NOV        |)    <- date (native, uppercase)
```

Same five slots (ids, order, providers, editor names), halo and eight accent themes as the digital face. Hands are
white bitmaps tinted by the theme; the second hand sweeps. Always-on display keeps the ticks, hour and minute hands,
glucose and arrow. Layout details and hand geometry: `docs/WFF.md`, "Analog face". Not verified on a watch yet.

## Slots and providers (both faces)

Default providers: slot 13 `tk.glucodata/...glucosecomplication.NumberDataSourceService`, slot 18 `ArrowDataSourceService`,
slot 15 `TimeStampComplicationService` (the halo needs it to be a ranged value, not text),
slot 11 (Bottom left) system battery, slot 12 (Bottom right) system step count.
Slots 14, 16 and 17 are retired (never reuse those ids).
If your Juggluco build uses a different application id, change `JUGGLUCO` in
`tools/wff_common.py` and regenerate (or just pick the provider manually in the editor).

## Build

Requirements: JDK 17+, Android SDK with platform `android-37`, Gradle wrapper included.

```powershell
# local.properties (not committed):  sdk.dir=C\:\\Users\\<you>\\AppData\\Local\\Android\\Sdk
.\gradlew.bat assembleDebug assembleRelease lint          # both faces
.\gradlew.bat :app-digital:assembleDebug                  # digital only
.\gradlew.bat :app-analog:assembleDebug                   # analog only
```

Outputs: `app-digital/build/outputs/apk/{debug,release}` and `app-analog/build/outputs/apk/{debug,release}`. Open the folder
as a project in Android Studio to import it.
Install on a Wear OS 5 emulator/watch: `adb install app-digital/build/outputs/apk/debug/app-digital-debug.apk` (or
`app-analog/build/outputs/apk/debug/app-analog-debug.apk`), then pick **JugglucoTBR Digital** / **JugglucoTBR Analog** in the
watch-face picker.

Config (both modules): `compileSdk 37`, `targetSdk 37`, `minSdk 34`, `versionCode 1`, `versionName 1.0`.
Packages: `com.juggluco.tbr.digital` and `com.juggluco.tbr.analog`.

## CI and releases (GitHub Actions)

* `.github/workflows/build.yml`: on every push to `main`, pull request or manual run it regenerates both
  `watchface.xml` files (fails if the committed ones are stale), runs `tools/validate_wff.py`, then
  `assembleDebug lint`, and uploads the two debug APKs as the `debug-apks` artifact.
* `.github/workflows/release.yml`: on a tag `v*` it builds **signed** release APKs and AABs for both faces and
  publishes them in a GitHub Release (`JugglucoTBR-digital-<tag>.apk|aab`, `JugglucoTBR-analog-<tag>.apk|aab`).

One-time setup: create a keystore and add four repository secrets (Settings > Secrets and variables > Actions):

```powershell
keytool -genkeypair -v -keystore release.jks -alias tbr -keyalg RSA -keysize 2048 -validity 10000
[Convert]::ToBase64String([IO.File]::ReadAllBytes("release.jks")) | Set-Clipboard   # value for KEYSTORE_BASE64
```

| Secret | Value |
| --- | --- |
| `KEYSTORE_BASE64` | base64 of `release.jks` |
| `KEYSTORE_PASSWORD` | keystore password |
| `KEY_ALIAS` | `tbr` (the alias used above) |
| `KEY_PASSWORD` | key password |

Never commit the keystore, and back it up: Play Store updates and watch upgrades need the same key. To release:
bump `versionCode` / `versionName` in both `build.gradle.kts` files, commit, then
`git tag v1.0.0; git push origin v1.0.0`. Locally, set `KEYSTORE_FILE`, `KEYSTORE_PASSWORD`, `KEY_ALIAS` and
`KEY_PASSWORD` in the shell to get signed builds; without `KEYSTORE_FILE` the release APK stays unsigned.

## Project layout

| Path | Purpose |
| --- | --- |
| `app-digital/src/main/AndroidManifest.xml` | `hasCode="false"`, WFF version property (`2`, literal; lint forbids a resource), legacy `watchface.format` meta-data |
| `app-digital/src/main/res/raw/watchface.xml` | The WFF definition (generated, see below) |
| `app-digital/src/main/res/xml/watch_face_info.xml` | Preview image, editable, multiple instances |
| `app-digital/src/main/res/drawable-nodpi/` | `preview.png`, `icon.png` |
| `app-analog/src/main/res/raw/watchface.xml` | The analog WFF definition (generated by `tools/generate_analog.py`) |
| `app-analog/src/main/res/drawable-nodpi/` | `hour_hand.png`, `minute_hand.png`, `second_hand.png` (white, tinted by the theme), `preview.png`, `icon.png` |
| `shared/res/font/inter_*.ttf` | Inter Regular / Bold (SIL OFL 1.1), used by both faces |
| `shared/res/values/strings.xml` | Theme names, slot labels, `min_ago`, used by both faces (`watch_face_name` is per module) |
| `docs/previews/` | `preview_round`, `preview_square`, `preview_ambient` |
| `docs/play-store/` | Feature graphic, 512 icon, screenshots, listing text |
| `tools/wff_common.py` | Shared generator blocks: slots, halo, cells, themes, hand sizes |
| `tools/generate_watchface.py` | Generator for the digital `watchface.xml` |
| `tools/generate_analog.py` | Generator for the analog `watchface.xml` |
| `tools/validate_wff.py` | Validates both `watchface.xml` files against the vendored XSD |
| `tools/generate_assets.py` | Regenerates digital preview / icon / Play Store images (Pillow) |
| `tools/generate_analog_assets.py` | Regenerates the analog hand bitmaps, icon and preview (Pillow) |
| `tools/wff-schema/v2/` | Official WFF v2 XSD (Apache-2.0, google/watchface) |
| `docs/WFF.md` | Slot / theme / validation reference |

## Baseline and regeneration

The project is based on **android/wear-os-samples `WatchFaceFormat`**: build setup, manifest, `watch_face_info.xml`
and `SimpleDigital` (dual `TimeText` switched with `<Variant mode="AMBIENT">`) / `Complications` (slot layout,
`Condition`/`Expressions` null checks, -150..150 degree arcs, `ColorConfiguration` palettes).

Both `watchface.xml` files are generated: edit the generators (shared parts in `tools/wff_common.py`), then run
`python tools/generate_watchface.py` (digital) and `python tools/generate_analog.py` (analog), and validate with
`python tools/validate_wff.py`.

## Release package

As in the samples, `enableKotlin = false` and `isMinifyEnabled = true` keep each package resource-only: the APK/AAB
contain only `AndroidManifest.xml`, `resources.arsc` and `res/` (no `classes.dex`), which Google Play requires for WFF.
Release builds are signed when the `KEYSTORE_*` environment variables are set (see "CI and releases"); otherwise
`app-digital-release-unsigned.apk` / `app-analog-release-unsigned.apk` are produced. `.\gradlew.bat bundleRelease` builds the AABs.