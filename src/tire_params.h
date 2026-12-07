// tire_params.h - Tire Firez parameter list and factory programs.
//
// SPDX-License-Identifier: MIT
//
// PARAMETER ORDER IS FROZEN once released (saved projects, the skin, Q-Links and the MPC Sample knob mapping depend
// on it). Only ever append. Plain values: Shift in semitones, everything else 0..100 (%), Level in dB.

#pragma once

namespace tire {

enum P
{
    kLevel,                                     // output level (dB); parameter 0, nudged by the host: harmless
    // --- the five knobs and MORE ------------------------------------------------------------------------------------
    kShift, kNightmare, kSmolder, kStink,       // column 1: shift, flavour morph, feedback, lo-fi
    kMix, kTone, kStep,                         // column 2: dry / wet, tone of the wet path, glitch step speed
    // --- BENT page: circuit bends, all inert while Bend is down ----------------------------------------------------
    kBDrift, kBRot, kBSmoke, kBHell, kBMelt, kBStick, kBRail, kBend,
    // --- pedal footswitch (appended in 0.2.0): Off = true bypass -----------------------------------------------------
    kEngage,
    // --- BENT re-patch (appended after 0.2.0): Norm / Crush / Cross, only acts while Bend is up ----------------------
    kBPatch,
    kNumParams
};

// One factory program: plain parameter values (bends included).
struct Prog
{
    const char* name;
    float level, shift, nightmare, smolder, stink, mix, tone, step;
    float bDrift, bRot, bSmoke, bHell, bMelt, bStick;
    int bRail;      // 0 15V, 1 9V, 2 Starve
    bool bend;
    int bPatch = 0; // 0 Norm, 1 Crush, 2 Cross
};

constexpr Prog kProgs[] = {
    //  name               lvl   shft  night smold stink mix  tone step | drift rot smoke hell melt stick rail bend
    { "Init",              0,    -5,   0,    0,    0,    50,  75,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Basement Octave",   0,   -12,   0,    0,    0,    62,  60,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Shimmer Fire",      0,     7,   0,   62,    0,    46,  70,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Drain Spiral",      0,    -2,   0,   86,   10,    55,  58,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Wasp Nest",         0,     0,  33,    0,    0,    58,  80,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Stutter Stairs",    0,     0,  67,   18,    0,    60,  80,  62,    0, 0, 0, 0, 0, 0, 0, false },
    { "Tyre Rumble",      -6,     0, 100,    0,    0,    64,  45,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Dead Mall",         0,    -5,   0,   30,   72,    42,  52,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Haunted Fifth",     0,     7,  33,   44,    0,    50,  62,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Fizz Up",           0,    12,   0,   24,   28,    40,  85,  50,    0, 0, 0, 0, 0, 0, 0, false },
    { "Total Meltdown",   -3,   -24, 100,   70,   50,    66,  50,  70,    0, 0, 0, 0, 0, 0, 0, false },
    { "Bent: Hot Rail",   -3,     0, 100,   30,    0,    62,  55,  50,    0, 0, 0, 85, 0, 0, 1, true },
    { "Bent: Wandering Clock", 0, 7,   0,   52,    0,    56,  66,  50,   85, 0, 0, 0, 60, 0, 0, true },
    { "Bent: Burnt Window", 0,   -5,  33,   36,   12,    58,  60,  50,    0, 50, 80, 0, 0, 45, 2, true },
    { "Bent: Crushed Wet", 0,     5,  33,   40,   45,    60,  70,  50,    0, 0, 0, 0, 0, 0, 0, true, 1 },
};
constexpr int kNumProgs = (int)(sizeof(kProgs) / sizeof(kProgs[0]));

}  // namespace tire
