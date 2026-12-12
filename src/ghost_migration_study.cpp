// C3 (exploratory): how much of the P2 live-vs-replay gap does ghost/history-
// preserving migration recover?
//
// Reuses every policy and the DP/live code of pathA_sim.cpp unchanged (the file
// is included with its main() renamed).  For one trace-capacity pair and pool,
// it computes the beta = 0 independent-replay DP schedule exactly as
// `pathA_sim --mode stateaware` does (same pool order, same solveDPOracle), and
// executes that schedule in one state-carrying cache under three migrations:
//
//   lossy   : the paper's switchTo()/load() path (resident IDs + coarse counts);
//             must reproduce independent_live_miss_ratio of the held-out study.
//   native  : lossy, plus the outgoing policy's own ghost lists (ARC/CAR B1,B2;
//             S3-FIFO ghost; 2Q A1out) loaded into the incoming policy's ghost
//             structure, plus ARC<->CAR adaptation target p.  LRU and SIEVE
//             have no ghost structure, so nothing is carried to or from them.
//   history : lossy, plus a cache-level history ghost: the (up to) C most
//             recently accessed non-resident pages, loaded into the incoming
//             policy's ghost structure (pages accessed >= 2 times go to B2 for
//             ARC/CAR), plus ARC<->CAR p.  Works from any outgoing policy.
//
// Build: g++ -O2 -std=c++17 -o src/ghost_migration_study src/ghost_migration_study.cpp
#define main pathA_sim_main
#include "pathA_sim.cpp"
#undef main

namespace ghostmig {

struct Ghost { u32 page; int cls; };  // cls 1 = seen once (B1), 2 = frequent (B2)

static bool isARC(Policy* p) { return dynamic_cast<ARC*>(p) != nullptr; }
static bool isCAR(Policy* p) { return dynamic_cast<CAR*>(p) != nullptr; }

// Ghost entries of the outgoing policy, oldest first.
static vector<Ghost> nativeGhosts(Policy* pol) {
    vector<Ghost> g;
    auto take = [&](const list<u32>& L, int cls) {
        for (auto it = L.rbegin(); it != L.rend(); ++it) g.push_back({*it, cls});
    };
    if (auto a = dynamic_cast<ARC*>(pol)) { take(a->s.L[2], 1); take(a->s.L[3], 2); }
    else if (auto c = dynamic_cast<CAR*>(pol)) { take(c->s.L[2], 1); take(c->s.L[3], 2); }
    else if (auto s = dynamic_cast<S3FIFO*>(pol)) { take(s->s.L[2], 1); }
    else if (auto q = dynamic_cast<TwoQ*>(pol)) { take(q->s.L[2], 1); }
    return g;  // LRU, SIEVE: none
}

static double adaptP(Policy* pol, bool& has) {
    has = true;
    if (auto a = dynamic_cast<ARC*>(pol)) return a->p;
    if (auto c = dynamic_cast<CAR*>(pol)) return c->p;
    has = false;
    return 0.0;
}

// Cache-level history: up to G most recently accessed pages that are not
// resident after migration, oldest first.  cnt[] starts at g_migCountInit and is
// incremented per access, so cnt >= 2 + g_migCountInit means accessed at least twice.
static vector<Ghost> historyGhosts(const vector<u32>& last, const vector<uint16_t>& cnt,
                                   const vector<char>& resident, size_t G) {
    vector<pair<u32, u32>> cand;  // (last, page)
    for (size_t p = 0; p < last.size(); p++)
        if (last[p] && !resident[p]) cand.push_back({last[p], (u32)p});
    if (cand.size() > G) {
        nth_element(cand.begin(), cand.begin() + (cand.size() - G), cand.end());
        cand.erase(cand.begin(), cand.begin() + (cand.size() - G));
    }
    sort(cand.begin(), cand.end());
    vector<Ghost> g;
    g.reserve(cand.size());
    for (auto& c : cand) g.push_back({c.second, cnt[c.second] >= 2 + g_migCountInit ? 2 : 1});
    return g;
}

// Insert ghosts (oldest first) into the incoming policy, keeping its own
// size invariants and preferring the most recent entries.
static size_t installGhosts(Policy* pol, const vector<Ghost>& g) {
    auto pickNewest = [&](int clsWanted, size_t cap, LS& s) {
        vector<u32> chosen;
        for (auto it = g.rbegin(); it != g.rend() && chosen.size() < cap; ++it) {
            if (clsWanted && it->cls != clsWanted) continue;
            if (s.loc[it->page] != -1) continue;
            chosen.push_back(it->page);
        }
        return chosen;  // newest first
    };
    auto pushOldestFirst = [](LS& s, int l, vector<u32>& newestFirst) {
        for (auto it = newestFirst.rbegin(); it != newestFirst.rend(); ++it) s.pf(l, *it);
        return newestFirst.size();
    };
    size_t n = 0;
    if (auto a = dynamic_cast<ARC*>(pol)) {
        size_t C = a->C;
        size_t t1 = a->s.sz(0), t2 = a->s.sz(1);
        size_t capB1 = C > t1 ? C - t1 : 0;
        auto b1 = pickNewest(1, capB1, a->s);
        n += pushOldestFirst(a->s, 2, b1);
        size_t used = t1 + t2 + a->s.sz(2);
        size_t capB2 = 2 * C > used ? 2 * C - used : 0;
        auto b2 = pickNewest(2, capB2, a->s);
        n += pushOldestFirst(a->s, 3, b2);
    } else if (auto c = dynamic_cast<CAR*>(pol)) {
        size_t C = c->C;
        auto b2 = pickNewest(2, C, c->s);
        size_t capB1 = C - b2.size();
        auto b1 = pickNewest(1, capB1, c->s);
        n += pushOldestFirst(c->s, 2, b1);
        n += pushOldestFirst(c->s, 3, b2);
    } else if (auto s = dynamic_cast<S3FIFO*>(pol)) {
        auto gh = pickNewest(0, (size_t)max(1, s->M), s->s);
        n += pushOldestFirst(s->s, 2, gh);
    } else if (auto q = dynamic_cast<TwoQ*>(pol)) {
        auto gh = pickNewest(0, (size_t)q->kout, q->s);
        n += pushOldestFirst(q->s, 2, gh);
    }
    return n;
}

static void setP(Policy* pol, double p) {
    if (auto a = dynamic_cast<ARC*>(pol)) a->p = min<double>(a->C, max(0.0, p));
    else if (auto c = dynamic_cast<CAR*>(pol)) c->p = min<double>(c->C, max(0.0, p));
}

struct Res { size_t miss = 0, switches = 0, ghostsInstalled = 0; };

// variant: 0 lossy, 1 native, 2 history
static Res execute(int variant, const vector<string>& names, const vector<size_t>& sched,
                   const vector<u32>& refs, size_t warm, size_t window, size_t nWin, int C) {
    Res r;
    vector<u32> last(NP, 0);
    vector<uint16_t> cnt(NP, g_migCountInit);
    auto pol = mkPolicy(names[sched[0]], C);
    for (size_t i = 0; i < warm; i++) {
        pol->access(refs[i]);
        last[refs[i]] = (u32)min<u64>(i + 1, 0xFFFFFFFFu);
        if (cnt[refs[i]] < 65535) cnt[refs[i]]++;
    }
    vector<char> resMask;
    for (size_t w = 0; w < nWin; w++) {
        if (w > 0 && sched[w] != sched[w - 1]) {
            vector<u32> pages = pol->resident();
            sort(pages.begin(), pages.end(), [&](u32 a, u32 b) { return last[a] < last[b]; });
            vector<uint16_t> counts;
            counts.reserve(pages.size());
            for (u32 p : pages) counts.push_back(cnt[p]);
            auto nextPol = mkPolicy(names[sched[w]], C);
            nextPol->load(pages, counts);  // identical to executeScheduleLive
            if (variant != 0) {
                bool hasP = false;
                double p = adaptP(pol.get(), hasP);
                if (hasP && (isARC(nextPol.get()) || isCAR(nextPol.get()))) setP(nextPol.get(), p);
                vector<Ghost> g;
                if (variant == 1) {
                    g = nativeGhosts(pol.get());
                } else {
                    resMask.assign(NP, 0);
                    for (u32 p2 : nextPol->resident()) resMask[p2] = 1;
                    g = historyGhosts(last, cnt, resMask, (size_t)C);
                }
                r.ghostsInstalled += installGhosts(nextPol.get(), g);
            }
            pol = std::move(nextPol);
            r.switches++;
        }
        for (size_t i = warm + w * window; i < warm + (w + 1) * window; i++) {
            if (!pol->access(refs[i])) r.miss++;
            last[refs[i]] = (u32)min<u64>(i + 1, 0xFFFFFFFFu);
            if (cnt[refs[i]] < 65535) cnt[refs[i]]++;
        }
    }
    return r;
}

}  // namespace ghostmig

int main(int argc, char** argv) {
    string tracePath, label = "trace", poolName = "modern6";
    int C = 1000, np = 1 << 20;
    size_t window = 50000;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        auto nx = [&]() { return string(argv[++i]); };
        if (a == "--trace") tracePath = nx();
        else if (a == "--label") label = nx();
        else if (a == "--C") C = stoi(nx());
        else if (a == "--np") np = stoi(nx());
        else if (a == "--window") window = (size_t)stoull(nx());
        else if (a == "--pool") poolName = nx();
        else { fprintf(stderr, "unknown arg %s\n", a.c_str()); return 2; }
    }
    NP = np;
    vector<u32> refs;
    {
        ifstream in(tracePath, ios::binary);
        if (!in) { fprintf(stderr, "cannot open %s\n", tracePath.c_str()); return 1; }
        in.seekg(0, ios::end);
        size_t bytes = (size_t)in.tellg();
        in.seekg(0, ios::beg);
        refs.resize(bytes / sizeof(u32));
        in.read((char*)refs.data(), (streamsize)(refs.size() * sizeof(u32)));
    }
    if (refs.empty()) return 1;
    u32 maxPage = *max_element(refs.begin(), refs.end());
    if ((u64)maxPage + 1 > (u64)NP) NP = (int)min<u64>((u64)maxPage + 1, 1ULL << 28);
    size_t warm = min<size_t>(100000, refs.size() / 10);
    size_t nWin = (refs.size() - warm) / window;
    if (nWin == 0) return 1;
    size_t evalRefs = nWin * window, evalEnd = warm + evalRefs;

    const vector<string>* names = nullptr;
    for (auto& p : oraclePolicyPools()) if (p.first == poolName) names = &p.second;
    if (!names) { fprintf(stderr, "unknown pool\n"); return 2; }

    vector<PolicyRun> runs;
    for (const string& nm : *names) {
        auto p = mkPolicy(nm, C);
        PolicyRun pr;
        pr.name = nm;
        pr.winMiss.assign(nWin, 0);
        for (size_t i = 0; i < evalEnd; i++)
            if (!p->access(refs[i]) && i >= warm) pr.winMiss[(i - warm) / window]++;
        for (size_t m : pr.winMiss) pr.totalMiss += m;
        pr.missRatio = (double)pr.totalMiss / (double)evalRefs;
        runs.push_back(std::move(pr));
    }
    size_t bestSel = 0;
    for (size_t i = 1; i < runs.size(); i++)
        if (runs[i].totalMiss < runs[bestSel].totalMiss ||
            (runs[i].totalMiss == runs[bestSel].totalMiss && runs[i].name < runs[bestSel].name))
            bestSel = i;
    DPOracle dp = solveDPOracle(runs, 0.0, window, nWin);

    // Reference: the paper's own live path.
    LiveScheduleResult ref = executeScheduleLive(*names, dp.chosen, refs, warm, window, nWin, C);
    ghostmig::Res v[3];
    for (int k = 0; k < 3; k++) v[k] = ghostmig::execute(k, *names, dp.chosen, refs, warm, window, nWin, C);
    if (v[0].miss != ref.totalMiss) {
        fprintf(stderr, "lossy re-implementation disagrees with executeScheduleLive\n");
        return 3;
    }
    // Which policies the schedule uses.
    string used;
    vector<char> seen(names->size(), 0);
    for (size_t c : dp.chosen) seen[c] = 1;
    for (size_t i = 0; i < names->size(); i++) if (seen[i]) { if (!used.empty()) used += '|'; used += (*names)[i]; }

    double E = (double)evalRefs;
    printf("trace,C,pool,nwin,best_static,best_static_mr,replay_mr,replay_switches,"
           "live_lossy_mr,live_native_mr,live_history_mr,native_ghosts,history_ghosts,policies_used\n");
    printf("%s,%d,%s,%zu,%s,%.9f,%.9f,%zu,%.9f,%.9f,%.9f,%zu,%zu,%s\n",
           label.c_str(), C, poolName.c_str(), nWin, runs[bestSel].name.c_str(),
           runs[bestSel].missRatio, (double)dp.totalMiss / E, dp.switches,
           v[0].miss / E, v[1].miss / E, v[2].miss / E,
           v[1].ghostsInstalled, v[2].ghostsInstalled, used.c_str());
    return 0;
}
