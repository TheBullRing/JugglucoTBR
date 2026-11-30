"""Regenerates the analog face images: hand bitmaps (real resources), icon and a mock-up preview.

The hands are white (the face tints them with the theme); sizes come from HANDS in wff_common.py.
The preview is a drawn mock-up of the intended layout (see generate_analog.py), not an emulator capture.

Run: python tools/generate_analog_assets.py   (needs Pillow)
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from wff_common import HANDS

ROOT = Path(__file__).resolve().parent.parent
DRAW = ROOT / "app-analog/src/main/res/drawable-nodpi"
PREV = ROOT / "docs/previews"
FONTS = ROOT / "shared/res/font"
DRAW.mkdir(parents=True, exist_ok=True)
PREV.mkdir(parents=True, exist_ok=True)
BOLD, REG = str(FONTS / "inter_bold.ttf"), str(FONTS / "inter_regular.ttf")

ACCENT = (0x62, 0xA8, 0xFF)
WHITE = (255, 255, 255)
TICK_MINOR = (0x8A, 0x8A, 0x8A)
DATE_COL = (0xE0, 0xE0, 0xE0)
GREY = (0xC0, 0xC0, 0xC0)
HALO_OK = (0x4A, 0xDE, 0x80)
SS = 4          # supersample
N = 450
CX = 225


def hand_image(w, length, tail, color=WHITE):
    """Transparent PNG, w x (length + tail): rounded bar, pivot at y = length."""
    im = Image.new("RGBA", (w * SS, (length + tail) * SS), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * SS - 1, (length + tail) * SS - 1], radius=w * SS // 2,
                                         fill=color + (255,))
    return im.resize((w, length + tail), Image.LANCZOS)


for name, (w, length, tail) in HANDS.items():
    hand_image(w, length, tail).save(DRAW / f"{name}.png")


def polar(r, deg):
    """Point on the dial in supersampled pixels."""
    a = math.radians(deg)
    return (CX + r * math.sin(a)) * SS, (CX - r * math.cos(a)) * SS


def rotated_hand(img, name, deg, color):
    w, length, tail = HANDS[name]
    h = hand_image(w, length, tail, color).resize((w * SS, (length + tail) * SS), Image.LANCZOS)
    pad = Image.new("RGBA", (N * SS, N * SS), (0, 0, 0, 0))
    pad.paste(h, ((CX - w // 2) * SS, (CX - length) * SS), h)
    pad = pad.rotate(-deg, center=(CX * SS, CX * SS), resample=Image.BICUBIC)
    img.alpha_composite(pad)


def render(shape, ambient, h=10, m=9, s=30):
    img = Image.new("RGBA", (N * SS, N * SS), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)

    def text(x, y, t, size, fill, font=BOLD, anchor="mm"):
        d.text((x * SS, y * SS), t, font=ImageFont.truetype(font, int(size * SS)), fill=fill, anchor=anchor)

    if not ambient:
        d.ellipse([4 * SS, 4 * SS, (N - 4) * SS, (N - 4) * SS], outline=HALO_OK, width=7 * SS)
    for i in range(12):
        major = i % 3 == 0
        r0 = 184 if major else 196
        d.line([polar(r0, i * 30), polar(208, i * 30)], fill=WHITE if major else TICK_MINOR,
               width=(6 if major else 4) * SS)
    # glucose + arrow + reading age
    text(CX - 12, 112 + 0.364 * 80, "128", 80, ACCENT, anchor="ms")
    ax, ay = 296, 112
    d.line([((ax - 14) * SS, (ay + 14) * SS), ((ax + 8) * SS, (ay - 8) * SS)], fill=ACCENT, width=6 * SS)
    d.polygon([((ax + 14) * SS, (ay - 14) * SS), ((ax + 14) * SS, (ay + 4) * SS), ((ax - 4) * SS, (ay - 14) * SS)],
              fill=ACCENT)
    if not ambient:
        text(CX, 183, "0 min", 26, GREY, REG)
        text(CX, 368, "SAT 15 NOV", 28, DATE_COL)
        text(155, 313, "97%", 22, (0x5F, 0xBF, 0x7A), REG)
        text(305, 313, "3168", 22, (0xD8, 0xD8, 0xD8), REG)
    # hands (hour, minute), hub, second hand
    rotated_hand(img, "hour_hand", (h % 12 + m / 60) * 30, WHITE)
    rotated_hand(img, "minute_hand", (m + s / 60) * 6, WHITE)
    if not ambient:
        rotated_hand(img, "second_hand", s * 6, ACCENT)
    d = ImageDraw.Draw(img)
    d.ellipse([(CX - 9) * SS, (CX - 9) * SS, (CX + 9) * SS, (CX + 9) * SS], fill=WHITE)
    img = img.resize((N, N), Image.LANCZOS)
    mask = Image.new("L", (N * 4, N * 4), 0)
    md = ImageDraw.Draw(mask)
    if shape == "round":
        md.ellipse([0, 0, N * 4 - 1, N * 4 - 1], fill=255)
    else:
        md.rounded_rectangle([0, 0, N * 4 - 1, N * 4 - 1], radius=60 * 4, fill=255)
    out = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask.resize((N, N), Image.LANCZOS))
    return out


render("round", False).save(DRAW / "preview.png")
render("round", False).save(PREV / "analog_preview_round.png")
render("round", True).save(PREV / "analog_preview_ambient.png")


def icon(size):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([s * .06, s * .06, s * .94, s * .94], outline=ACCENT, width=int(s * .035))
    c = s / 2
    d.line([(c, c), (c, s * .22)], fill=WHITE, width=int(s * .045))                       # minute hand (12)
    d.line([(c, c), (c + s * .17, c + s * .17 * 0.577)], fill=WHITE, width=int(s * .06))  # hour hand (~4)
    d.ellipse([c - s * .04, c - s * .04, c + s * .04, c + s * .04], fill=ACCENT)
    return im.resize((size, size), Image.LANCZOS)


icon(192).save(DRAW / "icon.png")
print("ok")
