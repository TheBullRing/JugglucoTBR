"""Building blocks shared by the watch-face generators (generate_watchface.py = digital, generate_analog.py = analog).

Everything that is not specific to one face lives here: colours, Juggluco providers, XML helpers, the bezel halo,
the secondary complication cells, the glucose / trend-arrow / reading-age slots and the colour themes.
Geometry is always passed in by the caller (the two faces use different layouts).

Slot ids are 11, 12, 13, 15, 18 (14, 16, 17 and 19 were retired; ids 1..7 were used by earlier layouts; never reuse
them): Wear OS keeps the provider a user picked per slot id. The slot ORDER in the file must stay 13, 18, 15, 11, 12.
"""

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

# slot ids (see module docstring)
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
# A closed ring hugging the bezel (outer edge 224.5 px, inner edge 217.5 px).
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
CELL_W, CELL_H = 140, 46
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


# ------------------------------------------------------------------ Juggluco glucose + trend arrow (kept in AOD)
def glucose_slot(slot_id, gx, gy, gw, gh, size, arrow_s, value_right):
    """Glucose slot (x=gx, y=gy, gw x gh). The digits (an image from the provider, or text) are centred on the axis.

    SMALL_IMAGE / MONOCHROMATIC_IMAGE providers (e.g. Number): the provider scales the digits to 87 % of the image
    width. The trend-arrow slot (slot 18) floats to their right with a fixed margin, whatever the arrow does.
    For text providers the value is right-aligned at `value_right` (absolute x) and the arrow image sits 8 px after it.
    """
    types = "SHORT_TEXT LONG_TEXT SMALL_IMAGE MONOCHROMATIC_IMAGE"
    img = gh
    img_x = CX - gx - img // 2
    txt_w = value_right - gx
    arrow_x = value_right + 8 - gx
    arrow_y = (gh - arrow_s) // 2
    long_size = round(gh / 3)
    return f"""<ComplicationSlot x="{gx}" y="{gy}" width="{gw}" height="{gh}" slotId="{slot_id}" displayName="glucose_complication_label" isCustomizable="TRUE" supportedTypes="{types} EMPTY">
  <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" primaryProvider="{GLUCOSE_PROVIDER}" primaryProviderType="SMALL_IMAGE"/>
  <BoundingBox x="0" y="0" width="{gw}" height="{gh}" outlinePadding="2.0"/>
  <Complication type="SHORT_TEXT">
    <Condition>
      <Expressions>
        {expr("g_img", f"{MONO} != null")}
        {expr("g_small", f"{SMALL} != null")}
      </Expressions>
      <Compare expression="g_img">
{ind(part_text(0, 0, txt_w, gh, size, ACCENT, TEXT, "inter_bold", align="END"), 8)}
{ind(part_image(arrow_x, arrow_y, arrow_s, arrow_s, MONO, ACCENT), 8)}
      </Compare>
      <Compare expression="g_small">
{ind(part_text(0, 0, txt_w, gh, size, ACCENT, TEXT, "inter_bold", align="END"), 8)}
{ind(part_image(arrow_x, arrow_y, arrow_s, arrow_s, SMALL), 8)}
      </Compare>
      <Default>
{ind(part_text(0, 0, gw, gh, size, ACCENT, TEXT, "inter_bold"), 8)}
      </Default>
    </Condition>
  </Complication>
  <Complication type="LONG_TEXT">
{ind(part_text(0, 0, gw, gh, long_size, ACCENT, TEXT, "inter_bold", max_lines=1), 4)}
  </Complication>
  <Complication type="SMALL_IMAGE">
{ind(part_image(img_x, 0, img, img, SMALL), 4)}
  </Complication>
  <Complication type="MONOCHROMATIC_IMAGE">
{ind(part_image(img_x, 0, img, img, MONO, ACCENT), 4)}
  </Complication>
</ComplicationSlot>"""


def arrow_slot(slot_id, x, cy, s, i):
    """Trend arrow: square slot of side s, vertically centred on cy, image side i."""
    o = (s - i) // 2
    return f"""<ComplicationSlot x="{x}" y="{cy - s // 2}" width="{s}" height="{s}" slotId="{slot_id}" displayName="arrow_complication_label" isCustomizable="TRUE" supportedTypes="SMALL_IMAGE MONOCHROMATIC_IMAGE EMPTY">
  <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" primaryProvider="{ARROW_PROVIDER}" primaryProviderType="SMALL_IMAGE"/>
  <BoundingBox x="0" y="0" width="{s}" height="{s}" outlinePadding="2.0"/>
  <Complication type="SMALL_IMAGE">
{ind(part_image(o, o, i, i, SMALL), 4)}
  </Complication>
  <Complication type="MONOCHROMATIC_IMAGE">
{ind(part_image(o, o, i, i, MONO, ACCENT), 4)}
  </Complication>
</ComplicationSlot>"""


def age_slot(slot_id, x, y, w, h, size):
    """Reading age text + (RANGED_VALUE only) the bezel halo, both from the same provider.

    The slot covers the whole screen so the ring can be drawn from inside it; only the BoundingBox (the text area)
    is the tappable / highlighted part in the editor.
    """
    minutes = 'numberFormat(&quot;#&quot;, floor([COMPLICATION.RANGED_VALUE_VALUE] / 60))'
    halo = ind(halo_condition(), 4) + "\n" if HALO_ENABLED else ""
    return f"""<ComplicationSlot x="0" y="0" width="450" height="450" slotId="{slot_id}" displayName="age_complication_label" isCustomizable="TRUE" supportedTypes="RANGED_VALUE SHORT_TEXT EMPTY">
  {AMB_HIDE}
  <DefaultProviderPolicy defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" primaryProvider="{AGE_PROVIDER}" primaryProviderType="RANGED_VALUE"/>
  <BoundingBox x="{x}" y="{y}" width="{w}" height="{h}" outlinePadding="2.0"/>
  <Complication type="RANGED_VALUE">
{halo}    <PartText x="{x}" y="{y}" width="{w}" height="{h}">
      <Text align="CENTER" ellipsis="TRUE" maxLines="1">
        <Font family="inter_regular" size="{size}" color="{GREY}">
          <Template><![CDATA[%s %s]]>
            <Parameter expression="{minutes}"/>
            <Parameter expression="min_ago"/>
          </Template>
        </Font>
      </Text>
    </PartText>
  </Complication>
  <Complication type="SHORT_TEXT">
{ind(part_text(x, y, w, h, size, GREY, TEXT), 4)}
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


# ------------------------------------------------------------------ analog hands (used by generate_analog.py and
# generate_analog_assets.py, which draws the matching PNGs): resource name -> (width, length above pivot, tail below pivot)
HANDS = {
    "hour_hand": (16, 110, 22),
    "minute_hand": (12, 170, 26),
    "second_hand": (6, 192, 42),
}
