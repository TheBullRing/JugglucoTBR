"""Generates app-digital/src/main/res/raw/watchface.xml for JugglucoTBR (digital face).

Idioms are taken from android/wear-os-samples WatchFaceFormat:
  * SimpleDigital   - TimeText switched with <Variant mode="AMBIENT">
  * Complications   - ComplicationSlot + Condition/Expressions null checks,
                      ColorConfiguration palette addressed as [CONFIGURATION.<id>.<index>]

Layout v7 (450x450 canvas, round screen), everything on one central axis, pure black background.
Hierarchy: 1 time > 2 glucose > 3 trend arrow > 4 reading age > 5 complications.

           SAT 15 NOV                date (native, uppercase, 32 px, clear of the system status icon)
         17:51   :32                 time hh:mm (bold, centred on the axis) + seconds (smaller, to its right)
          126 [arrow]                glucose digits centred on the axis (slot 13), trend arrow floats right (slot 18)
           0 min                     reading age (slot 15)
       slot 11   slot 12             two secondary slots side by side, icon + value, no containers
                                     defaults: battery // step count

Bezel halo: a closed 7 px ring coloured by the age of the last reading (green < 7 min, amber < 15 min, red above,
dim grey without data), hidden in AOD. The glucose value itself cannot be used: Juggluco only exposes it as a bitmap
or a text. Slot 15 reads the numeric age from the original TimeStampComplicationService; see wff_common.age_slot().
Set HALO_ENABLED = False in wff_common.py to drop the halo completely.
Complications are secondary: icon + value + small caption (the provider's title, when it has one), no containers.
Always-on display keeps only hh:mm (centred, regular weight), the glucose slot and the trend arrow.

Slot ids and the shared building blocks are documented in tools/wff_common.py.

Run:  python tools/generate_watchface.py
"""
from pathlib import Path

from wff_common import (
    AMB_HIDE, ALL5, BASE_K, CX, DATE_COL, GREY, PRIMARY,
    SLOT_AGE, SLOT_ARROW, SLOT_CELL1, SLOT_CELL2, SLOT_GLUCOSE,
    HALO_ENABLED, age_slot, arrow_slot, cell_slot, glucose_slot, halo_base, ind, theme_opts,
    CELL_W, CELL_H,
)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app-digital" / "src" / "main" / "res" / "raw" / "watchface.xml"

# two secondary cells side by side ("1 | 2"), no background, centred on the axis below the reading age
COL1_X, COL2_X = 80, 230
ROW_Y = 326

# ------------------------------------------------------------------ native: time (hh:mm + smaller :ss)
HM_SIZE, SS_SIZE = 96, 30
HM_Y, HM_H = 89, 116                             # hh:mm digits centred on y = 147
HM_W = 292                                       # widest bold "00:00" at 96 px (~289)
SS_W = 60                                        # ":ss" at 30 px is ~51 px wide
SS_X = CX + HM_W // 2                            # fixed just right of the widest hh:mm, so hh:mm stays centred
BASELINE = HM_Y + HM_H / 2 + BASE_K * HM_SIZE
SS_H = 44
SS_Y = round(BASELINE - BASE_K * SS_SIZE - SS_H / 2)


def time_text(fmt, x, y, w, h, size, color, family, weight, mode, align="CENTER"):
    """mode: 'interactive' (hidden in AOD), 'ambient' (AOD only)."""
    if mode == "interactive":
        alpha, var = 255, '\n        <Variant mode="AMBIENT" target="alpha" value="0"/>'
    else:
        alpha, var = 0, '\n        <Variant mode="AMBIENT" target="alpha" value="255"/>'
    return (
        f'<TimeText format="{fmt}" hourFormat="SYNC_TO_DEVICE" align="{align}" x="{x}" y="{y}" width="{w}" height="{h}" alpha="{alpha}">{var}\n'
        f'        <Font family="{family}" size="{size}" weight="{weight}" slant="NORMAL" color="{color}"/>\n'
        f'      </TimeText>'
    )


clock = f"""<DigitalClock x="0" y="0" width="450" height="450">
      <!-- hh:mm: centred on the axis; the (smaller) seconds sit to its right without moving it -->
      {time_text("hh:mm", 25, HM_Y, 400, HM_H, HM_SIZE, PRIMARY, "inter_bold", "BOLD", "interactive")}
      <!-- AOD: hh:mm alone, centred on the axis, regular weight -->
      {time_text("hh:mm", 25, HM_Y, 400, HM_H, HM_SIZE, PRIMARY, "inter_regular", "NORMAL", "ambient")}
    </DigitalClock>"""

seconds_text = f"""<PartText x="{SS_X}" y="{SS_Y}" width="{SS_W}" height="{SS_H}">
  {AMB_HIDE}
  <Text align="START">
    <Font family="inter_bold" size="{SS_SIZE}" color="{GREY}">
      <Template><![CDATA[:%s]]>
        <Parameter expression="[SECOND_Z]"/>
      </Template>
    </Font>
  </Text>
</PartText>"""

# ------------------------------------------------------------------ native: date (uppercase)
# The system status icon (DND / charging / ...) is drawn over y ~ 20..46 at the top centre, so the date sits below it.
DATE_Y = 56
date_text = """<PartText x="75" y="%d" width="300" height="40">
  <Text align="CENTER">
    <Font family="inter_bold" size="32" color="%s">
      <Upper>
        <Template><![CDATA[%%s %%s %%s]]>
          <Parameter expression="[DAY_OF_WEEK_S]"/>
          <Parameter expression="[DAY]"/>
          <Parameter expression="[MONTH_S]"/>
        </Template>
      </Upper>
    </Font>
  </Text>
</PartText>""" % (DATE_Y, DATE_COL)
date_text = date_text.replace("%%s", "%s")
date_text = f"""<Group name="date" x="0" y="0" width="450" height="450">
  {AMB_HIDE}
{ind(date_text, 2)}
</Group>"""

# ------------------------------------------------------------------ Juggluco glucose + trend arrow (kept in AOD)
G_SIZE = 96
GH = 120
G_CY = round(BASELINE + 47)                            # vertical centre of the glucose digits (between time and age)
GY = G_CY - GH // 2
G_ARROW_S = 68
G_VALUE_RIGHT = 279                                    # abs x of the value's right edge ("266" is ~184 px wide)
GX, GW = 70, 310
ARW_SLOT = 64                                          # trend-arrow slot (square), right of the digits
ARW_X, ARW_IMG = 280, 56

# ------------------------------------------------------------------ reading age (below glucose)
AGE_SIZE = 32
AGE_W, AGE_H = 240, 40

# ------------------------------------------------------------------ bezel halo (hidden in AOD)
# Wear OS matches the user's saved provider choices to slots by their POSITION in this file, not by slotId: a slot
# inserted before the others shifts every choice (glucose slot got the arrow, age slot got heart rate...), and the
# watch's editor only handles 5 slots. So the slot list stays exactly 13, 18, 15, 11, 12: never add a sixth one.
# The coloured ring is drawn from inside slot 15; here only the grey base ring is drawn first.
halo_under = ind(halo_base(), 4) if HALO_ENABLED else ""

# ------------------------------------------------------------------ assemble
# Order = z-order: slots that overlap (arrow and age over the transparent edges of glucose) must come after it.
# Two secondary slots side by side, same size and style whatever the user assigns to them.
slots = "\n".join(
    ind(s, 4)
    for s in (
        glucose_slot(SLOT_GLUCOSE, GX, GY, GW, GH, G_SIZE, G_ARROW_S, G_VALUE_RIGHT),
        arrow_slot(SLOT_ARROW, ARW_X, G_CY, ARW_SLOT, ARW_IMG),
        age_slot(SLOT_AGE, CX - AGE_W // 2, G_CY + 35, AGE_W, AGE_H, AGE_SIZE),
        cell_slot(SLOT_CELL1, "slot_top_label", COL1_X, ROW_Y, CELL_W, CELL_H, "WATCH_BATTERY", "SHORT_TEXT", ALL5),
        cell_slot(SLOT_CELL2, "slot_bottom_label", COL2_X, ROW_Y, CELL_W, CELL_H, "STEP_COUNT", "SHORT_TEXT", ALL5),
    )
)

xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!--
    JugglucoTBR - Watch Face Format v2 (Wear OS 5), layout v7.
    Based on android/wear-os-samples WatchFaceFormat (SimpleDigital, Complications, Weather).
    GENERATED by tools/generate_watchface.py - edit the generator, not this file.

    Native (no complication needed): date (uppercase), time hh:mm (centred) + seconds (smaller, to its right).
    Complication slots (all user-editable; ids 11, 12, 13, 15, 18; never reuse 1..7, 14, 16, 17 or 19)
      13 glucose             Juggluco NumberDataSourceService (small image, stays visible in AOD)
      18 trend arrow         Juggluco ArrowDataSourceService (small image, right of the digits, visible in AOD)
      15 reading age         Juggluco TimeStampComplicationService (directly below glucose); it also draws the bezel halo
      Two secondary slots side by side (icon + value, no container), editor names "Bottom left" / "Bottom right":
      11 bottom left         default: battery
      12 bottom right        default: step count
    Bezel halo: closed ring coloured by reading age, drawn from inside slot 15 (RANGED_VALUE = age in seconds);
    dim grey when that slot is empty / not RANGED_VALUE; hidden in AOD.
    Theme palette ([CONFIGURATION.theme.N]): 0 = accent (glucose + arrow), 1 = primary text (time).
    Always-on display: only hh:mm (no seconds), slot 13 and slot 18 remain visible.
-->
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="17:51:32"/>
  <UserConfigurations>
    <ColorConfiguration id="theme" defaultValue="0" displayName="colors_label" screenReaderText="colors_label">
{theme_opts}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
{halo_under}
    {clock}
{ind(seconds_text, 4)}
{ind(date_text, 4)}
{slots}
  </Scene>
</WatchFace>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(xml, encoding="utf-8", newline="\n")
print(f"written {OUT} ({len(xml)} bytes)")
print(f"time baseline={BASELINE:.1f} glucose slot y={GY}..{GY + GH} age y={G_CY + 35} row y={ROW_Y}")
