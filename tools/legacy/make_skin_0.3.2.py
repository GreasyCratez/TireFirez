#!/usr/bin/env python3
"""Tire Firez skin (0.3.0, freak lab hardware): the Freakshow wave's shared kit (tools/fs_lab.py + tools/fs_art.py)
and its BENT page kit (tools/fs_bent.py), fed this plugin's SPEC.

PEDAL  the main unit on the left (charcoal box, white panel printed in black, the burning tyre in the picture window),
       the side module on the right (the tyre on its monitor, bar faders, melted rubber and flames underneath).
       Q-Link columns, top to bottom:
         A  SHIFT (hero dial), SMOLDER, ENGAGE (key)
         B  NIGHTMARE, STINK
         C  MIX, TONE
         D  STEP, LEVEL (side module, bar faders)
BENT   the mod bay (tools/fs_bent.py): the lid off, six bend knobs with label-maker notes, and the patch module.
       Q-Link columns, top to bottom:
         A  DRIFT, ROT, SMOKE
         B  HELL, MELT, STICK
         C  RAIL (3-way slide switch), PATCH (the cable: NORM / CRUSH / CROSS), BEND (the master, bottom right)

Older skin scripts are kept in tools/legacy/ for reference.
Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--screenshot <png>]
"""
import fs_lab

SPEC = dict(
    product="Tire Firez",
    params=["Level", "Shift", "Nightmare", "Smolder", "Stink", "Mix", "Tone", "Step",
            "Drift", "Rot", "Smoke", "Hell", "Melt", "Stick", "Rail", "Bend", "Engage", "Patch"],
    choices={"Rail": ["15V", "9V", "Starve"], "Patch": ["Norm", "Crush", "Cross"]},
    bools=["Bend", "Engage"],
    theme=dict(body=(54, 52, 54), bezel=(20, 20, 22), panel=(240, 238, 230), ink_panel=(22, 22, 24), module=(234, 232, 224),
               hood=(30, 30, 32), lcd=(255, 140, 40), streaks=[(255, 130, 40), (255, 240, 220)], lamp=(255, 120, 30),
               icons="flames", key=(214, 212, 204),
               knobs=[((34, 32, 34), (250, 118, 30)), ((34, 32, 34), (250, 118, 30)), ((34, 32, 34), (250, 118, 30))],
               hero=((250, 118, 30), (34, 32, 34)), crt=(255, 190, 120),
               creature=("fire", [(30, 28, 30), (0, 0, 0)])),
    mascot="tyre",
    wordmark="Tire Firez",
    tagline="BURNING PITCH SHIFTER",
    bent=dict(
        rev="GC-37",
        cols=[["Drift", "Rot", "Smoke"], ["Hell", "Melt", "Stick"]],
        notes={"Drift": "FINGER ON THE CLOCK", "Rot": "STUCK BITS", "Smoke": "BURNT WINDOW", "Hell": "RUN IT HOT", "Melt": "COOKS WHEN LOUD", "Stick": "STALE BUFFER"},
        switch=dict(param="Rail", options=["15V", "9V", "STARVE"], note="STARVE IT"),
        patch=dict(param="Patch", options=["NORM", "CRUSH", "CROSS"], jacks=[("STINK", "OUT"), ("L", "R")], note="HOT-WIRE IT",
                   screens=[
                       dict(chain=["IN", "LINE", "SHIFT", "FUZZ", "OUT"], arcs=[("FUZZ", "LINE", "FB")], text=["STINK", "LIVES IN", "THE LOOP"]),
                       dict(chain=["IN", "LINE", "SHIFT", "FUZZ", "STINK*", "OUT"], arcs=[("FUZZ", "LINE", "FB")], text=["STINK ON", "THE", "OUTPUT", "TOO"]),
                       dict(chain=["IN", "LINE", "SHIFT", "FUZZ", "OUT"], arcs=[("FUZZ", "LINE", "L/R", "hot")], text=["SMOLDER", "CROSSES", "L <-> R"])]),
        bend="Bend", bend_note="LIGHT IT UP", tank="DO NOT OPEN"),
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
    fs_lab.run(SPEC)
