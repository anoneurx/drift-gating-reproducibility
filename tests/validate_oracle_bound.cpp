// tests/validate_oracle_bound.cpp
// Reproduces the two-sided non-additivity of the independent-replay oracle:
//   (1) state-carrying execution can BEAT the oracle  (oracle is not a lower bound)
//   (2) state-carrying execution can LOSE to the oracle (oracle is not an upper bound)
//   (3) a deliberately bad switching schedule can lose by a large margin, which is a
//       schedule-selection effect rather than a property of the oracle model.
//
// All numbers printed here are asserted; `make test` fails if any changes.
#include <algorithm>
#include <cstdio>
#include <numeric>
#include <string>
#include <vector>

#define main pathA_sim_main
#include "../src/pathA_sim.cpp"
#undef main

static int g_pass = 0, g_fail = 0;

static void check(const std::string& name, bool ok, const std::string& detail = "") {
    if (ok) {
        g_pass++;
        std::printf("  PASS  %s\n", name.c_str());
    } else {
        g_fail++;
        std::printf("  FAIL  %s%s%s\n", name.c_str(), detail.empty() ? "" : ": ", detail.c_str());
    }
}

static std::vector<size_t> windowMisses(const std::string& policy, int C,
                                        const std::vector<u32>& tr, size_t W) {
    size_t T = tr.size() / W;
    std::vector<size_t> wm(T, 0);
    auto p = mkPolicy(policy, C);
    for (size_t i = 0; i < T * W; i++)
        if (!p->access(tr[i])) wm[i / W]++;
    return wm;
}

static std::vector<PolicyRun> makeRuns(const std::vector<std::string>& names, int C,
                                       const std::vector<u32>& tr, size_t W) {
    std::vector<PolicyRun> pr(names.size());
    for (size_t k = 0; k < names.size(); k++) {
        pr[k].name = names[k];
        pr[k].winMiss = windowMisses(names[k], C, tr, W);
    }
    return pr;
}

static std::vector<size_t> fullReplaySegmentMisses(
    const std::string& policy, int C, const std::vector<u32>& trace,
    const std::vector<size_t>& segmentEnds) {
    auto cache = mkPolicy(policy, C);
    std::vector<size_t> misses(segmentEnds.size(), 0);
    size_t segment = 0;
    for (size_t i = 0; i < trace.size(); ++i) {
        while (segment < segmentEnds.size() && i >= segmentEnds[segment]) segment++;
        if (segment == segmentEnds.size()) {
            throw std::invalid_argument("segment ends do not cover the trace");
        }
        if (!cache->access(trace[i])) misses[segment]++;
    }
    if (segmentEnds.empty() || segmentEnds.back() != trace.size()) {
        throw std::invalid_argument("segment ends must cover the complete trace");
    }
    return misses;
}

// Execute a fixed per-window policy schedule in one live cache, migrating resident
// pages at every boundary via resident()/load() (the same path as switchTo()).
static size_t runSchedule(const std::vector<PolicyRun>& pr, const std::vector<size_t>& sched,
                          int C, const std::vector<u32>& tr, size_t W,
                          std::vector<size_t>* perWindow = nullptr) {
    size_t T = tr.size() / W;
    std::vector<u32> last(NP, 0);
    std::vector<uint16_t> cnt(NP, 0);
    auto act = mkPolicy(pr[sched[0]].name, C);
    size_t miss = 0;
    if (perWindow) perWindow->assign(T, 0);
    for (size_t i = 0; i < T * W; i++) {
        size_t w = i / W;
        if (i > 0 && i % W == 0 && sched[w] != sched[w - 1]) {
            auto pg = act->resident();
            std::sort(pg.begin(), pg.end(), [&](u32 a, u32 b) { return last[a] < last[b]; });
            std::vector<uint16_t> cv;
            cv.reserve(pg.size());
            for (u32 q : pg) cv.push_back(cnt[q]);
            auto next = mkPolicy(pr[sched[w]].name, C);
            next->load(pg, cv);
            act = std::move(next);
        }
        u32 p = tr[i];
        last[p] = (u32)(i + 1);
        if (cnt[p] < 65535) cnt[p]++;
        if (!act->access(p)) {
            miss++;
            if (perWindow) (*perWindow)[w]++;
        }
    }
    return miss;
}

int main(int argc, char** argv) {
    NP = 1 << 16;
    std::printf("=================================================================\n");
    std::printf("Independent-replay oracle: two-sided non-additivity checks\n");
    std::printf("=================================================================\n");

    // (1) C=2, two segments. Each policy replays the complete trace continuously,
    //     so its second-segment miss count includes its first-segment warm state.
    //     The independent-replay DP costs 6; state-carrying MRU -> LRU costs 5.
    {
        int C = 2;
        std::vector<u32> r1 = {1, 2, 3, 4};
        std::vector<u32> r2 = {1, 4, 5, 4, 5};
        std::vector<u32> trace = r1;
        trace.insert(trace.end(), r2.begin(), r2.end());
        std::vector<PolicyRun> replay(2);
        replay[0].name = "MRU";
        replay[0].winMiss = fullReplaySegmentMisses("MRU", C, trace, {r1.size(), trace.size()});
        replay[1].name = "LRU";
        replay[1].winMiss = fullReplaySegmentMisses("LRU", C, trace, {r1.size(), trace.size()});
        DPOracle dp = solveDPOracle(replay, 0.0, r1.size(), 2);
        const size_t ind = dp.totalMiss;
        check("C=2 independent policy replays retain full-trace state",
              replay[0].winMiss == std::vector<size_t>({4, 3}) &&
                  replay[1].winMiss == std::vector<size_t>({4, 2}),
              "MRU=" + std::to_string(replay[0].winMiss[0]) + "," +
                  std::to_string(replay[0].winMiss[1]) + " LRU=" +
                  std::to_string(replay[1].winMiss[0]) + "," +
                  std::to_string(replay[1].winMiss[1]));

        // State-carrying MRU then LRU.
        auto mru = mkPolicy("MRU", C);
        size_t scFirst = 0, scSecond = 0;
        std::vector<u32> last(NP, 0);
        std::vector<uint16_t> cnt(NP, 0);
        auto feed = [&](const std::vector<u32>& r, size_t base) {
            for (size_t i = 0; i < r.size(); i++) {
                last[r[i]] = (u32)(base + i + 1);
                if (cnt[r[i]] < 65535) cnt[r[i]]++;
                if (!mru->access(r[i])) scFirst++;
            }
        };
        feed(r1, 0);
        auto pg = mru->resident();
        std::sort(pg.begin(), pg.end(), [&](u32 a, u32 b) { return last[a] < last[b]; });
        std::vector<uint16_t> cv;
        for (u32 q : pg) cv.push_back(cnt[q]);
        auto lru = mkPolicy("LRU", C);
        lru->load(pg, cv);
        for (size_t i = 0; i < r2.size(); i++) {
            last[r2[i]] = (u32)(r1.size() + i + 1);
            if (!lru->access(r2[i])) scSecond++;
        }
        const size_t sc = scFirst + scSecond;
        check("C=2 full-trace warm-state counterexample: independent DP (6), state-carrying MRU->LRU (5)",
              scFirst == 4 && scSecond == 1 && sc == 5 && ind == 6,
              "state segments=" + std::to_string(scFirst) + "," +
                  std::to_string(scSecond) + " total=" + std::to_string(sc) +
                  " independent=" + std::to_string(ind));
        std::printf("  INFO  C=2: independent full-trace replay=%zu, state-carrying MRU->LRU=%zu\n",
                    ind, sc);

        if (argc > 1) {
            std::ofstream out(argv[1]);
            if (!out) {
                std::fprintf(stderr, "cannot write counterexample results to %s\n", argv[1]);
                return 2;
            }
            out << "example,capacity,windows,window_length,switch_cost,independent_replay_misses,state_carrying_misses,state_carrying_schedule\n";
            out << "c2_full_trace_warm_state,2,2,,0," << ind << ',' << sc << ",MRU->LRU\n";
        }
    }

    // (2) C=4, four equal windows of W=10. The DP(c=0) schedule is LRU,MRU,MRU,MRU
    //     (27 misses), but executing that same schedule state-carrying takes 20 misses.
    {
        int C = 4;
        size_t W = 10;
        std::vector<u32> tr = {4, 8, 4, 9, 9, 3, 1, 3, 10, 9,
                               10, 6, 2, 7, 6, 9, 1, 5, 3, 6,
                               4, 2, 5, 5, 0, 7, 9, 7, 2, 3,
                               4, 6, 1, 1, 1, 7, 0, 5, 9, 1};
        auto pr = makeRuns({"LRU", "MRU", "S3-FIFO", "ARC"}, C, tr, W);
        auto dp = solveDPOracle(pr, 0.0, W, 4);
        size_t sc = runSchedule(pr, dp.chosen, C, tr, W);
        check("C=4 equal-window: state-carrying (20) < independent DP (27)",
              dp.totalMiss == 27 && sc == 20,
              "ind=" + std::to_string(dp.totalMiss) + " state=" + std::to_string(sc));
        std::printf("  INFO  C=4: independent=%zu, state-carrying DP schedule=%zu (diff %+zd)\n",
                    dp.totalMiss, sc, (ssize_t)sc - (ssize_t)dp.totalMiss);
    }

    // (3) C=6, four equal windows of W=20. The DP(c=0) schedule is LRU,MRU,MRU,MRU
    //     (39 misses), but executing it state-carrying takes 63 misses (+24).
    {
        int C = 6;
        size_t W = 20;
        std::vector<u32> tr = {2, 6, 7, 18, 10, 15, 1, 1, 11, 11, 18, 13, 8, 13, 18, 12, 4, 18, 0, 12,
                               9, 10, 4, 7, 3, 14, 1, 16, 13, 18, 13, 6, 13, 3, 1, 6, 10, 11, 14, 9,
                               17, 14, 1, 17, 4, 16, 10, 9, 14, 17, 14, 6, 13, 7, 7, 9, 7, 17, 12, 8,
                               7, 5, 11, 18, 9, 18, 2, 8, 7, 18, 16, 1, 18, 7, 18, 9, 18, 9, 6, 2};
        auto pr = makeRuns({"LRU", "MRU", "S3-FIFO", "ARC"}, C, tr, W);
        auto dp0 = solveDPOracle(pr, 0.0, W, 4);
        size_t sc0 = runSchedule(pr, dp0.chosen, C, tr, W);
        check("C=6 equal-window: state-carrying (63) > independent DP (39)",
              dp0.totalMiss == 39 && sc0 == 63,
              "ind=" + std::to_string(dp0.totalMiss) + " state=" + std::to_string(sc0));
        std::printf("  INFO  C=6: independent=%zu, state-carrying DP schedule=%zu (diff %+zd)\n",
                    dp0.totalMiss, sc0, (ssize_t)sc0 - (ssize_t)dp0.totalMiss);
        if (argc > 1) {
            std::ofstream out(argv[1], std::ios::app);
            if (!out) {
                std::fprintf(stderr, "cannot append counterexample results to %s\n", argv[1]);
                return 2;
            }
            out << "c6_four_equal_windows,6,4,20,0," << dp0.totalMiss << ','
                << sc0 << ",DP-beta0\n";
        }

        auto dpC = solveDPOracle(pr, (double)C, W, 4);
        size_t scC = runSchedule(pr, dpC.chosen, C, tr, W);
        check("C=6 equal-window at c=C: no switch, state-carrying matches DP (43)",
              dpC.totalMiss == 43 && scC == 43,
              "ind=" + std::to_string(dpC.totalMiss) + " state=" + std::to_string(scC));
        if (argc > 1) {
            std::ofstream out(argv[1], std::ios::app);
            if (!out) {
                std::fprintf(stderr, "cannot append counterexample results to %s\n", argv[1]);
                return 2;
            }
            out << "c6_four_equal_windows_beta1,6,4,20,6," << dpC.totalMiss << ','
                << scC << ",DP-beta1\n";
        }
    }

    // (4) 3-phase trace (3 x 2000 refs, C=10): DP(c=0)=62 with an all-LRU schedule.
    //     Executing that schedule state-carrying also costs 62 (no gap). A deliberately
    //     bad LRU->MRU->LRU schedule costs 2,011 misses. This shows that the large gap
    //     reported earlier came from a bad schedule, not from an optimistic oracle.
    {
        int C = 10;
        size_t W = 2000;
        std::vector<u32> tr;
        for (size_t i = 0; i < W; i++) tr.push_back((u32)(i % 10));
        for (size_t i = 0; i < W; i++) tr.push_back(i < 32 ? (u32)(100 + i) : (u32)(20 + (i % 10)));
        for (size_t i = 0; i < W; i++) tr.push_back((u32)(i % 10));
        auto pr = makeRuns({"LRU", "MRU", "S3-FIFO"}, C, tr, W);
        auto dp = solveDPOracle(pr, 0.0, W, 3);
        size_t scDp = runSchedule(pr, dp.chosen, C, tr, W);
        std::vector<size_t> badSched = {0, 1, 0};  // LRU -> MRU -> LRU
        size_t bad = runSchedule(pr, badSched, C, tr, W);
        check("3-phase: DP(c=0)=62 and its state-carrying execution=62",
              dp.totalMiss == 62 && scDp == 62,
              "ind=" + std::to_string(dp.totalMiss) + " state=" + std::to_string(scDp));
        check("3-phase: fixed LRU->MRU->LRU schedule=2011 (schedule effect)",
              bad == 2011, "bad=" + std::to_string(bad));
        std::printf("  INFO  3-phase: DP=%zu, state-carrying DP=%zu, bad LRU->MRU->LRU=%zu\n",
                    dp.totalMiss, scDp, bad);
        if (argc > 1) {
            std::ofstream out(argv[1], std::ios::app);
            if (!out) {
                std::fprintf(stderr, "cannot append counterexample results to %s\n", argv[1]);
                return 2;
            }
            out << "three_phase_dp_schedule,10,3,2000,0," << dp.totalMiss << ','
                << scDp << ",DP-beta0\n";
        }
    }

    std::printf("=================================================================\n");
    std::printf("Results: %d passed, %d failed\n", g_pass, g_fail);
    return g_fail == 0 ? 0 : 1;
}
