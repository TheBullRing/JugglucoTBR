# WFF reference

Schema: Watch Face Format **v2** (Wear OS 5). `watchface.xml` validates with 0 errors against Google's official
`third_party/wff/specification/documents/2/watchface.xsd` (https://github.com/google/watchface, XSD 1.1).

## Native elements (no complication needed)

* Date: `DAY_OF_WEEK_S DAY MONTH_S` inside `<Upper>`, bold 32, hidden in AOD. Box y=56..96, below the system status
  icon (do-not-disturb / charging) that Wear OS draws at the top centre (y ~ 20..46).
* Time: `hh:mm` (one `TimeText`, bold 96, centred on the axis) plus `:ss` (`PartText` on `[SECOND_Z]`, bold 30, fixed
  at x=371 just right of the widest `hh:mm` so it never moves the time; hidden in AOD). In AOD only a centred
  regular-weight `hh:mm` is shown. `TimeText` only accepts time patterns in WFF v2, hence date and seconds are
  `PartText`.
* Weather is not native: pick it in either bottom slot.

## Bezel halo (reading freshness)

A closed ring, 7 px thick, centre-line radius 221 px (outer edge 224.5 px, inner edge 217.5 px), drawn first so it sits
behind everything. The nearest content is the seconds (radius ~211 px) and the bottom cells' corners (~206 px), so
nothing is touched; the system status icon at the top centre (radius ~190 px) is also clear. It is a full circle
(no gap) and is hidden in AOD (`Variant mode="AMBIENT"`), which saves battery and avoids OLED burn-in.

The ring shows how old the last reading is, **not** the glucose range:

| Age of the last reading | Colour |
| --- | --- |
| slot empty / provider without data | dim grey `#404040` (the always-present base ring) |
| `< 7 min` | soft green `#4ADE80` |
| `7 .. < 15 min` | amber `#F59E0B` |
| `>= 15 min` | red `#FF3B30` |

### Why not the glucose range

WFF can only colour by a **number**, and Juggluco (which must stay unmodified) never exposes the glucose as one: it is
a bitmap (`NumberDataSourceService`, `ArrowValueDataSourceService`...) or a text (`ShortArrowValueDataSourceService`,
e.g. `123`). WFF has no text-to-number conversion, so a comparison such as `[COMPLICATION.TEXT] > 180` is never true
(tried on a device: the ring stayed grey). The only numeric value Juggluco provides is the reading age in seconds
(`TimeStampComplicationService`, `RANGED_VALUE`, the provider of slot 15), so the halo uses that one with the same
`Condition` / `Compare` mechanism (first true branch wins; red `>= 900 s`, amber `>= 420 s`, otherwise `Default` = green).

The green limit is 7 min because 5 min sensors show ages up to about 5:30 right before the next reading. Thresholds are
the generator constants `AGE_WARN` / `AGE_ALERT` (not editor options). `HALO_ENABLED = False` removes the ring.

### The halo has no slot of its own

The editor of the watch handles **5 complication slots**. A sixth slot for the halo (ids 11, 12, 13, 15, 18 + 19) pushed
one of the others out: the user's list kept 5 entries and the one that used to hold the glucose now acted on the bezel.
So the ring is drawn **from inside the reading-age slot (15)**, whose provider already gives the age:

* slot 15 covers the whole screen (`x=0 y=0 450x450`) so it can draw the ring; its `BoundingBox` is just the text area
  (x=105, y=264, 240x40), which is what is highlighted / tapped in the editor;
* the ring only exists in the `RANGED_VALUE` branch: if the user puts a `SHORT_TEXT` provider (e.g. "Value + arrow
  small") in slot 15, the ring stays dim grey;
* slot 19 no longer exists; never reuse that id.

### Slot order matters

Wear OS matches the provider the user chose to a slot by its **position in the XML**, not by `slotId`. Inserting a
slot before the others shifted every choice (glucose slot showed the arrow, the age slot showed heart rate, both
bottom slots showed steps). The order must stay 13, 18, 15, 11, 12, and never gain a sixth slot.
After installing a build where the order was wrong, the watch keeps the shifted choices (glucose slot empty or showing
the wrong provider): re-pick the providers in the editor, or remove the face and add it again to get the defaults.

## Typography hierarchy

| Level | Element | Size | Weight | Colour |
| --- | --- | --- | --- | --- |
| 1 | Time hh:mm | 96 | Bold | white (`theme.1`) |
| 1b | Seconds | 30 | Bold | grey |
| 2 | Glucose | 96 (image providers: 120 px image) | Bold | accent (`theme.0`) |
| 3 | Trend arrow | slot 18, 56 px image (text providers: 68 px) | - | accent (`theme.0`) |
| 4 | Reading age | 32 | Regular | grey `#C0C0C0` |
| - | Date | 32 | Bold | light grey, uppercase |
| 5 | Complications (Top / Bottom) | 22 (caption 13) | Regular | light grey, icon + value + caption |

## Complication slots (canvas 450x450)

All five slots are `isCustomizable="TRUE"`: long-press the face, tap **Complications**, tap a slot. The editor shows
the `displayName` strings, which start with the position.

| slotId | Editor name | Position | Default provider | Types | Ambient |
| --- | --- | --- | --- | --- | --- |
| 11 | Bottom left | x=80, y=326, 140 wide | `WATCH_BATTERY` | SHORT_TEXT, LONG_TEXT, RANGED_VALUE, GOAL_PROGRESS, SMALL_IMAGE | hidden |
| 12 | Bottom right | x=230, y=326, 140 wide | `STEP_COUNT` | same as slot 11 | hidden |
| 13 | Center - glucose | centre | Juggluco `NumberDataSourceService` (SMALL_IMAGE) | SHORT_TEXT, LONG_TEXT, SMALL_IMAGE, MONOCHROMATIC_IMAGE | visible |
| 18 | Center right - trend arrow | right of the glucose digits | Juggluco `ArrowDataSourceService` (SMALL_IMAGE) | SMALL_IMAGE, MONOCHROMATIC_IMAGE | visible |
| 15 | Center bottom - reading age | below glucose (also draws the bezel halo) | Juggluco `TimeStampComplicationService` | RANGED_VALUE, SHORT_TEXT | hidden |

The two secondary slots sit side by side with no background or divider (they would reveal a rectangular grid inside
the round screen) and have identical size and style whatever the user assigns. The glucose digits are centred on the
axis like hh:mm and the arrow slot (x=280) floats to their right. SHORT_TEXT cells draw the provider's monochromatic icon next to the value, plus the provider's title
(`[COMPLICATION.TITLE]`, e.g. "Steps", "Next event") as a small caption when the provider supplies one, so each
complication can be identified. Ambient hiding uses `<Variant mode="AMBIENT" target="alpha" value="0"/>`.

### Slot ids 11, 12, 13, 15, 18

Ids 1..7 were used by earlier layouts. Wear OS stores the provider a user chose per slot id, so reusing them made
old choices appear in the wrong place (a bell + "100" shown on the glucose slot, and the glucose reduced to a single
digit). New ids start clean from the defaults above. Do not renumber slots again without a reason; if you must, use
fresh ids. Ids 14 (delta), 16 (weather) and 17 (battery) were retired; never reuse them.

### Deviations from the brief (WFF limitations)

* **Weather**: WFF's `DefaultProviderPolicy` has no system weather provider, so weather is not a default; the user can
  pick a weather complication in the Top or Bottom slot.
* **Delta**: removed. Juggluco exposes no delta complication provider and WFF cannot compute it itself.
* **Reading age**: built from Juggluco's `TimeStampComplicationService` (RANGED_VALUE = seconds since reading),
  rendered as `N min` (short on purpose; the `min_ago` string).
* **Glucose slot types**: LONG_TEXT, SMALL_IMAGE and MONOCHROMATIC_IMAGE are supported in addition so other
  providers can be selected. `GOAL_PROGRESS` is only on slots 11-12.
* **Slot ids were renumbered**, so saved editor selections from older versions reset to defaults.
* **Trend arrow**: it is a bitmap supplied by Juggluco (`MONOCHROMATIC_IMAGE`, or `SMALL_IMAGE` as fallback), tinted
  with the accent in the monochromatic case. If the provider returns no image, only the value is shown.
* **Battery** is no longer drawn natively (it used to be coloured green / yellow / red); pick the system battery
  complication in the Top or Bottom slot. A complication cannot be coloured by its value.
* **Glucose colour by range** (the digits) is not possible in WFF: Juggluco's providers return the value as a bitmap
  (or text) and no numeric glucose. The bezel halo therefore shows the reading age instead (see "Bezel halo").

## Themes (`ColorConfiguration id="theme"`)

Palette index `0` accent (glucose + arrow), `1` primary text (time): `[CONFIGURATION.theme.N]`.

| Theme | Accent |
| --- | --- |
| Pixel Blue (default) | `#62A8FF` |
| Libre Orange | `#F59E0B` |
| Green | `#22C55E` |
| Red | `#EF4444` |
| Purple | `#A855F7` |
| Cyan | `#22D3EE` |
| Yellow | `#FACC15` |
| Monochrome | `#B3B3B3` |

## Analog face (`app-analog`)

Same five slots (ids, order 13, 18, 15, 11, 12, providers, halo, themes) built from the shared blocks in
`tools/wff_common.py`; only the geometry differs. Never add a sixth slot and never reorder them (see "Slot order matters").

* Native: 12 hour ticks (`PartDraw` lines, 3/6/9/12 longer, r = 184..208 px inside the halo), `AnalogClock` with
  `HourHand` / `MinuteHand` / `SecondHand` (bitmaps `hour_hand`, `minute_hand`, `second_hand`, white, `tintColor` =
  theme; the second hand uses the accent and a `Sweep`), a hub circle, and the date (28 px, y = 350, hidden in AOD).
* Hand geometry: image `x = 225 - w/2`, `y = 225 - length`, `height = length + tail`, `pivotX = 0.5`,
  `pivotY = length / (length + tail)`. Sizes are the `HANDS` table in `wff_common.py`; `generate_analog_assets.py`
  draws the PNGs from the same table.
* Layout: glucose slot 80 px (y = 62..162, 100 px image) with the arrow to its right, reading age (26 px, y = 166),
  bottom cells at y = 290, date at y = 350. Z-order is file order: halo base, ticks, hands, hub, date, slots, so the
  glucose digits stay legible when a hand passes behind them.
* AOD: ticks, hour and minute hands, hub, glucose and arrow stay; second hand, date, age, bottom cells and halo hide.
* Package `com.juggluco.tbr.analog`, name "JugglucoTBR Analog". Not verified on an emulator or watch yet.

## Re-validating

The official v2 XSD (Apache-2.0, from https://github.com/google/watchface) is vendored in `tools/wff-schema/v2`.

```powershell
pip install xmlschema pillow
python tools/generate_watchface.py   # writes app-digital/.../res/raw/watchface.xml (digital)
python tools/generate_analog.py      # writes app-analog/.../res/raw/watchface.xml
python tools/validate_wff.py         # expect 'errors: 0' for both; also runs a negative test
python tools/generate_assets.py     # digital preview / icon / Play Store images
python tools/generate_analog_assets.py   # analog hands / icon / preview
```

## Not verified here

No Wear OS emulator image was available on the build machine, so the rendering (especially the Juggluco arrow
colour, which is a bitmap supplied by the provider) is verified by schema + build + lint only. Test on a
Wear OS 5 emulator or watch before release. Dynamic glucose colouring (<70 / 70-180 / >180) is a v2 item.
