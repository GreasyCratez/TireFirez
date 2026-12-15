"""The Tire Firez face print (0.4.0): the flat artwork that is laid on the 3D box by tools/render_pedal.py.

    python tools/face_paint.py            writes tools/chassis/face.png (the texture)

Our own design, not a copy of any product: the freak-lab stompbox of the earlier skins as a charcoal enamel box under a
cream and orange screen print.
- the Greasy.wtf mark in a banner at the top, the TIRE FIREZ wordmark with flames licking off the letters;
- eight knobs in three rows (orange caps: Shift, Nightmare, Smolder; cream caps: the rest), a printed scale round every
  knob and the name under it (a standing knob hides what is behind it, never what is under it);
- a printed tag, a picture window with the burning tyre, a lamp and the ENGAGE footswitch with its BYPASS / BURN caption.
Everything is drawn from code with fixed seeds. Nothing is traced or copied. MIT, (c) 2026 GreasyCratez.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402

K = 5                                                # texture pixels per face unit
FONT_ARCHIVO = os.path.join(HERE, "fonts", "ArchivoBlack-Regular.ttf")
FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")

CHAR = (54, 52, 54)                                  # the enamel (the 3D box uses the same colour)
CREAM = (244, 238, 226)
PLUM = (236, 230, 216)                               # label ink on the charcoal (name kept from the pilot)
DARK = (16, 15, 17)
ORANGE = (250, 118, 30)
AMBER = (255, 196, 70)
HOT = (255, 236, 170)
INK = (14, 12, 14)


def value_noise(w, h, cell, rng, sx=1.0):
    cw = max(1, int(cell * sx))
    small = rng.random((h // cell + 3, w // cw + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w + 2 * cw, h + 2 * cell), Image.BICUBIC)
    return np.asarray(im.crop((cw, cell, cw + w, cell + h)), np.float32) / 255.0


def font(path, size):
    return ImageFont.truetype(path, int(round(size * K)))


def P(pts):
    return [(x * K, y * K) for x, y in pts]


class Canvas:
    def __init__(self, base):
        self.im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def refresh(self):
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def text(self, xy, s, size, fill=CREAM, path=FONT_ARCHIVO, track=0.0, anchor="mm"):
        """Tracked text centred (or left / right anchored) on xy, in face units."""
        f = font(path, size)
        ws = [self.d.textlength(ch, font=f) for ch in s]
        total = sum(ws) + track * K * (len(s) - 1)
        x = xy[0] * K - (total / 2 if anchor[0] == "m" else (total if anchor[0] == "r" else 0))
        for ch, w_ in zip(s, ws):
            self.d.text((x, xy[1] * K), ch, font=f, fill=tuple(fill) + (255,), anchor="l" + anchor[1])
            x += w_ + track * K
        return total / K

    def line(self, pts, w=1.0, fill=CREAM, alpha=255):
        self.d.line(P(pts), fill=tuple(fill) + (alpha,), width=max(1, int(round(w * K))), joint="curve")

    def disc(self, cx, cy, r, fill, alpha=255):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=tuple(fill) + (alpha,))

    def ring(self, cx, cy, r, w, fill, alpha=255):
        self.d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], outline=tuple(fill) + (alpha,),
                       width=max(1, int(round(w * K))))

    def rrect(self, box, r, fill=None, outline=None, w=1.0, alpha=255):
        self.d.rounded_rectangle([v * K for v in box], radius=r * K, fill=None if fill is None else tuple(fill) + (alpha,),
                                 outline=None if outline is None else tuple(outline) + (alpha,), width=max(1, int(round(w * K))))

    def paste_mask(self, mask, xy, fill, alpha=255):
        layer = Image.new("RGBA", mask.size, tuple(fill) + (255,))
        layer.putalpha(mask.point(lambda v: v * alpha // 255))
        self.im.alpha_composite(layer, (int(round(xy[0])), int(round(xy[1]))))
        self.refresh()


# ----------------------------------------------------------------------------------------------------------------
# The ground: enamel with a faint orange peel
# ----------------------------------------------------------------------------------------------------------------
def ground():
    w, h = G.FW * K, G.FH * K
    rng = np.random.default_rng(3)
    peel = (value_noise(w, h, 3, rng) - 0.5) * 0.050 + (value_noise(w, h, 40, rng) - 0.5) * 0.07
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 1.0 + peel - 0.05 * v
    return np.array(CHAR, np.float32)[None, None, :] * lum[..., None]


# ----------------------------------------------------------------------------------------------------------------
# Parts of the print
# ----------------------------------------------------------------------------------------------------------------
def banner(c):
    mw = 84
    m = gc_mark.mask(int(mw * K))
    c.paste_mask(m, ((G.FW / 2 - mw / 2) * K, (33 - m.height / K / 2) * K), CREAM)
    for side in (-1, 1):
        x0 = G.FW / 2 + side * 54
        x1 = G.FW / 2 + side * 128
        c.line([(x0, 33), (x1, 33)], w=0.7, fill=CREAM, alpha=210)
        c.disc(x1, 33, 1.8, ORANGE, 255)
        c.line([(x0, 29), (x0 + side * 10, 29)], w=0.5, fill=CREAM, alpha=140)
        c.line([(x0, 37), (x0 + side * 10, 37)], w=0.5, fill=CREAM, alpha=140)


def pinstripe(c):
    c.rrect([19, 19, G.FW - 19, G.FH - 19], 15, outline=ORANGE, w=0.9, alpha=230)


def flame(c, x, y, h, w, fill, alpha=255):
    """A flame tongue standing on (x, y): a pointed teardrop leaning a little."""
    pts = []
    for i in range(0, 21):
        t = i / 20.0
        pts.append((x - w * 0.5 * math.sin(math.pi * t) ** 0.8 * (1 - 0.35 * t), y - h * t))
    for i in range(20, -1, -1):
        t = i / 20.0
        pts.append((x + w * 0.5 * math.sin(math.pi * t) ** 0.8 * (1 - 0.35 * t) + 0.12 * h * t * t, y - h * t))
    c.d.polygon(P(pts), fill=tuple(fill) + (alpha,))


def wordmark(c):
    word = "TIRE FIREZ"
    f = font(FONT_ARCHIVO, 41)
    ws = [c.d.textlength(ch, font=f) for ch in word]
    track = 2.0 * K
    total = sum(ws) + track * (len(word) - 1)
    x = G.FW * K / 2 - total / 2
    y = G.WORD_BASE * K
    sh = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    xx = x
    pos = []
    for ch, w_ in zip(word, ws):
        pos.append((xx, w_))
        sd.text((xx + 2.0 * K, y + 2.4 * K), ch, font=f, fill=(0, 0, 0, 170), anchor="ls", stroke_width=int(1.6 * K))
        xx += w_ + track
    c.im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(K * 1.0)))
    c.refresh()
    # flames licking up behind the tops of the letters
    rng = np.random.default_rng(11)
    top = G.WORD_BASE - 30
    for i, (px_, w_) in enumerate(pos):
        if word[i] == " ":
            continue
        cx = (px_ + w_ * (0.25 + 0.5 * rng.random())) / K
        hh = 8 + 12 * rng.random() if i % 2 == 0 else 5 + 6 * rng.random()
        flame(c, cx, top + 7, hh + 10, 6.5, ORANGE)
        flame(c, cx + 0.3, top + 7, hh * 0.7, 3.2, AMBER)
    for (px_, w_), ch in zip(pos, word):
        c.d.text((px_, y), ch, font=f, fill=DARK + (255,), anchor="ls", stroke_width=int(2.0 * K))
    for (px_, w_), ch in zip(pos, word):
        c.d.text((px_, y), ch, font=f, fill=CREAM + (255,), anchor="ls")
    c.text((G.FW / 2, G.WORD_BASE + 21), "BURNING  PITCH  SHIFTER", 11, ORANGE, track=3.0, path=FONT_SEMI)


def scale_ticks(c, u, v, ink, kind):
    r0 = G.KNOB_R + 6.0
    n = {"dots": 9, "flames": 7}.get(kind, 11)
    for i in range(n):
        a = math.radians(-150 + 300 * i / (n - 1))
        end = i in (0, n - 1)
        x, y = u + r0 * math.sin(a), v - r0 * math.cos(a)
        if kind == "dots":
            c.disc(x, y, 1.5 if end else 1.15, ink, 235)
        elif kind == "flames":
            flame(c, x, y + 1.2, 3.0 + 4.0 * i / (n - 1), 2.4, ORANGE if i / (n - 1) > 0.5 else ink, 235)
        else:
            rr = r0 + (4.4 if end else 2.6 if i == n // 2 else 1.6)
            c.line([(x, y), (u + rr * math.sin(a), v - rr * math.cos(a))], w=1.05 if end else 0.8, fill=ink, alpha=235)


SCALES = {"Shift": ("SHIFT", "ticks"), "Nightmare": ("NIGHTMARE", "ticks"), "Mix": ("MIX", "ticks"),
          "Smolder": ("SMOLDER", "flames"), "Stink": ("STINK", "dots"), "Tone": ("TONE", "ticks"),
          "Step": ("STEP", "dots"), "Level": ("LEVEL", "ticks")}


def knob_scales(c):
    for name, (u, v) in G.KNOBS.items():
        label, kind = SCALES[name]
        scale_ticks(c, u, v, PLUM, kind)
        c.text((u, v + 42), label, 11.5 if len(label) > 6 else 12.5, PLUM, path=FONT_ARCHIVO, track=1.0)


def plaque(c):
    u, v = G.PLAQUE
    c.rrect([u - 36, v - 26, u + 36, v + 20], 6, fill=ORANGE)
    c.rrect([u - 33, v - 23, u + 33, v + 17], 4, outline=DARK, w=0.6, alpha=230)
    c.text((u, v - 11), "GC-37", 13, DARK, track=1.6)
    c.line([(u - 26, v + 1), (u + 26, v + 1)], w=0.5, fill=DARK, alpha=190)
    c.text((u, v + 9), "CRATE-DUG FILTH", 5.2, DARK, path=FONT_SEMI, track=0.9)


def tyre(c, cx, cy, R):
    """The burning tyre seen face on: black rubber, tread blocks, a steel rim, flames round the top."""
    # flames behind and above
    rng = np.random.default_rng(5)
    for k in range(9):
        a = math.radians(-70 + 140 * k / 8.0)
        bx, by = cx + R * 0.82 * math.sin(a), cy - R * 0.82 * math.cos(a)
        hh = R * (0.62 + 0.55 * rng.random())
        flame(c, bx, by, hh, R * 0.30, ORANGE)
    for k in range(7):
        a = math.radians(-60 + 120 * k / 6.0)
        bx, by = cx + R * 0.80 * math.sin(a), cy - R * 0.80 * math.cos(a)
        flame(c, bx, by, R * (0.45 + 0.3 * rng.random()), R * 0.18, AMBER)
    c.disc(cx, cy, R, DARK)
    for k in range(28):                                   # tread blocks round the edge
        a = 2 * math.pi * k / 28
        x0, y0 = cx + R * 0.80 * math.cos(a), cy + R * 0.80 * math.sin(a)
        x1, y1 = cx + R * 0.97 * math.cos(a), cy + R * 0.97 * math.sin(a)
        c.line([(x0, y0), (x1, y1)], w=2.2, fill=(52, 50, 52))
    c.ring(cx, cy, R * 0.99, 0.9, (70, 68, 70))
    c.disc(cx, cy, R * 0.62, (30, 29, 31))
    c.disc(cx, cy, R * 0.50, (150, 150, 154))               # the rim
    c.disc(cx, cy, R * 0.40, (88, 88, 92))
    for k in range(5):                                      # lug nuts
        a = 2 * math.pi * k / 5 - math.pi / 2
        c.disc(cx + R * 0.27 * math.cos(a), cy + R * 0.27 * math.sin(a), R * 0.055, (210, 210, 214))
    c.disc(cx, cy, R * 0.09, (210, 210, 214))
    c.disc(cx - R * 0.22, cy - R * 0.30, R * 0.07, (255, 255, 255), 110)


def picture(c):
    x0, y0, x1, y1 = G.WINDOW
    c.rrect([x0, y0, x1, y1], 9, fill=(34, 30, 30))
    mask = Image.new("L", c.im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([x0 * K, y0 * K, x1 * K, y1 * K], radius=9 * K, fill=255)
    # a smoky glow rising from the bottom
    glow = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    mid = (x0 + x1) / 2
    for i in range(10, 0, -1):
        r = (y1 - y0) * (0.35 + 0.12 * i)
        gd.ellipse([(mid - r * 2.2) * K, (y1 - r * 0.5) * K, (mid + r * 2.2) * K, (y1 + r * 1.0) * K], fill=(250, 90, 20, 14))
    glow.putalpha(ImageChops.multiply(glow.getchannel("A"), mask))
    c.im.alpha_composite(glow)
    c.refresh()
    # smoke puffs
    rng = np.random.default_rng(9)
    for k in range(7):
        sx = x0 + 20 + (x1 - x0 - 40) * rng.random()
        c.disc(sx, y0 + 7 + 6 * rng.random(), 5 + 5 * rng.random(), (90, 86, 86), 70)
    # one tyre in the middle, a smaller one each side
    tyre(c, mid, y0 + 38, 25)
    for sx in (-1, 1):
        tyre(c, mid + sx * 104, y0 + 46, 16)
    # embers
    for k in range(40):
        ex = x0 + 6 + (x1 - x0 - 12) * rng.random()
        ey = y0 + 4 + (y1 - y0 - 8) * rng.random()
        c.disc(ex, ey, 0.5 + 0.7 * rng.random(), AMBER if k % 3 else HOT, 220)
    # the burnt ground
    c.d.rectangle([(x0 + 1) * K, (y1 - 5) * K, (x1 - 1) * K, (y1 - 1) * K], fill=(18, 16, 16, 255))
    c.rrect([x0, y0, x1, y1], 9, outline=ORANGE, w=2.6)
    c.rrect([x0 - 3.5, y0 - 3.5, x1 + 3.5, y1 + 3.5], 12, outline=CREAM, w=0.7, alpha=200)


def footswitch_marks(c):
    u, v = G.FS
    c.ring(u, v, 40, 0.9, PLUM, 200)
    lu, lv = G.LED
    c.disc(lu, lv, G.LED_R + 2.6, DARK, 255)
    c.ring(lu, lv, G.LED_R + 2.6, 0.7, CREAM, 230)
    c.text((lu - 30, lv), "BYPASS", 9.5, PLUM, track=1.4, anchor="rm", path=FONT_ARCHIVO)
    c.text((lu + 30, lv), "BURN", 9.5, ORANGE, track=1.4, anchor="lm", path=FONT_ARCHIVO)
    c.text((u - 52, v), "ENGAGE", 11, PLUM, track=1.8, anchor="rm", path=FONT_ARCHIVO)
    c.text((u + 52, v), "TAP TO", 8, PLUM, track=1.4, anchor="lm", path=FONT_SEMI)
    c.text((u + 52, v + 10), "BURN", 8, ORANGE, track=1.4, anchor="lm", path=FONT_SEMI)


def paint():
    c = Canvas(ground())
    picture(c)
    wordmark(c)
    knob_scales(c)
    plaque(c)
    footswitch_marks(c)
    pinstripe(c)
    c.rrect([108, 15, G.FW - 108, 24], 0, fill=CHAR)       # the stripe stops for the mark
    banner(c)
    return c.im.convert("RGB")


if __name__ == "__main__":
    out_dir = os.path.join(HERE, "chassis")
    os.makedirs(out_dir, exist_ok=True)
    im = paint()
    im.save(os.path.join(out_dir, "face.png"), optimize=True)
    print("face_paint: %dx%d -> %s" % (im.width, im.height, os.path.join(out_dir, "face.png")))
