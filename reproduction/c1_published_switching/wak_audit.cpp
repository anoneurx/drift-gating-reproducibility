// C1: HAP audit of WAKMan's replay-based switching rule (PREREG_C1_PUBLISHED_SWITCHING.md).
// Reuses the validated policies and HAP helpers of src/pathA_sim.cpp unchanged:
// that file is included with its main() renamed.
#define main pathA_sim_main_unused
#include "../../src/pathA_sim.cpp"
#undef main

struct Replay { vector<size_t> winMiss; size_t total = 0; size_t preMiss = 0; };

// Full continuous replay of one policy (P1 model). preMiss counts misses in [preBegin, warm).
static Replay fullReplay(const string& name, const vector<u32>& refs, size_t warm,
                         size_t window, size_t nWin, int C, size_t preBegin) {
    Replay r; r.winMiss.assign(nWin, 0);
    auto p = mkPolicy(name, C);
    size_t evalEnd = warm + nWin * window;
    for (size_t i = 0; i < evalEnd; i++) {
        bool hit = p->access(refs[i]);
        if (hit) continue;
        if (i >= warm) { r.winMiss[(i - warm) / window]++; r.total++; }
        else if (i >= preBegin) r.preMiss++;
    }
    return r;
}

static size_t coldHits(const string& name, const vector<u32>& refs, size_t b, size_t e, int C) {
    auto p = mkPolicy(name, C);
    size_t h = 0;
    for (size_t i = b; i < e; i++) if (p->access(refs[i])) h++;
    return h;
}

// Live execution: LRU from reference 0, schedule[w] governs window w, migration as in HAP P2.
static LiveScheduleResult liveFromLRU(const vector<string>& names, const vector<size_t>& sched,
                                      const vector<u32>& refs, size_t warm, size_t window,
                                      size_t nWin, int C) {
    LiveScheduleResult res; res.winMiss.assign(nWin, 0); res.didSwitch.assign(nWin, 0);
    vector<u32> last(NP, 0); vector<uint16_t> cnt(NP, g_migCountInit);
    size_t cur = 0;  // names[0] == "LRU"
    auto pol = mkPolicy(names[cur], C);
    for (size_t i = 0; i < warm; i++) {
        pol->access(refs[i]);
        last[refs[i]] = (u32)min<u64>(i + 1, 0xFFFFFFFFu);
        if (cnt[refs[i]] < 65535) cnt[refs[i]]++;
    }
    for (size_t w = 0; w < nWin; w++) {
        if (sched[w] != cur) {
            vector<u32> pages = pol->resident();
            sort(pages.begin(), pages.end(), [&](u32 a, u32 b) { return last[a] < last[b]; });
            vector<uint16_t> counts; counts.reserve(pages.size());
            for (u32 p : pages) counts.push_back(cnt[p]);
            auto np = mkPolicy(names[sched[w]], C);
            np->load(pages, counts);
            pol = std::move(np); cur = sched[w];
            res.switches++; res.didSwitch[w] = 1;
        }
        for (size_t i = warm + w * window; i < warm + (w + 1) * window; i++) {
            if (!pol->access(refs[i])) { res.totalMiss++; res.winMiss[w]++; }
            last[refs[i]] = (u32)min<u64>(i + 1, 0xFFFFFFFFu);
            if (cnt[refs[i]] < 65535) cnt[refs[i]]++;
        }
    }
    return res;
}

int main(int argc, char** argv) {
    string trace, label; int C = 0; size_t window = 50000; bool light = false; size_t beamW = 4;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        if (a == "--trace") trace = argv[++i];
        else if (a == "--label") label = argv[++i];
        else if (a == "--C") C = stoi(argv[++i]);
        else if (a == "--window") window = stoull(argv[++i]);
        else if (a == "--light") light = true;
        else if (a == "--beam") beamW = stoull(argv[++i]);
    }
    vector<u32> refs;
    { ifstream in(trace, ios::binary); if (!in) { fprintf(stderr, "cannot open\n"); return 1; }
      in.seekg(0, ios::end); size_t bytes = in.tellg(); in.seekg(0, ios::beg);
      refs.resize(bytes / sizeof(u32)); in.read((char*)refs.data(), refs.size() * sizeof(u32)); }
    u32 maxPage = *max_element(refs.begin(), refs.end());
    NP = (int)min<u64>((u64)maxPage + 1, 1ULL << 28);
    size_t warm = min<size_t>(100000, refs.size() / 10);
    size_t nWin = (refs.size() - warm) / window;
    if (nWin == 0) { fprintf(stderr, "too short\n"); return 1; }
    double evalRefs = (double)(nWin * window);
    const vector<string> names = {"LRU", "S3-FIFO"};
    size_t preBegin = warm - min(window, warm);

    Replay rep[2];
    for (int p = 0; p < 2; p++) rep[p] = fullReplay(names[p], refs, warm, window, nWin, C, preBegin);

    // Primary estimator: cold shadows over the preceding interval.
    vector<size_t> schedCold(nWin), schedWarm(nWin);
    for (size_t j = 0; j < nWin; j++) {
        size_t d = warm + j * window, b = d - min(window, d);
        size_t hL = coldHits("LRU", refs, b, d, C), hS = coldHits("S3-FIFO", refs, b, d, C);
        schedCold[j] = (hS > hL) ? 1 : 0;
        // E1 warm shadows: misses of the continuous replay in the preceding interval.
        size_t mL = j == 0 ? rep[0].preMiss : rep[0].winMiss[j - 1];
        size_t mS = j == 0 ? rep[1].preMiss : rep[1].winMiss[j - 1];
        schedWarm[j] = (mS < mL) ? 1 : 0;  // higher hit rate == fewer misses on same interval
    }
    auto liveC = liveFromLRU(names, schedCold, refs, warm, window, nWin, C);
    auto liveW = liveFromLRU(names, schedWarm, refs, warm, window, nWin, C);
    auto replayVal = [&](const vector<size_t>& s) {
        size_t m = 0; for (size_t w = 0; w < nWin; w++) m += rep[s[w]].winMiss[w]; return m / evalRefs; };
    size_t nS3c = 0; for (auto s : schedCold) nS3c += s;

    double p1 = NAN, p6 = NAN, p6raw = NAN; size_t p6sw = 0;
    double mrL = rep[0].total / evalRefs, mrS = rep[1].total / evalRefs, best = min(mrL, mrS);
    if (!light) {
        vector<PolicyRun> runs(2);
        for (int p = 0; p < 2; p++) { runs[p].name = names[p]; runs[p].winMiss = rep[p].winMiss;
            runs[p].totalMiss = rep[p].total; runs[p].missRatio = rep[p].total / evalRefs; }
        DPOracle dp = solveDPOracle(runs, 0.0, window, nWin);
        p1 = best - dp.objectiveRatio;
        StateAwareResult beam = runStateAwareBeam(names, refs, warm, window, nWin, C, 0.0, beamW);
        p6raw = best - beam.objectiveRatio;
        p6 = max(0.0, p6raw);  // no-switch fallback (Table 1)
        p6sw = beam.switches;
    }
    printf("%s,%d,%zu,%zu,%.9f,%.9f,%.9f,%.9f,%zu,%zu,%.9f,%.9f,%zu,%.9f,%.9f,%.9f,%zu\n",
           label.c_str(), C, window, nWin, mrL, mrS,
           liveC.totalMiss / evalRefs, replayVal(schedCold), liveC.switches, nS3c,
           liveW.totalMiss / evalRefs, replayVal(schedWarm), liveW.switches,
           p1, p6, p6raw, p6sw);
    return 0;
}
