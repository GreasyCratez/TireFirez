// TireFirez.cpp - Tire Firez: a delay-line pitch shifter gone wrong, for standalone MPCs (effect).
//
// SPDX-License-Identifier: MIT
//
// The DSP lives in src/tire_engine.h (signal flow at the top of that file), the parameter list and factory programs
// in src/tire_params.h. This file only maps parameters to the engine. It starts no threads and calls no host
// functions; prepare()/reset() raise flags and the engine is (re)prepared at the start of the next block.
// Inspired by Freakshow Industries' Dumpster Fire (an original design: nothing is copied).

#include "mpc_plugin.h"
#include "gc_preset_report.h"   // the MPC's knobs follow a preset pick
#include "tire_engine.h"
#include "tire_params.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace tire;

class TireFirez : public mpc::Plugin
{
public:
    TireFirez() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        auto pct = [&](const char* id, const char* name, float def) { addParam(floatParam(id, name, 0.0f, 100.0f, def, "%", 0)); };
        addParam(floatParam("level", "Level", -24.0f, 6.0f, 0.0f, "dB", 1));   // 0: harmless
        addParam(intParam("shift", "Shift", -24, 12, -5, "st"));               // whole semitones
        pct("nightmare", "Nightmare", 0);    // clean -> swarm -> glitch -> sub rumble
        pct("smolder", "Smolder", 0);        // feedback through the shifter
        pct("stink", "Stink", 0);            // sample-rate + bit reduction
        pct("mix", "Mix", 50);
        pct("tone", "Tone", 75);
        pct("step", "Step", 50);             // speed of the glitch steps
        // BENT: plugin only, every one inert while Bend is down
        pct("b_drift", "Drift", 0);
        pct("b_rot", "Rot", 0);
        pct("b_smoke", "Smoke", 0);
        pct("b_hell", "Hell", 0);
        pct("b_melt", "Melt", 0);
        pct("b_stick", "Stick", 0);
        addParam(choiceParam("b_rail", "Rail", { "15V", "9V", "Starve" }, 0));
        addParam(boolParam("b_bend", "Bend", false));
        addParam(boolParam("engage", "Engage", true));          // footswitch: Off = true bypass
        addParam(choiceParam("b_patch", "Patch", { "Norm", "Crush", "Cross" }, 0));   // BENT re-patch, appended last
        if (numParams() != kNumParams) mpc::log("Tire Firez: parameter count mismatch");

        for (int i = 0; i < kNumProgs; ++i)
        {
            const Prog& q = kProgs[i];
            std::vector<float> v((size_t)numParams());
            const float vals[kNumParams] = { q.level, q.shift, q.nightmare, q.smolder, q.stink, q.mix, q.tone, q.step,
                                             q.bDrift, q.bRot, q.bSmoke, q.bHell, q.bMelt, q.bStick, (float)q.bRail,
                                             q.bend ? 1.0f : 0.0f, 1.0f, (float)q.bPatch };
            for (int k = 0; k < kNumParams; ++k) v[(size_t)k] = vals[k];
            addProgram(q.name, v);
        }
        engine_.prepare(48000.0f);
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override
    {
        pendingFs_.store(sampleRate > 1000.0 ? sampleRate : 48000.0, std::memory_order_release);
        resetPending_.store(true, std::memory_order_release);
    }

    void reset() override { resetPending_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        const double newFs = pendingFs_.exchange(0.0, std::memory_order_acq_rel);
        const bool doReset = resetPending_.exchange(false, std::memory_order_acq_rel);
        if (newFs > 0.0) engine_.prepare((float)newFs);      // prepare() resets too
        else if (doReset) engine_.reset();

        Settings s;
        s.levelDb = get(kLevel);
        s.shift = getInt(kShift);
        s.nightmare = get(kNightmare) * 0.01f; s.smolder = get(kSmolder) * 0.01f; s.stink = get(kStink) * 0.01f;
        s.mix = get(kMix) * 0.01f; s.tone = get(kTone) * 0.01f; s.step = get(kStep) * 0.01f;
        s.bend = getBool(kBend);
        s.bDrift = get(kBDrift) * 0.01f; s.bRot = get(kBRot) * 0.01f; s.bSmoke = get(kBSmoke) * 0.01f;
        s.bHell = get(kBHell) * 0.01f; s.bMelt = get(kBMelt) * 0.01f; s.bStick = get(kBStick) * 0.01f;
        s.bRail = getInt(kBRail);
        s.engage = getBool(kEngage);
        s.bPatch = std::clamp(getInt(kBPatch), 0, 2);
        engine_.set(s);
        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];
        engine_.process(inL, inR, outL, outR, ctx.numFrames);
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char buf[32];
        const int iv = (int)std::lround(v);
        switch (index)
        {
            case kLevel: std::snprintf(buf, sizeof buf, "%+.1f dB", (double)v); out = buf; return true;
            case kShift: std::snprintf(buf, sizeof buf, "%+d st", iv); out = buf; return true;
            case kMix:
                if (iv <= 0) { out = "Dry"; return true; }
                if (iv >= 100) { out = "Wet"; return true; }
                std::snprintf(buf, sizeof buf, "%d %%", iv); out = buf; return true;
            case kNightmare:
                out = iv < 17 ? "Clean" : iv < 50 ? "Swarm" : iv < 84 ? "Glitch" : "Rumble";
                std::snprintf(buf, sizeof buf, " %d", iv); out += buf; return true;
            case kBDrift: case kBRot: case kBSmoke: case kBHell: case kBMelt: case kBStick:
                if (iv <= 0) { out = "Off"; return true; }
                std::snprintf(buf, sizeof buf, "%d %%", iv); out = buf; return true;
            default: break;
        }
        if (index < kNumParams && param(index).kind == mpc::Param::Kind::Float)
        {
            std::snprintf(buf, sizeof buf, "%d %%", iv);
            out = buf; return true;
        }
        return false;
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Tire Firez";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('T', 'r', 'F', 'r');   // == "uid" in plugin.json
        i.version = 3020;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.sendsMidi = false;
        i.wantsMidi = false;
        i.tailSamples = 0;
        return i;
    }

    tire::Engine engine_;
    std::atomic<double> pendingFs_{ 0.0 };
    std::atomic<bool> resetPending_{ true };
};

GC_PLUGIN_ENTRY(TireFirez)
