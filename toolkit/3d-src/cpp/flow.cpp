// Bakes the ways of the particles that flow through template M's cutaway (assets/vendor/flow.js).
// The ways are stored in the vessel's own terms, so one bake serves any number of chambers: for each particle, K samples
// of one life as (s, a): s = how far along the way through the vessel (0 in, 1 out), a = how far to the side of the
// way's centre line (-1..1 of the room there). s advances with a speed that wanders (slow where a particle lingers), a
// follows curl-like noise. s3d.js maps (s, a) onto the centre line of the vessel it has built and plays the samples back
// with a phase per particle, so a render simulates nothing and every render is the same.
// Build: g++ -O2 -std=c++17 -Wall flow.cpp -o flow && ./flow > ../../assets/vendor/flow.js
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

static const int N = 560, K = 120, SUB = 24;   // particles, samples per life, integration steps per sample
static const int SCALE = 16000;

static uint32_t hash32(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static double rnd(uint32_t i, uint32_t k) { return hash32(i * 2654435761U + k * 40503U + 17U) / 4294967295.0; }
// smooth value noise in one dimension, period-free
static double noise(double x, uint32_t seed) {
    double f = std::floor(x), t = x - f; uint32_t i = (uint32_t)(int64_t)f;
    double a = rnd(i, seed) * 2 - 1, b = rnd(i + 1, seed) * 2 - 1; t = t * t * (3 - 2 * t);
    return a + (b - a) * t;
}

int main() {
    std::vector<int16_t> out; out.reserve((size_t)N * K * 3);
    for (int i = 0; i < N; i++) {
        // integrate once to learn the particle's own length of life, then again normalised so that it ends at s = 1
        std::vector<double> ss, aa; double s = 0, a = (rnd(i, 1) * 2 - 1) * 0.8;
        const int steps = K * SUB;
        for (int q = 0; q < steps; q++) {
            double u = (double)q / steps;
            double v = 0.55 + 0.45 * noise(u * 9.0 + rnd(i, 2) * 50, 100 + i);          // lingers and hurries
            s += v;
            double pull = -0.9 * a;                                                      // back towards the middle of the way
            double turn = 2.6 * noise(u * 26.0 + rnd(i, 3) * 80, 500 + i) + 1.3 * noise(u * 61.0, 900 + i);
            a += (pull + turn) * (6.0 / steps);
            if (a > 1) a = 1 - (a - 1) * 0.5; if (a < -1) a = -1 - (a + 1) * 0.5;       // the walls give it back
            if (q % SUB == 0) { ss.push_back(s); aa.push_back(a); }
        }
        for (int k = 0; k < K; k++) {
            out.push_back((int16_t)std::lround(ss[k] / s * SCALE));
            out.push_back((int16_t)std::lround(aa[k] * SCALE));
            out.push_back((int16_t)std::lround((rnd(i, 7) * 2 - 1) * SCALE));            // a place in depth, kept for the whole life
        }
    }
    static const char* B = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    const uint8_t* p = (const uint8_t*)out.data(); size_t n = out.size() * 2; std::string b;
    for (size_t i = 0; i < n; i += 3) {
        uint32_t v = p[i] << 16 | (i + 1 < n ? p[i + 1] << 8 : 0) | (i + 2 < n ? p[i + 2] : 0);
        b += B[v >> 18 & 63]; b += B[v >> 12 & 63]; b += i + 1 < n ? B[v >> 6 & 63] : '='; b += i + 2 < n ? B[v & 63] : '=';
    }
    std::printf("/* baked by toolkit/3d-src/cpp/flow.cpp - do not edit */\nwindow.__S3D_FLOW={n:%d,k:%d,scale:%d,data:\"%s\"};\n", N, K, SCALE, b.c_str());
    return 0;
}
