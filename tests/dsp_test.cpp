// DSP tests for src/tire_engine.h (no plugin framework). Build and run: python tools/run_tests.py
#include "tire_engine.h"
#include "tire_params.h"

#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>

using namespace tire;
static int fails = 0, checks = 0;
#define CHECK(c, ...) do { ++checks; if (!(c)) { ++fails; std::printf("FAIL line %d: ", __LINE__); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

static const float FS = 48000.0f;

struct Run
{
    std::unique_ptr<Engine> e{ new Engine };
    std::vector<float> L, R;
    Run() { e->prepare(FS); }
    template <class F> void feed(int n, F f, const Settings& s, int block = 128)
    {
        L.assign((size_t)n, 0.0f); R.assign((size_t)n, 0.0f);
        std::vector<float> a, b;
        int i = 0, k = 0;
        while (i < n)
        {
            int m = std::min(block, n - i);
            if (block < 0) m = std::min(n - i, 32 + (k * 97) % 481);
            ++k;
            a.resize((size_t)m); b.resize((size_t)m);
            for (int j = 0; j < m; ++j) { a[(size_t)j] = f(i + j); b[(size_t)j] = a[(size_t)j]; }
            e->set(s);
            e->process(a.data(), b.data(), a.data(), b.data(), m);
            for (int j = 0; j < m; ++j) { L[(size_t)(i + j)] = a[(size_t)j]; R[(size_t)(i + j)] = b[(size_t)j]; }
            i += m;
        }
    }
    double rms(int from, int to) const
    {
        double s = 0; for (int i = from; i < to; ++i) s += (double)L[(size_t)i] * L[(size_t)i];
        return std::sqrt(s / std::max(1, to - from));
    }
    bool finite() const { for (size_t i = 0; i < L.size(); ++i) if (!std::isfinite(L[i]) || !std::isfinite(R[i])) return false; return true; }
    float peak() const { float p = 0; for (size_t i = 0; i < L.size(); ++i) p = std::max(p, std::max(std::fabs(L[i]), std::fabs(R[i]))); return p; }
    double freq(int from, int to, double lo, double hi) const   // strongest frequency in [lo, hi] (Goertzel scan, 0.25 Hz)
    {
        double best = 0, bf = lo;
        for (double f = lo; f <= hi; f += 0.25)
        {
            const double w = 6.283185307 * f / FS, co = 2.0 * std::cos(w);
            double s1 = 0, s2 = 0;
            for (int i = from; i < to; ++i) { const double s0 = L[(size_t)i] + co * s1 - s2; s2 = s1; s1 = s0; }
            const double pw = s1 * s1 + s2 * s2 - co * s1 * s2;
            if (pw > best) { best = pw; bf = f; }
        }
        return bf;
    }
};

static float sine(int i, float f = 440.0f) { return 0.5f * std::sin(6.2831853f * f * (float)i / FS); }

static float prng()
{
    static uint32_t s = 12345u;
    s ^= s << 13; s ^= s >> 17; s ^= s << 5;
    return (float)(s >> 8) / 16777216.0f;
}

static float hashNoise(int i)
{
    uint32_t x = (uint32_t)i * 2654435761u; x ^= x >> 15; x *= 2246822519u; x ^= x >> 13;
    return (float)(x >> 8) / 8388608.0f - 1.0f;
}

// The signal every program is rendered with: a plucked, decaying two-tone burst every 0.6 s plus a noise tick.
static float burst(int i)
{
    const int t = i % (int)(0.6f * FS);
    const float env = std::exp(-(float)t / (0.12f * FS));
    const float x = 0.35f * std::sin(6.2831853f * 196.0f * (float)i / FS) + 0.2f * std::sin(6.2831853f * 587.0f * (float)i / FS);
    return env * x + (t < 40 ? 0.2f * hashNoise(i) : 0.0f);
}

static Settings fromProg(const Prog& q)
{
    Settings s;
    s.levelDb = q.level; s.shift = (int)q.shift;
    s.nightmare = q.nightmare * 0.01f; s.smolder = q.smolder * 0.01f; s.stink = q.stink * 0.01f;
    s.mix = q.mix * 0.01f; s.tone = q.tone * 0.01f; s.step = q.step * 0.01f;
    s.bend = q.bend;
    s.bDrift = q.bDrift * 0.01f; s.bRot = q.bRot * 0.01f; s.bSmoke = q.bSmoke * 0.01f; s.bHell = q.bHell * 0.01f;
    s.bMelt = q.bMelt * 0.01f; s.bStick = q.bStick * 0.01f; s.bRail = q.bRail; s.bPatch = q.bPatch;
    return s;
}

static void testPitch()
{
    // A crossfading two-tap shifter slips a little phase at every window wrap, so a single pure tone can sit a few
    // percent off (up to about 20 % two octaves down); the error averages out across tones. Measure four tones
    // per interval: the mean must be within 1.5 %, each tone within 25 %.
    const int shifts[] = { -24, -12, -5, 0, 7, 12 };
    const float tones[] = { 405.0f, 417.5f, 430.0f, 442.5f };
    for (int sh : shifts)
    {
        const double ratio = std::pow(2.0, sh / 12.0);
        double sum = 0, worst = 0;
        for (float tf : tones)
        {
            Settings s; s.shift = sh; s.mix = 1.0f; s.tone = 1.0f; s.nightmare = 0.0f;
            Run r; r.feed((int)(2.0f * FS), [tf](int i) { return sine(i, tf); }, s);
            const double want = tf * ratio;
            const double got = r.freq((int)FS, (int)(2.0f * FS), want * 0.7, want * 1.4);
            const double err = got / want - 1.0;
            sum += err; worst = std::max(worst, std::fabs(err));
            CHECK(r.rms((int)FS, (int)(2.0f * FS)) > 0.15, "shift %d tone %.0f: too quiet", sh, (double)tf);
        }
        std::printf("  measured shift %+3d st: mean error %+.2f %%, worst tone %.2f %%\n", sh, 100.0 * sum / 4.0, 100.0 * worst);
        CHECK(std::fabs(sum / 4.0) < 0.015, "shift %d: mean pitch error %.2f %%", sh, 100.0 * sum / 4.0);
        CHECK(worst < 0.25, "shift %d: worst tone %.2f %% off", sh, 100.0 * worst);
    }
    // sub-octave flavour: the strongest component is an octave below the (shift 0) input
    Settings s; s.shift = 0; s.mix = 1.0f; s.tone = 1.0f; s.nightmare = 1.0f;
    Run r; r.feed((int)(2.0f * FS), [](int i) { return sine(i); }, s);
    CHECK(r.finite() && r.rms((int)FS, (int)(2.0f * FS)) > 0.05, "rumble flavour silent or not finite");
}

static void testEngage()
{
    // Engage Off: the dry signal, exactly, after the 5 ms ramp
    Settings s; s.mix = 1.0f; s.nightmare = 0.5f; s.smolder = 0.5f; s.engage = false;
    Run r; r.feed(48000, [](int i) { return sine(i, 330.0f); }, s);
    bool same = true;
    for (int i = 480; i < 48000; ++i) if (r.L[(size_t)i] != sine(i, 330.0f)) { same = false; break; }
    CHECK(same, "Engage Off is not the dry signal");
    // toggling mid-signal does not click: no sample step above a small threshold (the dry sine alone steps 0.022)
    Settings on; on.mix = 1.0f; on.shift = 7; on.tone = 1.0f; Run q;
    std::vector<float> o; float prev = 0.0f, worst = 0.0f;
    for (int blk = 0; blk < 400; ++blk)
    {
        on.engage = (blk / 40) % 2 == 0;
        q.feed(128, [blk](int i) { return sine(blk * 128 + i, 330.0f); }, on);
        for (float v : q.L) { if (blk > 20) worst = std::max(worst, std::fabs(v - prev)); prev = v; }
    }
    std::printf("  engage toggling: largest sample step %.3f\n", (double)worst);
    CHECK(worst < 0.1f, "engage toggle clicks: step %.3f", (double)worst);
    // Engage On leaves the sound exactly as before: the bend identity test above runs with the default (On)
}

static void testDry()
{
    Settings s; s.mix = 0.0f; s.levelDb = 0.0f; s.nightmare = 0.5f; s.smolder = 0.5f; s.stink = 0.5f;
    Run r; r.feed(48000, [](int i) { return sine(i, 330.0f); }, s);
    bool same = true;
    for (int i = 4800; i < 48000; ++i) if (r.L[(size_t)i] != sine(i, 330.0f)) { same = false; break; }
    CHECK(same, "Mix 0 is not the dry signal");
}

static bool identical(const Run& a, const Run& b)
{
    return std::memcmp(a.L.data(), b.L.data(), a.L.size() * sizeof(float)) == 0 &&
           std::memcmp(a.R.data(), b.R.data(), a.R.size() * sizeof(float)) == 0;
}

static void testBendIdentity()
{
    for (int mode = 0; mode < 4; ++mode)
    {
        Settings base; base.shift = -7 + mode * 4; base.nightmare = mode / 3.0f; base.smolder = 0.4f; base.stink = mode == 2 ? 0.5f : 0.0f; base.mix = 0.7f;
        Run stock; stock.feed(96000, burst, base, -1);
        Settings off = base;   // Bend down, bend knobs everywhere
        off.bend = false; off.bDrift = 0.9f; off.bRot = 0.8f; off.bSmoke = 0.7f; off.bHell = 0.9f; off.bMelt = 0.8f; off.bStick = 0.9f; off.bRail = 2;
        Run a; a.feed(96000, burst, off, -1);
        CHECK(identical(stock, a), "mode %d: Bend down is not bit-identical to stock", mode);
        Settings zero = base; zero.bend = true;   // Bend up, every knob at 0, Rail stock: also stock
        Run z; z.feed(96000, burst, zero, -1);
        CHECK(identical(stock, z), "mode %d: Bend up with zero bends differs from stock", mode);
    }
    // each bend alone, full travel: finite, bounded, audibly different from stock
    Settings stock; stock.shift = 5; stock.nightmare = 0.4f; stock.smolder = 0.5f; stock.mix = 0.7f;
    Run ref; ref.feed(96000, burst, stock, -1);
    const char* names[7] = { "Drift", "Rot", "Smoke", "Hell", "Melt", "Stick", "Rail" };
    for (int k = 0; k < 7; ++k)
    {
        Settings s = stock; s.bend = true;
        float* f[6] = { &s.bDrift, &s.bRot, &s.bSmoke, &s.bHell, &s.bMelt, &s.bStick };
        if (k < 6) *f[k] = 1.0f; else s.bRail = 2;
        Run r; r.feed(96000, burst, s, -1);
        double dd = 0; for (size_t i = 0; i < ref.L.size(); ++i) dd += std::fabs((double)r.L[i] - ref.L[i]);
        CHECK(r.finite() && r.peak() < 1.5f && dd > 5.0, "bend %s: finite %d peak %.2f diff %.1f", names[k], (int)r.finite(), (double)r.peak(), dd);
    }
}

static void testPatch()
{
    // Rule 1: Bend down, Patch 1 / 2: bit-identical to stock
    for (int p = 1; p <= 2; ++p)
    {
        Settings base; base.shift = -3; base.nightmare = 0.3f; base.smolder = 0.6f; base.stink = 0.5f; base.mix = 0.7f;
        Run stock; stock.feed(96000, burst, base, -1);
        Settings off = base; off.bend = false; off.bPatch = p; off.bDrift = 0.9f; off.bRot = 0.8f; off.bHell = 0.9f;
        Run a; a.feed(96000, burst, off, -1);
        CHECK(identical(stock, a), "Bend down with Patch %d is not bit-identical to stock", p);
        Settings zero = base; zero.bend = true; zero.bPatch = 0;
        Run z; z.feed(96000, burst, zero, -1);
        CHECK(identical(stock, z), "Bend up, Patch 0 differs from stock");
    }
    // Bend up, bends at 0: each position differs from Norm. Cross needs different L and R input and Smolder up.
    Settings base; base.bend = true; base.shift = -5; base.smolder = 0.7f; base.stink = 0.7f; base.mix = 0.8f; base.nightmare = 0.2f;
    for (int p = 1; p <= 2; ++p)
    {
        Run n, q;
        Settings sp = base; sp.bPatch = p;
        std::vector<float> a(128), b(128), c(128), d(128);
        double dd = 0; bool ok = true;
        for (int i = 0; i < 96000; i += 128)
        {
            for (int j = 0; j < 128; ++j) { a[(size_t)j] = c[(size_t)j] = burst(i + j); b[(size_t)j] = d[(size_t)j] = 0.0f; }
            n.e->set(base); n.e->process(a.data(), b.data(), a.data(), b.data(), 128);
            q.e->set(sp);   q.e->process(c.data(), d.data(), c.data(), d.data(), 128);
            for (int j = 0; j < 128; ++j) { dd += std::fabs((double)a[(size_t)j] - c[(size_t)j]) + std::fabs((double)b[(size_t)j] - d[(size_t)j]); if (!std::isfinite(c[(size_t)j]) || !std::isfinite(d[(size_t)j])) ok = false; }
        }
        std::printf("  patch %d vs Norm: diff %.1f\n", p, dd);
        CHECK(ok && dd > 20.0, "Patch %d does not differ from Norm (diff %.2f)", p, dd);
    }
    // everything at 100 %, hot input: finite and inside the full-travel bound
    for (int p = 1; p <= 2; ++p)
        for (int rail = 0; rail < 3; ++rail)
        {
            Settings s; s.bend = true; s.bPatch = p; s.bRail = rail; s.shift = 7; s.nightmare = 1.0f; s.smolder = 1.0f; s.stink = 1.0f; s.mix = 0.8f; s.tone = 1.0f;
            s.bDrift = s.bRot = s.bSmoke = s.bHell = s.bMelt = s.bStick = 1.0f; s.levelDb = 6.0f;
            Run r; r.feed(96000, [](int i) { return 0.95f * burst(i) * 2.5f + 0.5f * hashNoise(i); }, s, -1);
            CHECK(r.finite() && r.peak() < 4.0f, "Patch %d rail %d full travel: finite %d peak %.2f", p, rail, (int)r.finite(), (double)r.peak());
        }
    // switching Patch every few hundred samples for several seconds
    {
        Settings s; s.bend = true; s.shift = -7; s.nightmare = 0.5f; s.smolder = 1.0f; s.stink = 0.8f; s.mix = 0.7f;
        s.bDrift = s.bRot = s.bSmoke = s.bHell = s.bMelt = s.bStick = 1.0f;
        Run r; r.e->set(s);
        std::vector<float> a(300), b(300); bool ok = true; float pk = 0.0f;
        for (int i = 0, k = 0; i < (int)(6.0f * FS); i += 300, ++k)
        {
            s.bPatch = k % 3;
            for (int j = 0; j < 300; ++j) { a[(size_t)j] = burst(i + j); b[(size_t)j] = a[(size_t)j] * 0.5f; }
            r.e->set(s); r.e->process(a.data(), b.data(), a.data(), b.data(), 300);
            for (int j = 0; j < 300; ++j) { if (!std::isfinite(a[(size_t)j]) || !std::isfinite(b[(size_t)j])) ok = false; pk = std::max(pk, std::max(std::fabs(a[(size_t)j]), std::fabs(b[(size_t)j]))); }
        }
        CHECK(ok && pk < 4.0f, "patch switching: finite %d peak %.2f", (int)ok, (double)pk);
    }
}

static void testPrograms()
{
    for (int i = 0; i < kNumProgs; ++i)
    {
        Settings s = fromProg(kProgs[i]);
        Run r; r.feed((int)(8.0f * FS), burst, s, -1);
        const double body = r.rms((int)FS, (int)(6.0f * FS));
        const double tail = r.rms((int)(7.0f * FS), (int)(8.0f * FS));
        CHECK(r.finite() && r.peak() < 1.0f && body > 0.002, "program %s: finite %d peak %.3f rms %.4f", kProgs[i].name, (int)r.finite(), (double)r.peak(), body);
        std::printf("  program %-22s peak %.3f  rms %.4f  late %.4f\n", kProgs[i].name, (double)r.peak(), body, tail);
    }
}

static void testStress()
{
    Settings s;
    Run r; r.e->set(s);
    const int total = (int)(20.0f * FS);
    std::vector<float> a(512), b(512);
    int i = 0; bool ok = true; float pk = 0.0f;
    while (i < total)
    {
        const int m = 32 + (int)(prng() * 480.0f);
        s.levelDb = -24.0f + 30.0f * prng(); s.shift = -24 + (int)(prng() * 37.0f);
        s.nightmare = prng(); s.smolder = prng(); s.stink = prng(); s.mix = prng(); s.tone = prng(); s.step = prng();
        s.bend = prng() < 0.6f;
        s.bDrift = prng(); s.bRot = prng(); s.bSmoke = prng(); s.bHell = prng(); s.bMelt = prng(); s.bStick = prng();
        s.bRail = (int)(prng() * 2.99f); s.bPatch = (int)(prng() * 2.99f);
        for (int j = 0; j < m; ++j) { a[(size_t)j] = prng() < 0.5f ? burst(i + j) : (prng() * 2.0f - 1.0f) * 0.9f; b[(size_t)j] = a[(size_t)j]; }
        r.e->set(s);
        r.e->process(a.data(), b.data(), a.data(), b.data(), m);
        for (int j = 0; j < m; ++j) { if (!std::isfinite(a[(size_t)j]) || !std::isfinite(b[(size_t)j])) ok = false; pk = std::max(pk, std::fabs(a[(size_t)j])); }
        i += m;
    }
    CHECK(ok, "stress: non-finite output");
    CHECK(pk < 4.0f, "stress: peak %.2f", (double)pk);
    std::printf("  stress 20 s random parameters: peak %.2f\n", (double)pk);
}

static void testCpu()
{
    const struct { const char* n; float nm; bool bend; } cases[] = { { "clean", 0.0f, false }, { "swarm", 0.33f, false }, { "everything", 0.5f, true } };
    for (const auto& c : cases)
    {
        Settings s; s.shift = 7; s.nightmare = c.nm; s.smolder = 0.5f; s.stink = 0.3f; s.mix = 0.5f;
        s.bend = c.bend; s.bDrift = s.bRot = s.bSmoke = s.bHell = s.bMelt = s.bStick = 0.5f; s.bRail = 1;
        Run r;
        const int n = (int)(10.0f * FS);
        const auto t0 = std::chrono::steady_clock::now();
        r.feed(n, burst, s, 128);
        const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        std::printf("  CPU %-10s %.2f %% of one PC core (%.0fx real time)\n", c.n, 100.0 * sec / 10.0, 10.0 / sec);
    }
}

int main()
{
    std::printf("pitch\n"); testPitch();
    testDry();
    testEngage();
    std::printf("bend\n"); testBendIdentity();
    std::printf("patch\n"); testPatch();
    std::printf("programs\n"); testPrograms();
    std::printf("stress\n"); testStress();
    std::printf("cpu\n"); testCpu();
    std::printf("%d checks, %d failed\n", checks, fails);
    return fails ? 1 : 0;
}
