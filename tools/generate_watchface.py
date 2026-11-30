"""Generates app/src/main/res/raw/watchface.xml for JugglucoTBR.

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
or a text. Slot 19 reads the numeric age from the original TimeStampComplicationService; see halo_slot().
Set HALO_ENABLED = False to drop the halo slot completely.
Complications are secondary: icon + value + small caption (the provider's title, when it has one), no containers.
Always-on display keeps only hh:mm (centred, regular weight), the glucose slot and the trend arrow.

Slot ids are 11, 12, 13, 15, 18, 19 (14, 16 and 17 were retired; never reuse them): ids 1..7 were
used by earlier layouts, and Wear OS keeps the provider a user
picked per slot id, so re-using them made old choices (bell, battery...) show up in the wrong place.

Run:  python tools/generate_watchface.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "app" / "src" / "main" / "res" / "raw" / "watchface.xml"

ACCENT = "[CONFIGURATION.theme.0]"
PRIMARY = "[CONFIGURATION.theme.1]"
GREY = "#ffc0c0c0"          # reading age, seconds
DATE_COL = "#ffe0e0e0"      # date
CELL_TEXT = "#ffd8d8d8"     # complication values (secondary)
CELL_TITLE = "#ff909090"    # complication caption (provider title)
CELL_ICON = "#ffb8b8b8"     # complication icons
AMB_HIDE = '<Variant mode="AMBIENT" target="alpha" value="0"/>'

JUGGLUCO = "tk.glucodata"
GLUCOSE_PROVIDER = f"{JUGGLUCO}/{JUGGLUCO}.glucosecomplication.NumberDataSourceService"
ARROW_PROVIDER = f"{JUGGLUCO}/{JUGGLUCO}.glucosecomplication.ArrowDataSourceService"
AGE_PROVIDER = f"{JUGGLUCO}/{JUGGLUCO}.glucosecomplication.TimeStampComplicationService"

TEXT = "[COMPLICATION.TEXT]"
TITLE = "[COMPLICATION.TITLE]"
MONO = "[COMPLICATION.MONOCHROMATIC_IMAGE]"
SMALL = "[COMPLICATION.SMALL_IMAGE]"

CX = 225  # central axis

# slot ids (see module docstring: never reuse 1..7 or 14)
SLOT_CELL1, SLOT_CELL2, SLOT_GLUCOSE, SLOT_AGE = 11, 12, 13, 15
SLOT_ARROW = 18


# ------------------------------------------------------------------ helpers
def ind(s, n):
    pad = " " * n
    return "\n".join(pad + l if l.strip() else l for l in s.split("\n"))


def part_text(x, y, w, h, size, color, expr, family="inter_regular", align="CENTER",
              max_lines=None, fmt="%s"):
    ml = f' maxLines="{max_lines}"' if max_lines else ""
    return (
        f'<PartText x="{x}" y="{y}" width="{w}" height="{h}">\n'
        f'  <Text align="{align}" ellipsis="TRUE"{ml}>\n'
        f'    <Font family="{family}" size="{size}" color="{color}">\n'
        f'      <Template><![CDATA[{fmt}]]>\n'
        f'        <Parameter expression="{expr}"/>\n'
        f'      </Template>\n'
        f'    </Font>\n'
        f'  </Text>\n'
        f'</PartText>'
    )


def part_image(x, y, w, h, res, tint=None):
    t = f' tintColor="{tint}"' if tint else ""
    return f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}"{t}>\n  <Image resource="{res}"/>\n</PartImage>'


def expr(name, body):
    return f'<Expression name="{name}"><![CDATA[{body}]]></Expression>'


# ------------------------------------------------------------------ bezel halo: data freshness colour
# A closed ring hugging the bezel (outer edge 224.5 px, inner edge 217.5 px). The nearest content is the seconds
# (radius ~211 px) and the bottom cells' corners (radius ~206 px), so nothing is touched.
HALO_W = 7
HALO_BOX = 2 * CX - 2 * (CX - 221)       # ellipse box 442 px: centre-line radius 221 px
HALO_OFF = CX - HALO_BOX // 2            # 4 px
HALO_NODATA = "#ff404040"                # slot empty / provider without data: dim grey (also the layer under the ring)
HALO_OK = "#ff4ADE80"                    # fresh reading: soft green
HALO_WARN = "#fff59e0b"                  # ageing reading: amber
HALO_ALERT = "#ffff3b30"                 # old reading: red
# Reading age in seconds, from the numeric RANGED_VALUE of Juggluco's TimeStampComplicationService (the only numeric
# value the original Juggluco exposes; the glucose itself is only a bitmap or a text, which WFF cannot compare).
# 5 min sensors (Dexcom) show ages up to ~5:30 right before the next reading, hence the 7 min green limit.
AGE_WARN, AGE_ALERT = 420, 900           # >= 7 min amber, >= 15 min red
HALO_ENABLED = True
HALO_VALUE = "[COMPLICATION.RANGED_VALUE_VALUE]"


def halo_ring(color):
    return (
        f'<PartDraw x="0" y="0" width="450" height="450">\n'
        f'  <Ellipse x="{HALO_OFF}" y="{HALO_OFF}" width="{HALO_BOX}" height="{HALO_BOX}">\n'
        f'    <Stroke color="{color}" thickness="{HALO_W}"/>\n'
        f'  </Ellipse>\n'
        f'</PartDraw>'
    )


def halo_base():
    """Always-present dim ring: shown when the halo slot is empty or its provider has no data."""
    return (
        f'<PartDraw x="0" y="0" width="450" height="450">\n'
        f'  {AMB_HIDE}\n'
        f'  <Ellipse x="{HALO_OFF}" y="{HALO_OFF}" width="{HALO_BOX}" height="{HALO_BOX}">\n'
        f'    <Stroke color="{HALO_NODATA}" thickness="{HALO_W}"/>\n'
        f'  </Ellipse>\n'
        f'</PartDraw>'
    )


def halo_condition():
    """Coloured ring chosen from the RANGED_VALUE (reading age in seconds) of the reading-age slot.

    It lives INSIDE the reading-age slot (slot 15): the editor only handles 5 complication slots, so a sixth slot for
    the halo pushed another one out (the glucose slot disappeared). Compare branches are tried in order and the first
    true one wins (only >= is needed); Default = fresh.
    """
    levels = [
        ("a_alert", f"{HALO_VALUE} >= {AGE_ALERT}", HALO_ALERT),
        ("a_warn", f"{HALO_VALUE} >= {AGE_WARN}", HALO_WARN),
    ]
    exprs = "\n".join(f"    {expr(n, e)}" for n, e, _ in levels)
    compares = "\n".join(
        f'  <Compare expression="{n}">\n{ind(halo_ring(c), 4)}\n  </Compare>' for n, _, c in levels
    )
    return f"""<Condition>
  <Expressions>
{exprs}
  </Expressions>
{compares}
  <Default>
{ind(halo_ring(HALO_OK), 4)}
  </Default>
</Condition>"""


# ------------------------------------------------------------------ secondary cells (icon + value + caption)
# Two cells side by side ("1 | 2"), no background, centred on the axis below the reading age.
CELL_W, CELL_H = 140, 46
COL1_X, COL2_X = 80, 230
ROW_Y = 326
ICON_X, ICON_S = 20, 26
TXT_X = 52
CELL_FONT, TITLE_FONT = 22, 13


def single_y(h=CELL_H):
    return (h - 30) // 2


def text_block(x, w, h, align):
    """Value with the provider's title as a small caption underneath when the provider supplies one."""
    return f"""<Condition>
  <Expressions>
    {expr("c_title", f"{TITLE} != null")}
  </Expressions>
  <Compare expression="c_title">
{ind(part_text(x, 2, w, 28, CELL_FONT, CELL_TEXT, TEXT, align=align), 4)}
{ind(part_text(x, 28, w, 16, TITLE_FONT, CELL_TITLE, TITLE, align=align, max_lines=1), 4)}
  </Compare>
  <Default>
{ind(part_text(x, single_y(h), w, 30, CELL_FONT, CELL_TEXT, TEXT, align=align), 4)}
  </Default>
</Condition>"""


def cell_short(w, h):
    iy = (h - ICON_S) // 2
    return f"""<Complication type="SHORT_TEXT">
  <Condition>
    <Expressions>
      {expr("c_img", f"{MONO} != null")}
    </Expressions>
    <Compare expression="c_img">
{ind(part_image(ICON_X, iy, ICON_S, ICON_S, MONO, CELL_ICON), 6)}
{ind(text_block(TXT_X, w - TXT_X - 2, h, "START"), 6)}
    </Compare>
    <Default>
{ind(text_block(4, w - 8, h, "CENTER"), 6)}
    </Default>
  </Condition>
</Complication>"""


def cell_long(w, h):
    return f"""<Complication type="LONG_TEXT">
{ind(text_block(6, w - 12, h, "CENTER"), 2)}
</Complication>"""


def cell_ranged(w, h):
    return f"""<Complication type="RANGED_VALUE">
{ind(text_block(4, w - 8, h, "CENTER"), 2)}
</Complication>"""


def cell_goal(w, h):
    return f"""<Complication type="GOAL_PROGRESS">
{ind(text_block(4, w - 8, h, "CENTER"), 2)}
</Complication>"""


def cell_small(w, h):
    s = h - 6
    return f"""<Complication type="SMALL_IMAGE">
{ind(part_image((w - s) // 2, 3, s, s, SMALL), 2)}
</Complication>"""


CELLS = {
    "SHORT_TEXT": cell_short,
    "LONG_TEXT": cell_long,
    "RANGED_VALUE": cell_ranged,
    "GOAL_PROGRESS": cell_goal,
    "SMALL_IMAGE": cell_small,
}
ALL5 = ["SHORT_TEXT", "LONG_TEXT", "RANGED_VALUE", "GOAL_PROGRESS", "SMALL_IMAGE"]


def cell_slot(slot_id, label, x, y, w, h, provider, provider_type, types, primary=None, primary_type=None):
    body = "\n".join(ind(CELLS[t](w, h), 2) for t in types)
    prim = f' primaryProvider="{primary}" primaryProviderType="{primary_type}"' if primary else ""
    return f"""<ComplicationSlot x="{x}" y="{y}" width="{w}" height="{h}" slotId="{slot_id}" displayName="{label}" isCustomizable="TRUE" supportedTypes="{' '.join(types)} EMPTY">
  {AMB_HIDE}
  <DefaultProviderPolicy defaultSystemProvider="{provider}" defaultSystemProviderType="{provider_type}"{prim}/>
  <BoundingRoundBox x="0" y="0" width="{w}" height="{h}" cornerRadius="8" outlinePadding="2.0"/>
{body}
</ComplicationSlot>"""


# ------------------------------------------------------------------ vertical metrics (Inter)
# Text is centred in its box; Inter's baseline sits ~0.364 em below the box centre and digits are ~0.73 em tall.
BASE_K = 0.364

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
G_ARROW_ABS = G_VALUE_RIGHT + 8                        # value + arrow block is centred on the axis
GX, GW = 70, 310
# SMALL_IMAGE / MONOCHROMATIC_IMAGE providers (e.g. Number). The provider scales the digits to 87 % of the image
# width, so a 120 px image gives ~104 px wide digits. The digits are the anchor: centred exactly on the axis (like
# hh:mm), and the trend-arrow slot (slot 18) floats to their right with a fixed margin, whatever the arrow does.
G_IMG = GH
G_IMG_CX = CX
G_IMG_X = G_IMG_CX - GX - G_IMG // 2
ARW_SLOT = 64                                          # trend-arrow slot (square), right of the digits
ARW_X, ARW_IMG = 280, 56
G_TXT_W = G_VALUE_RIGHT - GX
G_ARROW_X = G_ARROW_ABS - GX
G_ARROW_Y = (GH - G_ARROW_S) // 2


def glucose_slot(slot_id):
    types = "SHORT_TEXT LONG_TEXT SMALL_IMAGE MONOCHROMATIC_IMAGE"
    return f"""<ComplicationSlot x="{GX}" y="{GY}" width="{GW}" height="{GH}" slotId="{slot_id}" displayName="glucose_complication_label" isCustomizable="TRUE" supportedTypes="{types} EMPTY">
  <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" primaryProvider="{GLUCOSE_PROVIDER}" primaryProviderType="SMALL_IMAGE"/>
  <BoundingBox x="0" y="0" width="{GW}" height="{GH}" outlinePadding="2.0"/>
  <Complication type="SHORT_TEXT">
    <Condition>
      <Expressions>
        {expr("g_img", f"{MONO} != null")}
        {expr("g_small", f"{SMALL} != null")}
      </Expressions>
      <Compare expression="g_img">
{ind(part_text(0, 0, G_TXT_W, GH, G_SIZE, ACCENT, TEXT, "inter_bold", align="END"), 8)}
{ind(part_image(G_ARROW_X, G_ARROW_Y, G_ARROW_S, G_ARROW_S, MONO, ACCENT), 8)}
      </Compare>
      <Compare expression="g_small">
{ind(part_text(0, 0, G_TXT_W, GH, G_SIZE, ACCENT, TEXT, "inter_bold", align="END"), 8)}
{ind(part_image(G_ARROW_X, G_ARROW_Y, G_ARROW_S, G_ARROW_S, SMALL), 8)}
      </Compare>
      <Default>
{ind(part_text(0, 0, GW, GH, G_SIZE, ACCENT, TEXT, "inter_bold"), 8)}
      </Default>
    </Condition>
  </Complication>
  <Complication type="LONG_TEXT">
{ind(part_text(0, 0, GW, GH, 40, ACCENT, TEXT, "inter_bold", max_lines=1), 4)}
  </Complication>
  <Complication type="SMALL_IMAGE">
{ind(part_image(G_IMG_X, 0, G_IMG, G_IMG, SMALL), 4)}
  </Complication>
  <Complication type="MONOCHROMATIC_IMAGE">
{ind(part_image(G_IMG_X, 0, G_IMG, G_IMG, MONO, ACCENT), 4)}
  </Complication>
</ComplicationSlot>"""


# ------------------------------------------------------------------ trend arrow, right next to the glucose digits
def arrow_slot(slot_id):
    s, i = ARW_SLOT, ARW_IMG
    o = (s - i) // 2
    return f"""<ComplicationSlot x="{ARW_X}" y="{G_CY - s // 2}" width="{s}" height="{s}" slotId="{slot_id}" displayName="arrow_complication_label" isCustomizable="TRUE" supportedTypes="SMALL_IMAGE MONOCHROMATIC_IMAGE EMPTY">
  <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" primaryProvider="{ARROW_PROVIDER}" primaryProviderType="SMALL_IMAGE"/>
  <BoundingBox x="0" y="0" width="{s}" height="{s}" outlinePadding="2.0"/>
  <Complication type="SMALL_IMAGE">
{ind(part_image(o, o, i, i, SMALL), 4)}
  </Complication>
  <Complication type="MONOCHROMATIC_IMAGE">
{ind(part_image(o, o, i, i, MONO, ACCENT), 4)}
  </Complication>
</ComplicationSlot>"""


# ------------------------------------------------------------------ reading age (below glucose)
AGE_SIZE = 32


def age_slot(slot_id):
    """Reading age text + (RANGED_VALUE only) the bezel halo, both from the same provider.

    The slot covers the whole screen so the ring can be drawn from inside it; only the BoundingBox (the text area)
    is the tappable / highlighted part in the editor.
    """
    w, h = 240, 40
    x, y = CX - w // 2, G_CY + 35
    minutes = 'numberFormat(&quot;#&quot;, floor([COMPLICATION.RANGED_VALUE_VALUE] / 60))'
    halo = ind(halo_condition(), 4) + "\n" if HALO_ENABLED else ""
    return f"""<ComplicationSlot x="0" y="0" width="450" height="450" slotId="{slot_id}" displayName="age_complication_label" isCustomizable="TRUE" supportedTypes="RANGED_VALUE SHORT_TEXT EMPTY">
  {AMB_HIDE}
  <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" primaryProvider="{AGE_PROVIDER}" primaryProviderType="RANGED_VALUE"/>
  <BoundingBox x="{x}" y="{y}" width="{w}" height="{h}" outlinePadding="2.0"/>
  <Complication type="RANGED_VALUE">
{halo}    <PartText x="{x}" y="{y}" width="{w}" height="{h}">
      <Text align="CENTER" ellipsis="TRUE" maxLines="1">
        <Font family="inter_regular" size="{AGE_SIZE}" color="{GREY}">
          <Template><![CDATA[%s %s]]>
            <Parameter expression="{minutes}"/>
            <Parameter expression="min_ago"/>
          </Template>
        </Font>
      </Text>
    </PartText>
  </Complication>
  <Complication type="SHORT_TEXT">
{ind(part_text(x, y, w, h, AGE_SIZE, GREY, TEXT), 4)}
  </Complication>
</ComplicationSlot>"""


# ------------------------------------------------------------------ themes (accent only; text stays white / grey)
THEMES = [
    ("theme_pixel_blue", "#62A8FF"),
    ("theme_libre_orange", "#F59E0B"),
    ("theme_green", "#22C55E"),
    ("theme_red", "#EF4444"),
    ("theme_purple", "#A855F7"),
    ("theme_cyan", "#22D3EE"),
    ("theme_yellow", "#FACC15"),
    ("theme_monochrome", "#B3B3B3"),
]
theme_opts = "\n".join(
    f'      <ColorOption id="{i}" displayName="{name}" screenReaderText="{name}" colors="{acc} #FFFFFF #333333"/>'
    for i, (name, acc) in enumerate(THEMES)
)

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
        glucose_slot(SLOT_GLUCOSE),
        arrow_slot(SLOT_ARROW),
        age_slot(SLOT_AGE),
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
