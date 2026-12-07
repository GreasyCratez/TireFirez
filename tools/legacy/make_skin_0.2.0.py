#!/usr/bin/env python3
"""Tire Firez skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

Two tabs (function keys):
  TIRE  the face: graphite panel, bone print, red as the one accent, smooth black knobs with a red arc.
        Column 1 (Q-Link bank 1, top to bottom): Shift, Nightmare, Smolder, Stink.
        Column 2 (Q-Link bank 2, top to bottom): Mix, Tone, Step, Level.
        On the right the four Nightmare flavours are printed as a legend.
  BENT  the circuit-bent board (tools/bent_board.py + tools/bent_spec.py), the GreasyCratez BENT series.
        Q-Links: two columns of four (Bank Direction "Column").
Program Mode Q-Links use the TIRE columns.

One layout table drives both TUI.json and the preview renders (text is approximate: the MPC draws values in
Titillium Web).

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>]
"""
import argparse
import json
import math
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    knob_overlay_data, overlay_component)
import bent_board  # noqa: E402
import bent_spec   # noqa: E402

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")

# Parameters: a mirror of src/tire_params.h (checked against build/params.json)
PARAMS = ["Level", "Shift", "Nightmare", "Smolder", "Stink", "Mix", "Tone", "Step",
          "Drift", "Rot", "Smoke", "Hell", "Melt", "Stick", "Rail", "Bend", "Engage"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Rail": ["15V", "9V", "Starve"]}
BOOLS = ["Bend", "Engage"]


def H(name):
    return "Parameter %d" % P[name]


# Palette: GreasyCratez "true colors", clean
BONE = (238, 236, 230)
RED = (226, 38, 43)
BG_TOP, BG_BOT = (30, 31, 35), (18, 18, 21)
BAND = (38, 39, 44)
CARD = (27, 28, 32)
DIM = (150, 150, 148)
W, HT = 1280, 628
SS = 4

KNOB = 72
# the pedal (an upright stompbox) on the left, the outboard panel and the Nightmare notes on the right
PED_X, PED_Y, PED_W, PED_H = 24, 8, 496, 612
A_CX, B_CX, C_CX = 140, 372, 650                 # strip centres: Q-Link columns 1, 2 and the outboard column 3
CELL_W = 150
SLOT = 118                                       # knob slot pitch
FACE_COLS = [["Shift", "Smolder", "Stink", "Engage"], ["Nightmare", "Step", "Mix", "Tone"], ["Level"]]
QPAD = 8
STOMP = 76


def font(path, size):
    return ImageFont.truetype(path, size)


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def tracked(d, xy, text, fnt, fill, track=1.5, anchor="lm"):
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    asc, desc = fnt.getmetrics()
    y = xy[1] - (asc + desc) / 2 + desc * 0.35 if anchor[1] == "m" else xy[1]
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill)
        x += w_ + track
    return total


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def radial(size, inner, outer, centre=(0.5, 0.5), power=1.0):
    im = Image.new("RGB", (size, size))
    px = im.load()
    cx, cy = centre[0] * size, centre[1] * size
    r = size / 2
    for y in range(size):
        for x in range(size):
            px[x, y] = mix(inner, outer, min(1.0, math.hypot(x - cx, y - cy) / r) ** power)
    return im


def knob_strip(size=KNOB, frames=127, sweep=300.0):
    """A smooth black knob with a bone pointer and a red arc that fills as it turns."""
    big = size * SS
    c = big / 2
    body_r = big * 0.385
    arc_r = big * 0.465
    base = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - body_r, c - body_r + big * 0.04, c + body_r, c + body_r + big * 0.05], fill=(0, 0, 0, 170))
    base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(big * 0.025)))
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).ellipse([c - body_r, c - body_r, c + body_r, c + body_r], fill=255)
    base.paste(radial(big, (66, 67, 72), (10, 10, 12), centre=(0.40, 0.34), power=1.1), (0, 0), m)
    d = ImageDraw.Draw(base, "RGBA")
    d.ellipse([c - body_r, c - body_r, c + body_r, c + body_r], outline=(88, 89, 95, 255), width=SS)
    d.ellipse([c - body_r * 0.62, c - body_r * 0.62, c + body_r * 0.62, c + body_r * 0.62], outline=(0, 0, 0, 90), width=SS)
    box = [c - arc_r, c - arc_r, c + arc_r, c + arc_r]
    start = -90 - sweep / 2
    d.arc(box, start, start + sweep, fill=(70, 70, 76, 255), width=int(big * 0.045))     # the dim track
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    for fi in range(frames):
        v = fi / (frames - 1)
        im = base.copy()
        dd = ImageDraw.Draw(im, "RGBA")
        if fi > 0:
            dd.arc(box, start, start + sweep * v, fill=rgba(RED), width=int(big * 0.045))
        ang = math.radians(start + sweep * v)
        p0 = (c + math.cos(ang) * body_r * 0.30, c + math.sin(ang) * body_r * 0.30)
        p1 = (c + math.cos(ang) * body_r * 0.88, c + math.sin(ang) * body_r * 0.88)
        w_ = int(big * 0.036)
        dd.line([p0, p1], fill=rgba(BONE), width=w_)
        for p in (p0, p1):
            dd.ellipse([p[0] - w_ / 2, p[1] - w_ / 2, p[0] + w_ / 2, p[1] + w_ / 2], fill=rgba(BONE))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def motif(d, cx, cy, r):
    """The header motif: a tyre seen from the front with one flame, drawn simply."""
    d.ellipse([cx - r, cy - r + 6, cx + r, cy + r + 6], outline=rgba(BONE), width=6)
    d.ellipse([cx - r * 0.42, cy - r * 0.42 + 6, cx + r * 0.42, cy + r * 0.42 + 6], fill=rgba(BONE))
    d.polygon([(cx - 14, cy - r + 8), (cx - 12, cy - r - 12), (cx - 3, cy - r - 2), (cx + 2, cy - r - 24),
               (cx + 9, cy - r - 4), (cx + 17, cy - r - 12), (cx + 16, cy - r + 8)], fill=rgba(RED))


SLOTS = {   # parameter -> (column centre x, slot top y, slot height)
    "Shift": (A_CX, 96, SLOT), "Smolder": (A_CX, 214, SLOT), "Stink": (A_CX, 332, SLOT),
    "Nightmare": (B_CX, 96, 150), "Step": (B_CX, 246, SLOT), "Mix": (B_CX, 364, SLOT), "Tone": (B_CX, 482, SLOT),
    "Level": (C_CX, 130, SLOT),
}
FOOT = (A_CX, 540)                  # Engage footswitch centre
LED = (A_CX, 468)
NAMES_UNITS = {"Shift": "SEMITONES", "Nightmare": "FLAVOUR", "Smolder": "FEEDBACK", "Stink": "LO-FI",
               "Mix": "DRY / WET", "Tone": "WET FILTER", "Step": "GLITCH SPEED", "Level": "OUTPUT"}


def knob_pos(p):
    """Top-left of the knob frame and its centre; the Nightmare slot is taller (its flavours are printed round it)."""
    cx, top, hgt = SLOTS[p]
    ky = top + (34 if hgt > SLOT else 22)
    return cx - KNOB // 2, ky, cx, ky + KNOB // 2


def face_boxes():
    """(param, x, y, w, h) of every control of the three columns (cells include the value label under the knob)."""
    out = []
    for p, (cx, top, hgt) in SLOTS.items():
        x, ky, _, _ = knob_pos(p)
        out.append((p, cx - CELL_W // 2, ky, CELL_W, KNOB + 22))
    out.append(("Engage", FOOT[0] - STOMP // 2, FOOT[1] - STOMP // 2, STOMP, STOMP))
    return out


def face_col(p):
    return 0 if p in FACE_COLS[0] else (1 if p in FACE_COLS[1] else 2)


def qcol(c):
    boxes = [b for b in face_boxes() if face_col(b[0]) == c]
    if c == 0:
        boxes.append(("LED", LED[0] - 16, LED[1] - 16, 32, 32))
    x0 = min(b[1] for b in boxes) - QPAD
    y0 = min(b[2] for b in boxes) - QPAD
    x1 = max(b[1] + b[3] for b in boxes) + QPAD
    y1 = max(b[2] + b[4] for b in boxes) + QPAD
    return "%d %d %d %d" % (x0, y0, x1 - x0, y1 - y0)


def screws(d, pts, r=9):
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=rgba((60, 61, 66)), outline=rgba((12, 12, 14)), width=2)
        d.ellipse([x - r + 3, y - r + 3, x + r - 3, y + r - 3], fill=rgba((92, 93, 100)))
        d.line([(x - 5, y - 3), (x + 5, y + 3)], fill=rgba((20, 20, 22)), width=2)


def jack(d, x, _y, label, lf):
    d.rounded_rectangle([x - 22, PED_Y - 6, x + 22, PED_Y + 22], radius=6, fill=rgba((16, 16, 18)), outline=rgba((70, 71, 76)), width=2)
    d.ellipse([x - 9, PED_Y + 1, x + 9, PED_Y + 19], fill=rgba((60, 61, 66)), outline=rgba((120, 121, 126)), width=2)
    d.ellipse([x - 4, PED_Y + 6, x + 4, PED_Y + 14], fill=rgba((8, 8, 9)))
    tracked(d, (x, PED_Y + 34), label, lf, rgba(DIM), track=2, anchor="mm")


def draw_face():
    im = Image.new("RGBA", (W, HT))
    px = ImageDraw.Draw(im)
    for y in range(HT):
        px.line([(0, y), (W, y)], fill=rgba(mix((22, 22, 25), (14, 14, 16), y / HT)))
    d = ImageDraw.Draw(im, "RGBA")
    # the die-cast box: a soft shadow, the body, a bevel
    sh = Image.new("RGBA", (W, HT), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([PED_X + 6, PED_Y + 10, PED_X + PED_W + 6, PED_Y + PED_H + 10], radius=30, fill=(0, 0, 0, 160))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([PED_X, PED_Y, PED_X + PED_W, PED_Y + PED_H], radius=28, fill=rgba((20, 20, 23)), outline=rgba((84, 85, 91)), width=3)
    d.rounded_rectangle([PED_X + 6, PED_Y + 6, PED_X + PED_W - 6, PED_Y + PED_H - 6], radius=24, fill=rgba(mix(BG_TOP, BG_BOT, 0.3)))
    d.line([(PED_X + 30, PED_Y + 7), (PED_X + PED_W - 30, PED_Y + 7)], fill=(255, 255, 255, 40), width=2)
    jf = font(FONT_MED, 13)
    for x, t in ((PED_X + 110, "IN"), (PED_X + PED_W - 110, "OUT"), (PED_X + PED_W // 2, "9V")):
        jack(d, x, 0, t, jf)
    screws(d, [(PED_X + 26, PED_Y + 60), (PED_X + PED_W - 26, PED_Y + 60), (PED_X + 26, PED_Y + PED_H - 26), (PED_X + PED_W - 26, PED_Y + PED_H - 26)])
    # logo
    motif(d, PED_X + 70, 68, 13)
    tracked(d, (PED_X + 100, 66), "TIRE FIREZ", font(FONT_SEMI, 36), rgba(BONE), track=4, anchor="lm")
    d.rectangle([PED_X + 100, 88, PED_X + 100 + 70, 90], fill=rgba(RED))
    # outboard panel
    d.rounded_rectangle([548, 12, 760, 300], radius=18, fill=rgba(CARD), outline=rgba((70, 71, 76)), width=2)
    tracked(d, (654, 42), "OUTBOARD", font(FONT_SEMI, 24), rgba(BONE), track=3, anchor="mm")
    d.rectangle([634, 60, 674, 62], fill=rgba(RED))
    nf, uf = font(FONT_SEMI, 22), font(FONT_MED, 14)
    for p, (cx, top, hgt) in SLOTS.items():
        _, ky, _, kcy = knob_pos(p)
        name_y = top + 9
        tracked(d, (cx, name_y), p.upper(), nf, rgba(BONE), track=2, anchor="mm")
    # Nightmare: the four flavours printed round the knob (the arc runs from the lower left, over the top, to the lower right)
    _, ky, cx, cy = knob_pos("Nightmare")
    lf = font(FONT_SEMI, 15)
    for k, (word, side, dy) in enumerate((("CLEAN", -1, 38), ("SWARM", -1, -30), ("GLITCH", 1, -30), ("RUMBLE", 1, 38))):
        a = math.radians(-240 + 300 * k / 3.0)
        r = 40
        d.ellipse([cx + math.cos(a) * r - 2, cy + math.sin(a) * r - 2, cx + math.cos(a) * r + 2, cy + math.sin(a) * r + 2], fill=rgba(RED))
        tx = cx + side * 48
        tracked(d, (tx, cy + dy), word, lf, rgba(BONE), track=1.5, anchor="rm" if side < 0 else "lm")
    # footswitch well
    d.ellipse([FOOT[0] - 52, FOOT[1] - 52, FOOT[0] + 52, FOOT[1] + 52], fill=rgba((12, 12, 14)), outline=rgba((70, 71, 76)), width=3)
    tracked(d, (FOOT[0], FOOT[1] + 64), "ENGAGE", font(FONT_MED, 14), rgba(DIM), track=2, anchor="mm")
    tracked(d, (W - 28, 598), "CRATE-DUG FILTH • MADE FOR MPC", font(FONT_MED, 13), rgba(DIM), track=2, anchor="rm")
    # the Nightmare notes on the right
    lx = 820
    tracked(d, (lx, 60), "NIGHTMARE", font(FONT_SEMI, 30), rgba(BONE), track=3, anchor="lm")
    d.rectangle([lx, 84, lx + 46, 87], fill=rgba(RED))
    flav = [("1", "CLEAN SHIFT", "one smooth shifter"), ("2", "SWARM", "three detuned taps, spread wide"),
            ("3", "GLITCH", "the pitch steps through intervals"), ("4", "RUMBLE", "sub-octaves and fuzz")]
    for k, (n, name, txt) in enumerate(flav):
        y = 150 + k * 86
        d.ellipse([lx, y - 22, lx + 44, y + 22], outline=rgba(RED), width=3)
        tracked(d, (lx + 22, y), n, font(FONT_SEMI, 28), rgba(BONE), track=0, anchor="mm")
        tracked(d, (lx + 66, y - 12), name, font(FONT_SEMI, 26), rgba(BONE), track=3, anchor="lm")
        tracked(d, (lx + 66, y + 14), txt, font(FONT_MED, 18), rgba(DIM), track=1, anchor="lm")
    tracked(d, (lx, 530), "SMOLDER FEEDS THE SHIFTER BACK INTO ITSELF:", font(FONT_MED, 16), rgba(DIM), track=1.5, anchor="lm")
    tracked(d, (lx, 554), "EVERY REPEAT SPIRALS.", font(FONT_MED, 16), rgba(DIM), track=1.5, anchor="lm")
    return im


def stomp(pressed):
    size = STOMP
    big = size * SS
    c = big / 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([c - big * 0.46, c - big * 0.46 + (big * 0.03 if pressed else 0), c + big * 0.46, c + big * 0.46], fill=(0, 0, 0, 150))
    lo, hi = ((90, 91, 96), (150, 152, 158)) if not pressed else ((70, 71, 76), (118, 120, 126))
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).ellipse([c - big * 0.42, c - big * 0.42, c + big * 0.42, c + big * 0.42], fill=255)
    im.paste(radial(big, hi, lo, centre=(0.4, 0.32), power=1.0), (0, 0), m)
    d.ellipse([c - big * 0.42, c - big * 0.42, c + big * 0.42, c + big * 0.42], outline=(40, 41, 45, 255), width=SS * 2)
    d.ellipse([c - big * 0.28, c - big * 0.28, c + big * 0.28, c + big * 0.28], outline=(255, 255, 255, 60), width=SS)
    return downsample(im, size, size)


def led_strip(size=28):
    strip = Image.new("RGBA", (size, size * 2), (0, 0, 0, 0))
    for k, on in enumerate((False, True)):
        big = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(big, "RGBA")
        c = size * SS / 2
        if on:
            glow = Image.new("RGBA", big.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([c - 11 * SS, c - 11 * SS, c + 11 * SS, c + 11 * SS], fill=(255, 50, 50, 150))
            big = Image.alpha_composite(big, glow.filter(ImageFilter.GaussianBlur(4 * SS)))
            d = ImageDraw.Draw(big, "RGBA")
        d.ellipse([c - 7 * SS, c - 7 * SS, c + 7 * SS, c + 7 * SS], fill=(255, 70, 66, 255) if on else (58, 24, 26, 255),
                  outline=(10, 10, 12, 255), width=SS)
        if on:
            d.ellipse([c - 3 * SS, c - 4 * SS, c, c - SS], fill=(255, 200, 190, 255))
        strip.paste(downsample(big, size, size), (0, k * size))
    return strip


# TUI
FONT_NAME = "Titillium Web"


def label(kind, colour, height, just):
    return Obj([("version", 1),
                ("textStyle", obj(("version", 1),
                                  ("font", obj(("version", 1), ("name", FONT_NAME), ("style", "SemiBold"), ("height", float(height)))),
                                  ("colour", colour), ("justification", just), ("case", "Original"))),
                ("type", kind), ("handleName", "Data")])


def knob_cell():
    focus = entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", argb(BONE)),
                                        ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                  "0 0 %d %d" % (CELL_W, KNOB + 22), "No", "Show", "WhenFocussed")
    children = [focus,
                entry("knob", "Knob", knob_filmstrip_data("knob_face.png", 127), "%d 0 %d %d" % ((CELL_W - KNOB) // 2, KNOB, KNOB), "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(BONE), 21.0, "horizontallyCentred verticallyCentred"),
                      "%d %d %d %d" % ((CELL_W - 110) // 2, KNOB - 2, 110, 24), "No", "Show", "Always")]
    acts = [action("Mouse Down", "Q-Link", "Data", ""), action("Double Click", "Show Overlay", "Data", "knob overlay"),
            action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]
    return component_definition(acts, children, "00000000")


def button_data(on, off):
    from gen_ui import button_data as bd
    return bd(on, off, 1, 1)


def face_children():
    ch = []
    for p, x, y, w, h in face_boxes():
        remap = [("Data", H(p))]
        if p == "Engage":
            ch.append(entry("Engage", "Button", button_data("stomp_on.png", "stomp_off.png"), "%d %d %d %d" % (x, y, w, h), "No", "Hide", "Always", remap=remap))
        else:
            ch.append(entry(p, "knob_cell", obj(("version", 1), ("handleName", "Data")), "%d %d %d %d" % (x, y, w, h), "Yes", "Hide", "Always", remap=remap))
    strip = obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", "led2.png"), ("numFrames", 2), ("handleName", "Data"))
    ch.append(entry("Engage led", "Image", strip, "%d %d 28 28" % (LED[0] - 14, LED[1] - 14), "No", "Hide", "Always", remap=[("Data", H("Engage"))]))
    return ch


def build_tui():
    bgc = "ff121215"
    defs = [("knob_cell", knob_cell()), ("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc))]
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], face_children(), bgc, bg_image="bg_face.png")),
                ("qlinkBoundsData", [qcol(0), qcol(1), qcol(2)]))]
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs.extend(bdefs.items())
    tabs.append(obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 1), ("fnKeySubIndex", 0),
                    ("componentDefinition", component_definition([], bchildren, bgc, bg_image="bg_bent.png")),
                    ("qlinkBoundsData", brects)))
    replacements = [obj(("key", H(n)), ("value", list(ch))) for n, ch in CHOICES.items()]
    replacements += [obj(("key", H(n)), ("value", ["Off", "On"])) for n in BOOLS]
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def build_qlinks():
    def qmap_cols(cols):
        """Column banks (Bank Direction "Column"): column c, read top to bottom, is Q-Links 13+c, 9+c, 5+c, 1+c."""
        m = {}
        for c, params in enumerate(cols):
            for r, p in enumerate(params):
                m[13 + c - 4 * r] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap_cols(FACE_COLS))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"),
                   ("Q-Links", qmap_cols(bent_spec.qlink_columns(bent_spec.SPEC))))]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", qmap_cols(FACE_COLS)))


# Previews
DEMO = {"Level": 0.8, "Shift": (-5 + 24) / 36.0, "Nightmare": 0.33, "Smolder": 0.3, "Stink": 0.15, "Mix": 0.5, "Tone": 0.75, "Step": 0.5}
DEMO_TEXT = {"Level": "+0.0 dB", "Shift": "-5 st", "Nightmare": "Swarm 33", "Smolder": "30 %", "Stink": "15 %", "Mix": "50 %",
             "Tone": "75 %", "Step": "50 %"}


def frame(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))


def render_face(bg, assets, rects=()):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    vf = font(FONT_SEMI, 22)
    for p, x, y, w, h in face_boxes():
        if p == "Engage":
            im.alpha_composite(assets["stomp_on.png"], (x, y))
            continue
        im.alpha_composite(frame(assets["knob_face.png"], int(round(DEMO[p] * 126)), 127), (x + (CELL_W - KNOB) // 2, y))
        tracked(d, (x + CELL_W // 2, y + KNOB + 10), DEMO_TEXT[p], vf, rgba(BONE), track=0.5, anchor="mm")
    im.alpha_composite(frame(assets["led2.png"], 1, 2), (LED[0] - 14, LED[1] - 14))
    for qr in rects:
        x, y, w, h = map(int, qr.split())
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def layout_check():
    errs = []
    boxes = face_boxes()
    for p, x, y, w, h in boxes:
        if x < 0 or y < 0 or x + w > W or y + h > HT:
            errs.append("%s off the page" % p)
        for c in range(3):
            qx, qy, qw, qh = map(int, qcol(c).split())
            inside = x >= qx and x + w <= qx + qw and y >= qy and y + h <= qy + qh
            overlap = x < qx + qw and x + w > qx and y < qy + qh and y + h > qy
            if overlap and not inside:
                errs.append("Q-Link frame %d cuts %s" % (c, p))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[1] < b[1] + b[3] and a[1] + a[3] > b[1] and a[2] < b[2] + b[4] and a[2] + a[4] > b[2]:
                errs.append("%s overlaps %s" % (a[0], b[0]))
    return errs


def check_params(params_json):
    with open(params_json, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        for i, (a, b) in enumerate(zip(names, PARAMS)):
            if a != b:
                sys.exit('make_skin: parameter %d is "%s", the skin expects "%s"' % (i, a, b))
        sys.exit("make_skin: the plugin has %d parameters, the skin expects %d" % (len(names), len(PARAMS)))
    for p in params:
        if p["name"] in CHOICES and p.get("choices") and p["choices"] != CHOICES[p["name"]]:
            sys.exit("make_skin: choices of %s differ: %s" % (p["name"], p["choices"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    a = ap.parse_args()
    check_params(a.params)
    errs = layout_check()
    if errs:
        sys.exit("make_skin: layout problems:\n  " + "\n  ".join(errs))
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    save("knob_face.png", knob_strip())
    save("stomp_on.png", stomp(True))
    save("stomp_off.png", stomp(False))
    save("led2.png", led_strip())
    bg_face = draw_face()
    bg_face.convert("RGB").save(os.path.join(a.out, "bg_face.png"), optimize=True)
    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui()) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")

    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for old in os.listdir(a.preview):
            os.remove(os.path.join(a.preview, old))
        render_face(bg_face, assets).convert("RGB").save(os.path.join(a.preview, "Tire Firez - PEDAL.png"))
        render_face(bg_face, assets, [qcol(0), qcol(1), qcol(2)]).convert("RGB").save(os.path.join(a.preview, "Tire Firez - PEDAL q-links.png"))
        bent = bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO)
        d = ImageDraw.Draw(bent)
        for r in bent_board.qlink_rects():
            x, y, w, h = (float(v) for v in r.split())
            d.rounded_rectangle([x, y, x + w, y + h], radius=8, outline=(255, 162, 26, 255), width=3)
        bent.convert("RGB").save(os.path.join(a.preview, "Tire Firez - BENT.png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
