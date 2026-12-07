// tire_engine.h - Tire Firez DSP: a delay-line pitch shifter gone wrong.
//
// SPDX-License-Identifier: MIT
//
// Header-only and free of the plugin framework, so tests/dsp_test.cpp can drive it directly.
//
// Signal flow (per channel; the two channels have their own delay lines and the same shifter settings):
//
//   in --+--> + --> DELAY LINE (16384 samples) --> 6 shifter VOICES (2 crossfading taps each) --> GAINS (NIGHTMARE)
//        |    ^                                                                                       |
//        |    +-- SMOLDER * soft limit <-- fb tap <-- TONE LP <-- RAIL <-- STINK <-- fuzz <-- norm <-+
//        |                                                                                           |
//        +--------------------------------------------------- dry ---------------------------> MIX --+--> LEVEL --> out
//
//   * A shifter voice reads the delay line at two points a half window apart. Each read delay sweeps from 0 to one
//     window length at (1 - ratio) samples per sample; the Hann windows (they sum to 1) hide the jump where a tap
//     wraps. ratio = 2^(semitones / 12). Taps use 4-point Hermite interpolation.
//   * SHIFT sets the semitones (-24..+12, whole steps; changes glide in a few milliseconds).
//   * NIGHTMARE morphs across four flavours, one every third of the knob:
//         0    clean shift                      voice 0
//         1/3  detuned swarm of three taps      voices 0, 1 (-0.37 st), 2 (+0.43 st), the sides panned by phase
//         2/3  stepping glitch shifter          voice 3: the pitch jumps through a table of intervals, STEP = speed
//         1    sub-octave rumble with fuzz      voices 4 (-12 st), 5 (-24 st) and a soft-clip fuzz
//   * SMOLDER feeds the wet signal (after fuzz, STINK and TONE) back into the delay line: each repeat is shifted
//     again, so the pitch spirals. A soft limiter keeps the loop bounded (gain at most 0.93 before the limiter).
//   * STINK: sample-rate reduction (sample and hold, no anti-alias filter) and bit reduction, in the feedback loop.
//   * Latency: a clean shift is delayed by half its window (about 20 ms); the sub-octave voices up to about 60 ms.
//
// BENT (bend = true; with bend = false none of this code runs and the output is bit-identical to the stock model):
//   Drift, Rot, Smoke, Hell, Melt, Stick, Rail (the README's table says what each one does).
//   Patch reroutes the existing path: 0 Norm; 1 Crush = STINK is also patched onto the wet output (the whole wet sound
//   is crushed, not only the repeats; the loop keeps its own copy); 2 Cross = the SMOLDER return of each channel is
//   written into the other channel's line (previous sample of the other channel, still behind the soft limit).
//
// Realtime: no allocation (the delay lines are members), no locks, no transcendental function per sample (exp2 and
// cos run every 32 samples), every divisor clamped.

#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace tire {

constexpr int kBuf = 16384, kMask = kBuf - 1;
constexpr int kVoices = 6;
constexpr int kCtl = 32;                    // control-rate interval (samples)
constexpr int kWin = 1024;                  // window table size

struct Settings
{
    float levelDb = 0.0f;
    int shift = -5;                         // semitones, whole
    float nightmare = 0.0f, smolder = 0.0f, stink = 0.0f, mix = 0.5f, tone = 0.75f, step = 0.5f;   // 0..1
    // BENT
    bool bend = false;
    float bDrift = 0.0f, bRot = 0.0f, bSmoke = 0.0f, bHell = 0.0f, bMelt = 0.0f, bStick = 0.0f;       // 0..1
    int bRail = 0;                          // 0 15V (stock), 1 9V, 2 Starve
    int bPatch = 0;                         // BENT re-patch: 0 Norm, 1 Crush, 2 Cross (only while bend is true)
    bool engage = true;                     // footswitch: false = true bypass (dry), 5 ms ramp
};

namespace detail {
struct Rng
{
    uint32_t s = 2463534242u;
    float next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (float)(s >> 8) * (1.0f / 16777216.0f); }   // 0..1
    uint32_t bits() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
};
inline float softclip(float x) { return x / (1.0f + std::fabs(x)); }
// Wet-path safety limiter: untouched below 0.8, smoothly bounded below 1.0 above it.
inline float limit(float x)
{
    const float a = std::fabs(x);
    if (a <= 0.8f) return x;
    const float y = 0.8f + 0.2f * softclip((a - 0.8f) * 5.0f);
    return x < 0.0f ? -y : y;
}
inline float hermite(const float* b, int head, float delay)
{
    const float pos = (float)head - delay;
    const int ip = (int)std::floor(pos);
    const float f = pos - (float)ip;
    const float ym1 = b[(unsigned)(ip - 1) & kMask], y0 = b[(unsigned)ip & kMask];
    const float y1 = b[(unsigned)(ip + 1) & kMask], y2 = b[(unsigned)(ip + 2) & kMask];
    const float c1 = 0.5f * (y1 - ym1), c2 = ym1 - 2.5f * y0 + 2.0f * y1 - 0.5f * y2;
    const float c3 = 0.5f * (y2 - ym1) + 1.5f * (y0 - y1);
    return ((c3 * f + c2) * f + c1) * f + y0;
}
}  // namespace detail

class Engine
{
public:
    void prepare(float fs)
    {
        fs_ = fs > 8000.0f ? fs : 48000.0f;
        for (int i = 0; i <= kWin; ++i)
        {
            const float p = (float)i / (float)kWin;
            const float s = std::sin(3.14159265f * p);
            win_[i] = s * s;                                 // Hann: win(p) + win(p + 0.5) = 1
        }
        static const float ms[kVoices] = { 40.0f, 52.0f, 61.0f, 22.0f, 85.0f, 120.0f };
        for (int v = 0; v < kVoices; ++v) wn_[v] = std::min(8000.0f, std::max(64.0f, ms[v] * 0.001f * fs_));
        eStep_ = 1.0f / (0.005f * fs_);
        reset();
    }

    void reset()
    {
        std::memset(buf_, 0, sizeof buf_);
        head_ = 0;
        static const float ph0[kVoices] = { 0.0f, 0.13f, 0.29f, 0.41f, 0.07f, 0.53f };
        for (int v = 0; v < kVoices; ++v) { ph_[v] = ph0[v]; g_[v] = 0.0f; dp_[v] = 0.0f; }
        for (int c = 0; c < 2; ++c) { fb_[c] = 0.0f; lp_[c] = 0.0f; dcx_[c] = 0.0f; dcy_[c] = 0.0f; hold_[c] = 0.0f; holdO_[c] = 0.0f; }
        holdPh_ = 1.0f;
        sSm_ = -999.0f;                                      // first control tick jumps straight to the target
        stepOff_ = 0.0f; stepTgt_ = 0.0f; stepCount_ = 0;
        gDry_ = gWet_ = gOut_ = -1.0f;
        e_ = 1.0f;
        env_ = 0.0f; drift_ = 0.0f; frozen_ = 0; rotLeft_ = 0; rotVal_ = 0.0f; rotMode_ = 0;
        rngS_ = detail::Rng(); rngB_ = detail::Rng(); rngB_.s = 0x9E3779B9u;
    }

    void set(const Settings& s) { set_ = s; }

    // in/out may alias (the MPC runs effects in place): each frame's input is read before its output is written.
    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
        int i = 0;
        while (i < n)
        {
            const int m = std::min(kCtl, n - i);
            control(inL + i, inR + i, m);
            for (int k = 0; k < m; ++k)
            {
                const float x[2] = { inL[i + k], inR[i + k] };
                float y[2];
                sample(x, y);
                outL[i + k] = y[0];
                outR[i + k] = y[1];
            }
            i += m;
        }
    }

private:
    // ------------------------------------------------------------------------------------------------------------
    // control rate: once per chunk of up to 32 samples
    void control(const float* a, const float* b, int m)
    {
        using namespace detail;
        const Settings& s = set_;
        const bool bend = s.bend;
        const float bDrift = bend ? s.bDrift : 0.0f, bRot = bend ? s.bRot : 0.0f, bSmoke = bend ? s.bSmoke : 0.0f;
        const float bHell = bend ? s.bHell : 0.0f, bMelt = bend ? s.bMelt : 0.0f, bStick = bend ? s.bStick : 0.0f;
        rail_ = bend ? s.bRail : 0;
        patch_ = bend ? std::clamp(s.bPatch, 0, 2) : 0;
        smoke_ = bSmoke; hell_ = bHell;
        rotP_ = bRot * 0.0016f;

        // input level (only the bends use it)
        if (bMelt > 0.0f)
        {
            float pk = 0.0f;
            for (int k = 0; k < m; ++k) pk = std::max(pk, std::max(std::fabs(a[k]), std::fabs(b[k])));
            env_ += (pk > env_ ? 0.35f : 0.02f) * (pk - env_);
        }
        // drift: a leaky random walk on the pitch, the finger on the clock
        float semis = (float)std::clamp(s.shift, -24, 12);
        if (bDrift > 0.0f)
        {
            drift_ = drift_ * 0.995f + (rngB_.next() * 2.0f - 1.0f) * 0.08f;
            semis += std::clamp(drift_ * 3.0f * bDrift, -3.0f, 3.0f);
        }
        if (bMelt > 0.0f) semis -= bMelt * 4.0f * std::min(1.0f, env_ * 2.0f);   // sags while the input is loud
        if (sSm_ < -900.0f) sSm_ = semis; else sSm_ += 0.08f * (semis - sSm_);

        // the stepping voice: a table of intervals, a new one every 1/3..1/20 s
        static const float steps[10] = { 0.0f, 7.0f, 12.0f, -5.0f, -12.0f, 5.0f, 3.0f, -7.0f, 19.0f, -24.0f };
        if (--stepCount_ <= 0)
        {
            const float rate = 3.0f + 17.0f * s.step;                               // steps per second
            stepCount_ = std::max(2, (int)(fs_ / (float)kCtl / rate));
            stepTgt_ = steps[rngS_.bits() % 10u];
        }
        stepOff_ += 0.45f * (stepTgt_ - stepOff_);

        float sv[kVoices];
        sv[0] = sSm_; sv[1] = sSm_ - 0.37f; sv[2] = sSm_ + 0.43f;
        sv[3] = sSm_ + stepOff_; sv[4] = sSm_ - 12.0f; sv[5] = sSm_ - 24.0f;
        // flavour weights
        const float mpos = std::clamp(s.nightmare, 0.0f, 1.0f) * 3.0f;
        float w[4];
        for (int k = 0; k < 4; ++k) w[k] = std::max(0.0f, 1.0f - std::fabs(mpos - (float)k));
        const float gt[kVoices] = { w[0] + 0.55f * w[1], 0.55f * w[1], 0.55f * w[1], w[2], w[3], 0.6f * w[3] };
        float sum = 0.0f;
        for (int v = 0; v < kVoices; ++v)
        {
            g_[v] += 0.25f * (gt[v] - g_[v]);
            act_[v] = g_[v] > 1e-4f;
            sum += g_[v];
            const float ratio = std::exp2(std::clamp(sv[v], -60.0f, 24.0f) * (1.0f / 12.0f));
            dp_[v] = (1.0f - ratio) / wn_[v];
        }
        norm_ = 1.0f / std::max(1.0f, sum);
        fuzz_ = w[3];

        // feedback, lo-fi, tone
        fbGain_ = std::clamp(s.smolder, 0.0f, 1.0f) * 0.93f;
        const float st = std::clamp(s.stink, 0.0f, 1.0f);
        stink_ = st > 0.002f;
        holdRate_ = 1.0f / (1.0f + 23.0f * st * st);
        float bits = 16.0f - 11.5f * std::pow(st, 0.7f);
        if (rail_ == 2) bits = std::min(bits, 10.0f);
        q_ = std::exp2(1.0f - bits);
        const float fc = 500.0f * std::pow(32.0f, std::clamp(s.tone, 0.0f, 1.0f));
        lpA_ = 1.0f - std::exp(-6.2831853f * std::min(fc, 0.45f * fs_) / fs_);
        ceil_ = rail_ == 1 ? 0.55f : (rail_ == 2 ? 0.28f : 0.0f);

        // freeze (cold joint on the address line)
        if (bStick > 0.0f)
        {
            if (frozen_ > 0) --frozen_;
            else if (rngB_.next() < bStick * 0.0025f) frozen_ = 45 + (int)(rngB_.next() * 180.0f);
        }
        else frozen_ = 0;

        // mix and level, ramped across the chunk
        const float mx = std::clamp(s.mix, 0.0f, 1.0f);
        const float td = std::cos(mx * 1.5707963f), tw = std::sin(mx * 1.5707963f);
        const float to = std::exp2(std::clamp(s.levelDb, -60.0f, 12.0f) * 0.16609640f);
        if (gDry_ < 0.0f) { gDry_ = td; gWet_ = tw; gOut_ = to; }
        sD_ = (td - gDry_) / (float)m; sW_ = (tw - gWet_) / (float)m; sO_ = (to - gOut_) / (float)m;
        dryT_ = td; wetT_ = tw; outT_ = to;
        left_ = m;
    }

    // ------------------------------------------------------------------------------------------------------------
    void sample(const float* x, float* y)
    {
        using namespace detail;
        float wet[2] = { 0.0f, 0.0f };
        const bool frozen = frozen_ > 0;
        // write the input plus the feedback; a stuck write (Rot) holds or flips the sample
        if (!frozen)
        {
            head_ = (head_ + 1) & kMask;
            for (int c = 0; c < 2; ++c)
            {
                float in = x[c] + fb_[patch_ == 2 ? 1 - c : c] * fbGain_;   // Cross: other channel's previous return
                if (rotP_ > 0.0f)
                {
                    if (rotLeft_ <= 0 && rngB_.next() < rotP_)
                    {
                        rotLeft_ = 16 + (int)(rngB_.next() * 200.0f);
                        rotMode_ = (int)(rngB_.bits() & 1u);
                        rotVal_ = in;
                    }
                    if (rotLeft_ > 0) { in = rotMode_ == 0 ? rotVal_ : -0.5f * in; if (c == 1) --rotLeft_; }
                }
                buf_[c][head_] = in;
            }
        }
        static const float roff[kVoices] = { 0.0f, 0.31f, 0.67f, 0.43f, 0.0f, 0.19f };
        for (int c = 0; c < 2; ++c)
        {
            const float* b = buf_[c];
            float acc = 0.0f;
            for (int v = 0; v < kVoices; ++v)
            {
                if (!act_[v]) continue;
                float pa = ph_[v] + (c ? roff[v] : 0.0f);
                pa -= std::floor(pa);
                float pb = pa + 0.5f;
                if (pb >= 1.0f) pb -= 1.0f;
                const float da = std::max(2.0f, pa * wn_[v]), db = std::max(2.0f, pb * wn_[v]);
                float wa = winAt(pa), wb = winAt(pb);
                if (smoke_ > 0.0f) { wa -= smoke_ * wa * (1.0f - wa); wb -= smoke_ * wb * (1.0f - wb); }
                acc += g_[v] * (hermite(b, head_, da) * wa + hermite(b, head_, db) * wb);
            }
            wet[c] = acc * norm_;
        }
        for (int v = 0; v < kVoices; ++v)
        {
            float p = ph_[v] + dp_[v];
            if (p >= 1.0f) p -= 1.0f;
            if (p < 0.0f) p += 1.0f;
            ph_[v] = p;
        }
        holdPh_ += holdRate_;
        const bool grab = holdPh_ >= 1.0f;
        if (grab) holdPh_ -= 1.0f;

        for (int c = 0; c < 2; ++c)
        {
            float u = wet[c];
            if (fuzz_ > 0.001f)
            {
                const float f = softclip(u * (1.0f + 9.0f * fuzz_)) * 1.2f;
                u += fuzz_ * (f - u);
            }
            if (hell_ > 0.0f)
            {
                float h = u * (1.0f + 6.0f * hell_);
                h = h > 0.0f ? h / (1.0f + 0.4f * h) : h / (1.0f - 1.6f * h);
                u += hell_ * (h * 1.2f - u);
            }
            if (stink_)
            {
                if (grab) hold_[c] = u;
                u = hold_[c];
                u = std::floor(u / q_ + 0.5f) * q_;
            }
            if (ceil_ > 0.0f) u = ceil_ * softclip(u / ceil_) * 1.4f;
            // DC block, then TONE
            const float d = u - dcx_[c] + 0.9990f * dcy_[c];
            dcx_[c] = u; dcy_[c] = d;
            lp_[c] += lpA_ * (d - lp_[c]);
            u = limit(lp_[c]);
            fb_[c] = softclip(u);
            if (patch_ == 1 && stink_)                       // Crush: same sample-rate / bit reduction on the wet output
            {
                if (grab) holdO_[c] = u;
                u = std::floor(holdO_[c] / q_ + 0.5f) * q_;
            }
            wet[c] = u;
        }
        gDry_ += sD_; gWet_ += sW_; gOut_ += sO_;
        if (--left_ <= 0) { gDry_ = dryT_; gWet_ = wetT_; gOut_ = outT_; sD_ = sW_ = sO_ = 0.0f; }
        if (set_.engage) e_ = std::min(1.0f, e_ + eStep_); else e_ = std::max(0.0f, e_ - eStep_);
        for (int c = 0; c < 2; ++c)
        {
            float o = (x[c] * gDry_ + wet[c] * gWet_) * gOut_;
            if (e_ < 1.0f) o = e_ <= 0.0f ? x[c] : x[c] + (o - x[c]) * e_;     // engage ramp / true bypass
            if (!(o > -4.0f && o < 4.0f)) o = 0.0f;       // never let a NaN or a runaway reach the host
            y[c] = o;
        }
    }

    float winAt(float p) const
    {
        const float t = p * (float)kWin;
        const int i = std::min(kWin - 1, (int)t);
        const float f = t - (float)i;
        return win_[i] + f * (win_[i + 1] - win_[i]);
    }

    Settings set_;
    float fs_ = 48000.0f;
    float buf_[2][kBuf] = {};
    int head_ = 0;
    float win_[kWin + 1] = {};
    float wn_[kVoices] = {}, ph_[kVoices] = {}, dp_[kVoices] = {}, g_[kVoices] = {};
    bool act_[kVoices] = {};
    float norm_ = 1.0f, fuzz_ = 0.0f, fbGain_ = 0.0f, holdRate_ = 1.0f, holdPh_ = 1.0f, q_ = 1.0f, lpA_ = 0.5f;
    float ceil_ = 0.0f, smoke_ = 0.0f, hell_ = 0.0f, rotP_ = 0.0f;
    bool stink_ = false;
    int rail_ = 0, patch_ = 0;
    float fb_[2] = {}, lp_[2] = {}, dcx_[2] = {}, dcy_[2] = {}, hold_[2] = {}, holdO_[2] = {};
    float sSm_ = -999.0f, stepOff_ = 0.0f, stepTgt_ = 0.0f;
    int stepCount_ = 0;
    float gDry_ = -1.0f, gWet_ = 0.0f, gOut_ = 1.0f, sD_ = 0.0f, sW_ = 0.0f, sO_ = 0.0f;
    float dryT_ = 1.0f, wetT_ = 0.0f, outT_ = 1.0f;
    int left_ = 0;
    float e_ = 1.0f, eStep_ = 0.004f;
    float env_ = 0.0f, drift_ = 0.0f, rotVal_ = 0.0f;
    int frozen_ = 0, rotLeft_ = 0, rotMode_ = 0;
    detail::Rng rngS_, rngB_;
};

}  // namespace tire
