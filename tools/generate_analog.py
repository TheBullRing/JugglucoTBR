"""Generates app-analog/src/main/res/raw/watchface.xml for JugglucoTBR Analog.

Same Juggluco data and the same five complication slots as the digital face (building blocks in wff_common.py),
laid out around a classic analog dial (450x450 canvas, round screen, pure black background).

            . 12 .                    12 hour ticks (3/6/9/12 longer), inside the bezel halo
         126 [arrow]                  glucose (slot 13) + trend arrow (slot 18), upper half, drawn OVER the hands
           0 min                      reading age (slot 15); it also draws the bezel halo
        ( hour/min/sec hands )        AnalogClock, pivot on the centre
       slot 11   slot 12              two secondary slots side by side (defaults: battery // step count)
         SAT 15 NOV                   date (native, hidden in AOD)

Z-order = file order: halo base ring, ticks, hands, hub, then the complication slots and the date, so the glucose
digits stay readable when a hand passes behind them.
Always-on display: ticks, hour + minute hands, hub, glucose slot and trend arrow (no seconds hand, date, age or halo).

The hand images (res/drawable-nodpi/{hour,minute,second}_hand.png, white, tinted by the theme) are drawn by
tools/generate_analog_assets.py from the HANDS table in wff_common.py.

Run:  python tools/generate_analog.py
"""
import math
from pathlib import Path

from wff_common import (
    AMB_HIDE, ALL5, CELL_H, CELL_W, CX, DATE_COL, GREY, HALO_ENABLED, HANDS, PRIMARY, ACCENT,
    SLOT_AGE, SLOT_ARROW, SLOT_CELL1, SLOT_CELL2, SLOT_GLUCOSE,
    age_slot, arrow_slot, cell_slot, glucose_slot, halo_base, ind, theme_opts,
)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app-analog" / "src" / "main" / "res" / "raw" / "watchface.xml"

TICK_MINOR = "#ff8a8a8a"
TICK_OUTER, TICK_MAJOR_INNER, TICK_MINOR_INNER = 208, 184, 196   # radii (px) from the centre; halo inner edge is 217.5
TICK_MAJOR_W, TICK_MINOR_W = 6, 4


# ------------------------------------------------------------------ dial ticks
def tick(i):
    major = i % 3 == 0
    a = math.radians(i * 30)
    ux, uy = math.sin(a), -math.cos(a)
    r0 = TICK_MAJOR_INNER if major else TICK_MINOR_INNER
    color = PRIMARY if major else TICK_MINOR
    w = TICK_MAJOR_W if major else TICK_MINOR_W
    return (
        f'  <Line startX="{CX + ux * r0:.1f}" startY="{CX + uy * r0:.1f}" '
        f'endX="{CX + ux * TICK_OUTER:.1f}" endY="{CX + uy * TICK_OUTER:.1f}">\n'
        f'    <Stroke color="{color}" thickness="{w}" cap="ROUND"/>\n'
        f'  </Line>'
    )


ticks = "<PartDraw x=\"0\" y=\"0\" width=\"450\" height=\"450\">\n" + "\n".join(tick(i) for i in range(12)) + "\n</PartDraw>"


# ------------------------------------------------------------------ hands
def hand(tag, res, tint, extra="", hide_ambient=False):
    w, length, tail = HANDS[res]
    pivot_y = length / (length + tail)
    inner = ""
    if hide_ambient:
        inner += f"\n    {AMB_HIDE}"
    inner += extra
    body = f">{inner}\n  </{tag}>" if inner else "/>"
    return (
        f'  <{tag} resource="{res}" x="{CX - w // 2}" y="{CX - length}" width="{w}" height="{length + tail}" '
        f'pivotX="0.5" pivotY="{pivot_y:.4f}" tintColor="{tint}"{body}'
    )


clock = f"""<AnalogClock x="0" y="0" width="450" height="450">
{hand("HourHand", "hour_hand", PRIMARY)}
{hand("MinuteHand", "minute_hand", PRIMARY)}
{hand("SecondHand", "second_hand", ACCENT, extra=chr(10) + '    <Sweep frequency="15"/>', hide_ambient=True)}
</AnalogClock>"""

hub = f"""<PartDraw x="0" y="0" width="450" height="450">
  <Ellipse x="{CX - 9}" y="{CX - 9}" width="18" height="18">
    <Fill color="{PRIMARY}"/>
  </Ellipse>
</PartDraw>"""

# ------------------------------------------------------------------ Juggluco glucose + trend arrow + reading age (upper half)
G_SIZE, GH = 80, 100
G_CY = 112                                      # glucose digits centred here (y = 62..162, clear of the status icon)
GY = G_CY - GH // 2
GX, GW = 70, 310
G_ARROW_S = 56
G_VALUE_RIGHT = 270                             # abs x of the value's right edge for text providers
ARW_SLOT, ARW_IMG, ARW_X = 56, 48, 272          # image providers: digits are ~87 px wide, arrow floats to their right
AGE_SIZE, AGE_W, AGE_H = 26, 200, 34
AGE_Y = 166

# ------------------------------------------------------------------ bottom cells + date
COL1_X, COL2_X, ROW_Y = 80, 230, 290
DATE_Y, DATE_H, DATE_SIZE = 350, 36, 28
date_text = f"""<Group name="date" x="0" y="0" width="450" height="450">
  {AMB_HIDE}
  <PartText x="105" y="{DATE_Y}" width="240" height="{DATE_H}">
    <Text align="CENTER">
      <Font family="inter_bold" size="{DATE_SIZE}" color="{DATE_COL}">
        <Upper>
          <Template><![CDATA[%s %s %s]]>
            <Parameter expression="[DAY_OF_WEEK_S]"/>
            <Parameter expression="[DAY]"/>
            <Parameter expression="[MONTH_S]"/>
          </Template>
        </Upper>
      </Font>
    </Text>
  </PartText>
</Group>"""

# Slot order must stay 13, 18, 15, 11, 12 (Wear OS matches saved provider choices by position; max 5 slots).
slots = "\n".join(
    ind(s, 4)
    for s in (
        glucose_slot(SLOT_GLUCOSE, GX, GY, GW, GH, G_SIZE, G_ARROW_S, G_VALUE_RIGHT),
        arrow_slot(SLOT_ARROW, ARW_X, G_CY, ARW_SLOT, ARW_IMG),
        age_slot(SLOT_AGE, CX - AGE_W // 2, AGE_Y, AGE_W, AGE_H, AGE_SIZE),
        cell_slot(SLOT_CELL1, "slot_top_label", COL1_X, ROW_Y, CELL_W, CELL_H, "WATCH_BATTERY", "SHORT_TEXT", ALL5),
        cell_slot(SLOT_CELL2, "slot_bottom_label", COL2_X, ROW_Y, CELL_W, CELL_H, "STEP_COUNT", "SHORT_TEXT", ALL5),
    )
)

halo_under = ind(halo_base(), 4) if HALO_ENABLED else ""

xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!--
    JugglucoTBR Analog - Watch Face Format v2 (Wear OS 5).
    GENERATED by tools/generate_analog.py - edit the generator, not this file.

    Native (no complication needed): 12 hour ticks, hour / minute / second hands, date (uppercase).
    Complication slots (same ids, order and providers as the digital face; ids 11, 12, 13, 15, 18):
      13 glucose             Juggluco NumberDataSourceService (upper half, over the hands, visible in AOD)
      18 trend arrow         Juggluco ArrowDataSourceService (right of the digits, visible in AOD)
      15 reading age         Juggluco TimeStampComplicationService (below glucose); it also draws the bezel halo
      11 bottom left         default: battery
      12 bottom right        default: step count
    Theme palette ([CONFIGURATION.theme.N]): 0 = accent (glucose, arrow, second hand), 1 = primary (hands, hub, hour ticks).
    Always-on display: ticks, hour + minute hands, glucose slot and trend arrow remain visible.
-->
<WatchFace width="450" height="450" clipShape="CIRCLE">
  <Metadata key="CLOCK_TYPE" value="ANALOG"/>
  <Metadata key="PREVIEW_TIME" value="10:09:30"/>
  <UserConfigurations>
    <ColorConfiguration id="theme" defaultValue="0" displayName="colors_label" screenReaderText="colors_label">
{theme_opts}
    </ColorConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
{halo_under}
{ind(ticks, 4)}
{ind(clock, 4)}
{ind(hub, 4)}
{ind(date_text, 4)}
{slots}
  </Scene>
</WatchFace>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(xml, encoding="utf-8", newline="\n")
print(f"written {OUT} ({len(xml)} bytes)")
