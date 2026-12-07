#!/usr/bin/env python3
"""Tire Firez skin (0.2.1, gothic Y2K futurism): the Freakshow wave's shared kit (tools/fs_y2k.py) fed this plugin's SPEC.

PEDAL  the pedal upright on the left (ash translucent plastic, blue chrome rim, three lancet strips), the OUTBOARD window on the
       right (the burning tyre on its CRT). The five sad knobs are SHIFT, SMOLDER, NIGHTMARE, STINK and MIX.
       Q-Link columns, top to bottom:
         A  SHIFT, SMOLDER, ENGAGE (footswitch)
         B  NIGHTMARE, STINK
         C  MIX, TONE
         D  STEP, LEVEL                           (outboard window)
BENT   the circuit-bent board (tools/bent_board.py + tools/bent_spec.py), unchanged.

The 0.2.0 skin script is kept in tools/legacy/ for reference.
Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>]
"""
import fs_y2k

SPEC = dict(
    product="Tire Firez",
    params=["Level", "Shift", "Nightmare", "Smolder", "Stink", "Mix", "Tone", "Step",
            "Drift", "Rot", "Smoke", "Hell", "Melt", "Stick", "Rail", "Bend", "Engage"],
    choices={"Rail": ["15V", "9V", "Starve"]},
    bools=["Bend", "Engage"],
    paint=(46, 42, 42),                 # ash
    accent=(255, 112, 30),              # ember
    mascot="tyre",
    wordmark="Tire Firez",
    tagline="BURNING PITCH SHIFTER",
    rev="GC-37",
    face=[dict(knobs=["Shift", "Smolder"], foot="Engage"),
          dict(knobs=["Nightmare", "Stink"]),
          dict(knobs=["Mix", "Tone"])],
    labels={"Engage": "ENGAGE", "Nightmare": "NIGHTMARE"},
    outboard=dict(title="DUMPFIRE.EXE",
                  display=dict(kind="art", caption="> SMOKE DETECTED"),
                  columns=[dict(label="GLITCH / OUT", items=["Step", "Level"])],
                  notes=["NIGHTMARE: CLEAN > SWARM > GLITCH > SUB"]),
    status_l="GC-37 // CRATE-DUG FILTH",
    demo={"Shift": ((-5 + 24) / 36.0, "-5 st"), "Nightmare": (0.33, "Swarm 33"), "Smolder": (0.3, "30 %"),
          "Stink": (0.15, "15 %"), "Engage": 1},
)

if __name__ == "__main__":
    fs_y2k.run(SPEC)
