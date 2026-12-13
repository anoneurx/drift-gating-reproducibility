// Broadened (exploratory) HAP audit of WAKMan's replay-shadow selection rule.
// Generalizes reproduction/c1_published_switching/wak_audit.cpp to any pool and three
// shadow estimators. Reuses src/pathA_sim.cpp unchanged (main renamed).
//   cold   : each candidate replays the previous interval from an empty cache (as published)
//   warmup : as cold, but the shadow first replays a warm-up of W/4 references before it
//   warm   : misses of a continuously running copy of each candidate in the previous interval
// Selection: highest hits (fewest misses); ties go to the lowest pool index (LRU first), which
// for the two-policy pool is exactly the pre-specified C1 rule. Live execution starts with LRU
// and migrates resident pages and counts as in HAP P2.
#define main pathA_sim_main_unused
#include "../../src/pathA_sim.cpp"
#undef main

struct Replay { vector<size_t> winMiss; size_t total = 0; size_t preMiss = 0; };

static Replay fullReplay(const string& name, const vector<u32>& refs, size_t warm,
                         size_t window, size_t nWin, int C, size_t preBegin) {
    Replay r; r.winMiss.assign(nWin, 0);
    auto p = mkPolicy(name, C);
    size_t evalEnd = warm + nWin * window;
    for (size_t i = 0; i < evalEnd; i++) {
        if (p->access(refs[i])) continue;
        if (i >= warm) { r.winMiss[(i - warm) / window]++; r.total++; }
        else if (i >= preBegin) r.preMiss++;
    }
    return r;
}

// Shadow hits on [b, e) after an optional warm-up starting at w0 (w0 <= b).
static size_t shadowHits(const string& name, const vector<u32>& refs, size_t w0, size_t b,
                         size_t e, int C) {
    auto p = mkPolicy(name, C);
    size_t h = 0;
    for (size_t i = w0; i < e; i++) { bool hit = p->access(refs[i]); if (i >= b && hit) h++; }
    return h;
}

static LiveScheduleResult liveFromLRU(const vector<string>& names, const vector<size_t>& sched,
                                      const vector<u32>& refs, size_t warm, size_t window,
                                      size_t nWin, int C) {
    LiveScheduleResult res; res.winMiss.assign(nWin, 0); res.didSwitch.assign(nWin, 0);
    vector<u32> last(NP, 0); vector<uint16_t> cnt(NP, g_migCountInit);
    size_t cur = 0;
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
    string trace, label, poolArg = "LRU,S3-FIFO"; int C = 0; size_t window = 50000;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        if (a == "--trace") trace = argv[++i];
        else if (a == "--label") label = argv[++i];
        else if (a == "--C") C = stoi(argv[++i]);
        else if (a == "--window") window = stoull(argv[++i]);
        else if (a == "--pool") poolArg = argv[++i];
    }
    vector<string> names; { stringstream ss(poolArg); string t; while (getline(ss, t, ',')) names.push_back(t); }
    if (names.empty() || names[0] != "LRU") { fprintf(stderr, "pool must start with LRU\n"); return 1; }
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
    size_t P = names.size(), preBegin = warm - min(window, warm);

    vector<Replay> rep(P);
    for (size_t p = 0; p < P; p++) rep[p] = fullReplay(names[p], refs, warm, window, nWin, C, preBegin);

    const char* VAR[3] = {"cold", "warmup", "warm"};
    vector<vector<size_t>> sched(3, vector<size_t>(nWin, 0));
    for (size_t j = 0; j < nWin; j++) {
        size_t d = warm + j * window, b = d - min(window, d);
        size_t w0 = b - min(window / 4, b);
        long bestC = -1, bestU = -1; size_t argC = 0, argU = 0, argW = 0; size_t bestW = SIZE_MAX;
        for (size_t p = 0; p < P; p++) {
            long hc = (long)shadowHits(names[p], refs, b, b, d, C);
            long hu = (long)shadowHits(names[p], refs, w0, b, d, C);
            size_t mw = j == 0 ? rep[p].preMiss : rep[p].winMiss[j - 1];
            if (hc > bestC) { bestC = hc; argC = p; }
            if (hu > bestU) { bestU = hu; argU = p; }
            if (mw < bestW) { bestW = mw; argW = p; }
        }
        sched[0][j] = argC; sched[1][j] = argU; sched[2][j] = argW;
    }
    printf("%s,%d,%zu,%zu", label.c_str(), C, window, nWin);
    for (size_t p = 0; p < P; p++) printf(",%.9f", rep[p].total / evalRefs);
    for (int v = 0; v < 3; v++) {
        auto live = liveFromLRU(names, sched[v], refs, warm, window, nWin, C);
        size_t m = 0, nonLRU = 0;
        for (size_t w = 0; w < nWin; w++) { m += rep[sched[v][w]].winMiss[w]; nonLRU += sched[v][w] != 0; }
        printf(",%.9f,%.9f,%zu,%zu", live.totalMiss / evalRefs, m / evalRefs, live.switches, nonLRU);
    }
    printf("\n");
    (void)VAR;
    return 0;
}
