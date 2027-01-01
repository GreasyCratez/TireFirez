# Tire Firez: design notes

An original effect inspired by the concept of Freakshow Industries' Dumpster Fire ("nightmare shifter", five knobs).
We have not heard it and have no manual: every behaviour here is our own reading of that idea.

## Shifter

Delay-line shifter: each voice reads the delay line at two points half a window apart; each delay sweeps 0 to W at
(1 - ratio) samples per sample; Hann windows (sum to 1) crossfade the taps. Hermite 4-point interpolation. Window
lengths per voice: 40, 52, 61, 22, 85, 120 ms. Known artefact: a pure tone can sit off by the phase slip per
wrap (tested, see README).

## Nightmare flavours (triangular crossfade between neighbours)

1 clean (voice 0), 2 swarm (voice 0 + voices at -0.37 and +0.43 st, right channel phase-offset), 3 glitch (a voice
whose pitch jumps through {0, 7, 12, -5, -12, 5, 3, -7, 19, -24} semitones, 3 to 20 times a second), 4 rumble
(-12 and -24 st voices + soft-clip fuzz).

## Bends (BENT page, REV GC-37, ash mask; own RNG, never touches the stock RNG)

Drift: leaky random walk on pitch (circuit-bending: finger on the clock). Rot: stuck / inverted samples written
(RAM bit errors). Smoke: window w - k w (1 - w) (non-complementary crossfade). Hell: asymmetric soft clip. Melt:
pitch -= 4 st * input envelope. Stick: write pointer frozen for 30-150 ms at random. Rail: soft ceiling 0.55 / 0.28 and
10-bit quantiser at Starve. Bend Off and Bend On with every knob at 0 are both bit-identical to stock (tested).
Sources: general circuit-bending practice (circuitbenders.co.uk) and the usual DAFx delay-line pitch-shifting
literature; no code copied.

## Knob FX

shortName TIREFIREZ; knobs Shift (1), Nightmare (2, label "Night": the validator wants 8 characters or fewer), Mix (5);
shift knobs Smolder (3), Stink (4), Level (0). Permanent once released, like the parameter order.

## Skin files (0.4.1)

| File | Contents |
|---|---|
| `tools/make_skin.py`, `face_geom.py`, `face_paint.py`, `render_pedal.py`, `desk_wood.py`, `tools/chassis/` | The 3D PEDAL skin: geometry, print, Blender bake, desk wood, checked-in plates and anchors; the live parts and the control deck. |
| `tools/fs_bent.py`, `fs_lab.py`, `fs_art.py` | The BENT page (the mod bay) and the Q-Link map; the shared Freakshow kit. |
| `tools/led_glow.py`, `gc_mark.py`, `brand/` | Status-LED glow pass; the Greasy.wtf mark. |

Q-Links.json is byte-identical to 0.3.2 (checked with cmp). The old skin script is `tools/legacy/make_skin_0.3.2.py`.
