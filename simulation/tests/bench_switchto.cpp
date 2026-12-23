// tests/bench_switchto.cpp
// Checked-in reproduction of the switchTo() metadata-migration benchmark.
//
// Protocol (matches main_template.tex Section IX):
//   NP      = 100,000
//   WARMUP  = 5 untimed switches per capacity
//   TRIALS  = 50 timed switches per capacity, interleaved across capacities
//   Setup   = 2*C references into S3-FIFO, then switchTo(ARC)
//
// The interleaving avoids the thermal/frequency bias of running capacities in
// ascending order. We separate two components because they scale differently:
//   migration  = resident() + sort by recency + copy access counts + load()
//                (the state transfer that a real switchTo() must perform)
//   construct  = mkPolicy(ARC) allocates O(NP) metadata arrays; this fixed
//                allocation dominates end-to-end latency at small C and is
//                highly variable run-to-run.
//
// Output columns:
//   C,end_to_end_median_us,migration_median_us,construct_median_us,p95_end_us,us_per_page,n
//
// Build/run:
//   g++ -O2 -std=c++17 -o /tmp/bench_switchto tests/bench_switchto.cpp
//   /tmp/bench_switchto
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <map>
#include <string>
#include <vector>

#define main pathA_sim_main
#include "../src/pathA_sim.cpp"
#undef main

using clk = std::chrono::steady_clock;

static double us(clk::time_point a, clk::time_point b) {
    return std::chrono::duration<double, std::micro>(b - a).count();
}

static double percentile(std::vector<double> v, double p) {
    if (v.empty()) return 0.0;
    std::sort(v.begin(), v.end());
    size_t idx = (size_t)std::llround(p * (double)(v.size() - 1));
    return v[idx];
}

struct Sample {
    double end, mig, con;
};

int main() {
    NP = 100000;
    const int WARMUP = 5;
    const int TRIALS = 50;
    const std::vector<int> caps = {64, 512, 4096, 16384};

    auto one = [&](int C) -> Sample {
        auto s3 = mkPolicy("S3-FIFO", C);
        std::vector<u32> last(NP, 0);
        std::vector<uint16_t> cnt(NP, 1);
        for (int i = 0; i < C * 2; i++) {
            u32 p = (u32)(i % (C + 10));
            s3->access(p);
            last[p] = (u32)(i + 1);
        }
        auto t0 = clk::now();
        auto pg = s3->resident();
        std::sort(pg.begin(), pg.end(), [&](u32 a, u32 b) { return last[a] < last[b]; });
        std::vector<uint16_t> cv;
        cv.reserve(pg.size());
        for (u32 q : pg) cv.push_back(cnt[q]);
        auto t1 = clk::now();
        auto arc = mkPolicy("ARC", C);
        auto t2 = clk::now();
        arc->load(pg, cv);
        auto t3 = clk::now();
        // Keep the migration observable to the optimiser.
        volatile size_t resident = arc->resident().size();
        (void)resident;
        return {us(t0, t3), us(t0, t1) + us(t2, t3), us(t1, t2)};
    };

    std::printf("C,end_to_end_median_us,migration_median_us,construct_median_us,p95_end_us,us_per_page,n\n");
    std::map<int, std::vector<Sample>> samples;
    for (int C : caps) samples[C].reserve(TRIALS);

    // Warm up every capacity before timing any of them.
    for (int i = 0; i < WARMUP; i++)
        for (int C : caps) (void)one(C);

    // Interleave capacities trial-by-trial so thermal/frequency drift does not
    // systematically bias one capacity.
    for (int t = 0; t < TRIALS; t++)
        for (int C : caps) samples[C].push_back(one(C));

    for (int C : caps) {
        auto& s = samples[C];
        std::vector<double> end, mig, con;
        end.reserve(s.size());
        mig.reserve(s.size());
        con.reserve(s.size());
        for (auto& x : s) {
            end.push_back(x.end);
            mig.push_back(x.mig);
            con.push_back(x.con);
        }
        double end_med = percentile(end, 0.50);
        double mig_med = percentile(mig, 0.50);
        double con_med = percentile(con, 0.50);
        double p95_end = percentile(end, 0.95);
        std::printf("%d,%.2f,%.2f,%.2f,%.2f,%.4f,%zu\n", C, end_med, mig_med, con_med,
                    p95_end, mig_med / (double)C, s.size());
    }
    return 0;
}
