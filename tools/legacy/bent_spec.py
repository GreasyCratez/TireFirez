"""bent_spec.py - Tire Firez's BENT page: what goes on the ash-grey board (drawn by tools/bent_board.py, the family's
shared board; this file only says what is on this plugin's board).

The board is a delay-line pitch shifter: U1 is the codec (the converters), U2 the delay RAM, U3 the shifter DSP, Y1 the
sample clock, and the output stage next to the rail regulator. Somebody has been at it with a lighter. The bends:
  DRIFT   two body contacts on the sample clock's crystal  -> the pitch wanders (a slow random walk, a few semitones)
  ROT     a bodge wire across two data lines of the RAM    -> stuck and flipped samples written into the delay line
  SMOKE   the window cap swapped for a scorched one        -> the crossfade no longer adds up: pumping at the window rate
  HELL    the output stage pushed hot                      -> lopsided clipping on the wet signal
  MELT    a thermistor taped to the DSP                    -> the pitch sags while the input is loud
  STICK   a cold joint on the RAM's write line             -> the buffer freezes at random and the taps scan stale audio
  RAIL    the regulator's feedback trimmer: 15V / 9V / STARVE -> less headroom, then 10-bit starved converters
  BEND    the toggle that switches all of it in (down = the stock plugin)
Ash-grey solder mask and a burning tyre in the copper, REV GC-37. Both are registered here, not in bent_board.py,
so that file stays identical in every plugin.

Q-Links in COLUMNS (the house direction, 2026-12-05). The master bent_board.py still draws two rows of four panels;
this file registers a two-column layout at run time (the way The Lost Hertz does), so bent_board.py stays identical:
  left column  (Q-Link bank 1, spec "top")     Drift, Rot, Smoke, Hell   (the four big bends)
  right column (Q-Link bank 2, spec "bottom")  Melt, Stick, Rail, BEND   (BEND last, bottom right)
"""

import math

import bent_board as bb

# ---- Tire Firez's own mask and mascot (added to the shared board's tables at import)
bb.MASKS.setdefault("ash", dict(sub=(22, 24, 28), pour=(88, 92, 98), hi=(106, 110, 116), hi2=(138, 142, 148),
                                hatch=(130, 134, 140), panel=(12, 13, 16), line=(236, 236, 232),
                                dim=(218, 218, 214), edge=(12, 12, 14), bevel=(120, 124, 130)))

_mascot_mask = bb.mascot_mask


def _tire_mask(kind, x, y, s=1.0):
    """A tyre seen from the front, five-spoke wheel inside, flames licking over the top (Tire Firez's mascot)."""
    if kind != "tire":
        return _mascot_mask(kind, x, y, s)
    from PIL import Image, ImageDraw
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)
    extras, dots = [], []

    def T(px, py):
        return (x + px * s, y + py * s)

    def ell(cx, cy, rx, ry, fill=255):
        ax, ay = T(cx, cy)
        bb._ell(d, ax, ay, rx * s, ry * s, fill)

    def poly(points, fill=255):
        d.polygon(bb.pts([T(*q) for q in points]), fill=fill)

    ell(90, 130, 80, 80)                                                   # the tyre
    ell(90, 130, 56, 56, 0)                                                # the bead
    ell(90, 130, 48, 48)                                                   # the wheel disc
    for k in range(5):                                                     # five lightening holes
        a = math.radians(-90 + k * 72)
        ell(90 + math.cos(a) * 29, 130 + math.sin(a) * 29, 9, 9, 0)
    ell(90, 130, 8, 8, 0)                                                  # the hub bolt hole
    for k in range(28):                                                    # tread blocks cut into the edge
        a = math.radians(k * 360 / 28)
        ell(90 + math.cos(a) * 80, 130 + math.sin(a) * 80, 4.2, 4.2, 0)
    poly([(36, 74), (24, 36), (50, 52), (58, 12), (76, 46), (92, 0), (108, 44), (126, 14), (130, 52), (156, 30),
          (144, 78), (90, 90)])                                            # the flames
    poly([(78, 74), (86, 46), (94, 28), (102, 48), (106, 74)], 0)          # a hollow in the big one
    for dx, dy, r in ((20, 20, 4), (162, 8, 3.4), (170, 54, 3), (4, 60, 2.6)):
        dots.append((T(dx, dy)[0], T(dx, dy)[1], r * s))                   # sparks
    return m, extras, dots


bb.mascot_mask = _tire_mask

# ---- the two-column layout (registered into the shared board at import) --------------------------------------
COL_X = (40, 962)                 # left / right column of panels
ROW_Y = (44, 186, 328, 470)       # the four panels of a column, top to bottom


def _slot_box(row, col):
    """row 0 = the left column (spec "top"), row 1 = the right column (spec "bottom"); col = place, top to bottom."""
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    """One tall rectangle per Q-Link bank (each column of four panels)."""
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)           # the via stitching along the top and bottom edges skips these x ranges


def qlink_columns(spec):
    """The two Q-Link banks as columns, top to bottom (parameter names)."""
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


# Gold pads sit where bent_board.render_page puts them: left column 14 px under each panel, right column 14 px over it.
LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


# ---- the parts -------------------------------------------------------------------------------------------------
U2 = (478, 112)          # delay RAM
U3 = (790, 112)          # shifter DSP
Y1 = (640, 262)          # sample clock crystal
CW = (520, 372)          # window cap
Q1 = (790, 372)          # output stage
THM = (880, 232)         # thermistor on the DSP
REG = (610, 470)         # rail regulator trimmer
CT = ((590, 276), (690, 276))     # body contacts on the crystal


def parts(d, lyr):
    _ = lyr
    bb.dip(d, U2[0], U2[1], 28, 196, 56, ["62256", "DELAY RAM"], print_size=14)
    bb.silk_text(d, (U2[0] - 98, U2[1] - 72), "U2  A0-A14", 13)
    bb.dip(d, U3[0], U3[1], 40, 236, 62, ["PITCH", "SHIFT DSP"], print_size=15)
    bb.silk_text(d, (U3[0] - 118, U3[1] - 72), "U3  2 TAPS", 13)
    bb.dip(d, 640, 196, 16, 86, 34, ["CODEC"], print_size=11)
    bb.silk_text(d, (588, 172), "U1", 13)
    bb.crystal(d, Y1[0], Y1[1], "24.576")
    bb.silk_text(d, (Y1[0] - 28, Y1[1] - 34), "Y1 CLK", 13)
    for x, y in CT:
        bb.body_contact(d, x, y)
    bb.film_box(d, CW[0], CW[1], 52, 22, "100n")
    bb.silk_text(d, (CW[0] - 40, CW[1] - 34), "C7 WINDOW", 13)
    bb.dip(d, Q1[0], Q1[1], 8, 96, 34, ["OUT", "AMP"], print_size=12)
    bb.silk_text(d, (Q1[0] - 40, Q1[1] + 28), "U4  OUT", 13)
    bb.ldr(d, THM[0], THM[1], 13)
    bb.silk_text(d, (THM[0] - 24, THM[1] + 22), "TH1", 13)
    bb.trimpot(d, REG[0], REG[1], 26, 30)
    bb.silk_text(d, (REG[0] - 36, REG[1] + 24), "VR2  RAIL", 13)
    bb.electrolytic(d, 402, 252, 15, "C4 47u")
    bb.resistor(d, 420, 500, 470)
    bb.silk_text(d, (436, 484), "R13", 13)
    bb.ceramic(d, 700, 380, 10, "47p")


SPEC = dict(
    mask="ash",
    title="TIRE FIREZ",
    rev="REV GC-37",
    mascot=("tire", 760, 410, 0.52),
    seed=37,
    top=[
        dict(kind="knob", param="Drift", name="Drift", pad_dx=LPAD, to=CT[0],
             path=bb.route_hv(lpad(0), (CT[0][0] - 6, CT[0][1] - 4))),
        dict(kind="knob", param="Rot", name="Rot", pad_dx=LPAD, to=(U2[0] - 40, U2[1] + 30),
             path=bb.route_hv(lpad(1), (U2[0] - 60, U2[1] + 30))),
        dict(kind="knob", param="Smoke", name="Smoke", pad_dx=LPAD, to=(CW[0] - 30, CW[1]),
             path=bb.route_hv(lpad(2), (CW[0] - 30, CW[1]))),
        dict(kind="knob", param="Hell", name="Hell", pad_dx=LPAD, to=(Q1[0] - 48, Q1[1]),
             path=[lpad(3), (380, lpad(3)[1]), (396, lpad(3)[1] - 16), (396, 440), (412, 424), (700, 424),
                   (716, 408), (Q1[0] - 48, 408), (Q1[0] - 48, Q1[1])]),
    ],
    bottom=[
        dict(kind="knob", param="Melt", name="Melt", pad_dx=RPAD, to=(THM[0] + 13, THM[1]),
             path=bb.route_hv(rpad(0), (THM[0] + 13, THM[1]))),
        dict(kind="knob", param="Stick", name="Stick", pad_dx=RPAD, to=(U2[0] + 98, U2[1] - 10),
             path=[rpad(1), (930, rpad(1)[1]), (930, 214), (914, 198), (580, 198), (564, 182), (564, U2[1] - 10),
                   (U2[0] + 98, U2[1] - 10)]),
        dict(kind="seg", param="Rail", name="Rail", options=["15V", "9V", "STARVE"]),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(U2[0] + 98, U2[1] + 6), (U3[0] - 118, U3[1] + 6)],                    # RAM <-> DSP bus
        [(U2[0] + 98, U2[1] + 18), (U3[0] - 118, U3[1] + 18)],
        [(U2[0] + 98, U2[1] + 30), (U3[0] - 118, U3[1] + 30)],
        [(Y1[0], Y1[1] - 12), (Y1[0], 236), (U3[0] - 60, 236), (U3[0] - 60, U3[1] + 31)],   # clock -> DSP
        [(U3[0] + 118, U3[1]), (930, U3[1]), (946, U3[1] + 16), (946, 330)],   # DSP -> out
        [(Q1[0] + 48, Q1[1]), (900, Q1[1]), (916, Q1[1] - 16), (916, 300)],    # out amp
    ],
    parts=parts,
    tape=[(560, 440, 58, 15, 32, 5), (860, 300, 48, 13, -24, 6)],
    wires=[
        ((U2[0] - 48, U2[1] + 36), (U2[0] - 40, 186), (U2[0] + 40, 186), (U2[0] + 48, U2[1] + 36), (240, 200, 40)),   # ROT
        ((CW[0] + 26, CW[1] - 6), (590, 330), (620, 340), (REG[0] - 20, REG[1] - 24), (60, 160, 236)),
    ],
    leads=[((THM[0] - 14, THM[1] + 12), (U3[0] + 60, U3[1] + 31), 120, 200, (220, 40, 40), 60)],   # MELT: thermistor taped on
    glue=[(Q1[0] + 56, Q1[1] - 26, 16, 11)],
    kapton=[(U3[0] + 20, U3[1] - 44, 40, 16, -14, 21)],
    sticker=(600, 536),
    notes=[
        (416, 214, "finger on the clock", 18, -3),
        (390, 330, "stuck bits", 19, 3),
        (470, 420, "burnt window", 19, -3),
        (850, 500, "run it hot", 19, 4),
        (690, 300, "cooks when loud", 18, 4),
        (700, 214, "stale buffer", 18, -2),
        (650, 436, "starve it", 19, -3),
        (850, 580, "light it up", 20, -5),
    ],
    arrows=[[(840, 540), (880, 530), (930, 570)]],
    skulls=[(416, 300, 10)],
    stars=[(380, 560), (930, 470)],
    tag=(500, 300),
    legend=(360, 562),
)

PRODUCT = "Tire Firez"
DEMO = {"Drift": (0.3, "30 %"), "Rot": (0.0, "Off"), "Smoke": (0.55, "55 %"), "Hell": (0.4, "40 %"),
        "Melt": (0.25, "25 %"), "Stick": (0.0, "Off"), "Rail": (1, ""), "Bend": (1, "")}
