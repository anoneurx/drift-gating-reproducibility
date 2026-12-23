// Size-aware cache simulator for the object-size study (PREREG_ADDENDUM_REALSYSTEM.md, section B).
//
// Pool size5 = {LRU, CLOCK, 2Q, S3-FIFO, SIEVE} with byte capacity. Per pair it computes:
//   static per-policy byte and object miss ratios (each policy runs the whole trace);
//   the beta=0 independent-replay oracle (per-window argmin of the objective) and its replay value;
//   live execution of that schedule with state migration at switches;
//   state-aware beam search (width --beam, beta=0) over the same pool.
// Switching: the new policy starts empty and receives the old policy's resident objects in order of last
// access (oldest first), restricted to the most-recent suffix that fits the capacity, with each object's
// access count since trace start as its frequency.
//
// Usage: bytesim --ids X.bin --sizes X.size.bin --cap-frac f --objective byte|obj --beam 4 --out row.csv
//                [--label name] [--window 50000]
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <fstream>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

using namespace std;
using u32 = uint32_t;
using u64 = uint64_t;

static vector<u32> ids, szs;
static vector<u32> idSize;    // object size, fixed at first appearance
static vector<u32> lastAcc;   // 1 + index of last access
static vector<uint16_t> cntAcc;

// Index-based doubly linked list: head = newest, tail = oldest. Copyable (indices, not pointers).
struct DLL {
    struct N { u32 id, sz, prv, nxt; uint8_t bit, freq; };
    static constexpr u32 NIL = 0xFFFFFFFFu;
    vector<N> v;
    vector<u32> freeL;
    u32 head = NIL, tail = NIL;
    u64 bytes = 0;
    size_t n = 0;
    u32 push_front(u32 id, u32 sz, uint8_t bit = 0, uint8_t freq = 0) {
        u32 i;
        if (!freeL.empty()) { i = freeL.back(); freeL.pop_back(); } else { i = (u32)v.size(); v.push_back({}); }
        v[i] = {id, sz, NIL, head, bit, freq};
        if (head != NIL) v[head].prv = i;
        head = i;
        if (tail == NIL) tail = i;
        bytes += sz; n++;
        return i;
    }
    void unlink(u32 i) {
        auto& x = v[i];
        if (x.prv != NIL) v[x.prv].nxt = x.nxt; else head = x.nxt;
        if (x.nxt != NIL) v[x.nxt].prv = x.prv; else tail = x.prv;
        bytes -= x.sz; n--;
        freeL.push_back(i);
    }
};

struct Policy {
    u64 cap;
    explicit Policy(u64 c) : cap(c) {}
    virtual ~Policy() = default;
    virtual bool access(u32 id, u32 sz) = 0;        // true = hit
    virtual void residents(vector<u32>& out) const = 0;
    virtual void insertLoaded(u32 id, u32 sz, uint16_t cnt) = 0;  // no eviction; caller respects cap
    virtual unique_ptr<Policy> clone() const = 0;
};

struct LRU : Policy {
    DLL q; unordered_map<u32, u32> m;
    using Policy::Policy;
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) { q.unlink(it->second); it->second = q.push_front(id, sz); return true; }
        if (sz > cap) return false;
        while (q.bytes + sz > cap) { u32 t = q.tail; m.erase(q.v[t].id); q.unlink(t); }
        m[id] = q.push_front(id, sz);
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t) override { m[id] = q.push_front(id, sz); }
    unique_ptr<Policy> clone() const override { return make_unique<LRU>(*this); }
};

struct CLOCK : Policy {  // FIFO with one reference bit; second chance reinserts at head
    DLL q; unordered_map<u32, u32> m;
    using Policy::Policy;
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) { q.v[it->second].bit = 1; return true; }
        if (sz > cap) return false;
        while (q.bytes + sz > cap) {
            u32 t = q.tail;
            if (q.v[t].bit) { u32 tid = q.v[t].id, tsz = q.v[t].sz; q.unlink(t); m[tid] = q.push_front(tid, tsz, 0); }
            else { m.erase(q.v[t].id); q.unlink(t); }
        }
        m[id] = q.push_front(id, sz, 0);
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t c) override { m[id] = q.push_front(id, sz, c > 1 ? 1 : 0); }
    unique_ptr<Policy> clone() const override { return make_unique<CLOCK>(*this); }
};

struct SIEVE : Policy {  // hand moves from tail toward head; objects stay in place
    DLL q; unordered_map<u32, u32> m; u32 hand = DLL::NIL;
    using Policy::Policy;
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) { q.v[it->second].bit = 1; return true; }
        if (sz > cap) return false;
        while (q.bytes + sz > cap) {
            u32 h = hand == DLL::NIL ? q.tail : hand;
            while (q.v[h].bit) { q.v[h].bit = 0; h = q.v[h].prv == DLL::NIL ? q.tail : q.v[h].prv; }
            hand = q.v[h].prv;  // NIL -> wrap to tail next time
            m.erase(q.v[h].id);
            q.unlink(h);
        }
        m[id] = q.push_front(id, sz, 0);
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t c) override { m[id] = q.push_front(id, sz, c > 1 ? 1 : 0); }
    unique_ptr<Policy> clone() const override { return make_unique<SIEVE>(*this); }
};

struct Ghost {  // FIFO of ids with a count limit
    deque<pair<u32, u64>> q; unordered_map<u32, u64> m; u64 seq = 0;
    void add(u32 id) { m[id] = ++seq; q.push_back({id, seq}); }
    bool take(u32 id) { auto it = m.find(id); if (it == m.end()) return false; m.erase(it); return true; }
    void trim(size_t lim) {
        while (m.size() > lim && !q.empty()) {
            auto [id, s] = q.front(); q.pop_front();
            auto it = m.find(id);
            if (it != m.end() && it->second == s) m.erase(it);
        }
        if (q.size() > 4 * max<size_t>(lim, 1024)) {  // drop stale entries, keep FIFO order
            deque<pair<u32, u64>> k;
            for (auto& e : q) { auto it = m.find(e.first); if (it != m.end() && it->second == e.second) k.push_back(e); }
            q.swap(k);
        }
    }
};

struct S3FIFO : Policy {  // small FIFO 10% bytes, main FIFO with reinsertion, ghost of |M| objects
    DLL S, M; unordered_map<u32, pair<uint8_t, u32>> m;  // id -> (queue 0=S 1=M, idx)
    Ghost G;
    using Policy::Policy;
    void evictM() {
        for (;;) {
            u32 t = M.tail;
            if (M.v[t].freq > 0) { auto x = M.v[t]; M.unlink(t); m[x.id] = {1, M.push_front(x.id, x.sz, 0, (uint8_t)(x.freq - 1))}; }
            else { m.erase(M.v[t].id); M.unlink(t); return; }
        }
    }
    void evict() {  // one step; caller loops until the new object fits
        if (S.n > 0 && (S.bytes >= cap / 10 || M.n == 0)) {
            u32 t = S.tail; auto x = S.v[t]; S.unlink(t);
            if (x.freq > 0) { while (M.n > 0 && M.bytes + x.sz > cap - cap / 10) evictM(); m[x.id] = {1, M.push_front(x.id, x.sz, 0, 0)}; }
            else { m.erase(x.id); G.add(x.id); G.trim(max<size_t>(1, (S.n + M.n) - (S.n + M.n) / 10)); }
            return;
        }
        evictM();
    }
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) {
            auto& nd = (it->second.first ? M : S).v[it->second.second];
            if (nd.freq < 3) nd.freq++;
            return true;
        }
        if (sz > cap) return false;
        bool g = G.take(id);
        while (S.bytes + M.bytes + sz > cap) evict();
        if (g) m[id] = {1, M.push_front(id, sz)};
        else m[id] = {0, S.push_front(id, sz)};
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t c) override {
        if (c >= 2) m[id] = {1, M.push_front(id, sz)};
        else m[id] = {0, S.push_front(id, sz)};
    }
    unique_ptr<Policy> clone() const override { return make_unique<S3FIFO>(*this); }
};

// S3-FIFO as implemented in libCacheSim S3FIFO.c (commit 9fb64ef) with object sizes, S3-FIFO-paper parameters
// (small 0.10, ghost 0.90, move-to-main-threshold 1). Selected with HAP_S3FIFO=lcs. Queue capacities and the ghost
// are in bytes; an object larger than the small queue is refused without eviction, one equal to it after eviction.
struct S3FIFOLCS : Policy {
    DLL S, M; unordered_map<u32, pair<uint8_t, u32>> m;
    DLL G; unordered_map<u32, u32> gm;
    u64 Sc, Mc, Gc; bool evicted = false;
    explicit S3FIFOLCS(u64 c) : Policy(c), Sc((u64)((double)c * 0.10)), Mc(c - Sc), Gc((u64)((double)c * 0.90)) {}
    void ghostAdd(u32 id, u32 sz) {
        if (gm.count(id) || sz > Gc) return;
        while (G.bytes + sz > Gc) { u32 t = G.tail; gm.erase(G.v[t].id); G.unlink(t); }
        gm[id] = G.push_front(id, sz);
    }
    void evictMain() {
        while (M.n > 0) {
            u32 t = M.tail; auto x = M.v[t]; M.unlink(t);
            if (x.freq >= 1) m[x.id] = {1, M.push_front(x.id, x.sz, 0, (uint8_t)(x.freq - 1))};
            else { m.erase(x.id); return; }
        }
    }
    void evictSmall() {
        while (S.n > 0) {
            u32 t = S.tail; auto x = S.v[t]; S.unlink(t);
            if (x.freq >= 1) m[x.id] = {1, M.push_front(x.id, x.sz, 0, 0)};
            else { m.erase(x.id); ghostAdd(x.id, x.sz); return; }
        }
    }
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) {
            auto& nd = (it->second.first ? M : S).v[it->second.second];
            if (nd.freq < 3) nd.freq++;  // only min(freq, 3) is ever used
            return true;
        }
        bool g = false;
        auto gi = gm.find(id);
        if (gi != gm.end()) { G.unlink(gi->second); gm.erase(gi); g = true; }
        if (sz > Sc || sz > cap) return false;
        while (S.bytes + M.bytes + sz > cap) {
            evicted = true;
            if (M.bytes > Mc || S.bytes == 0) evictMain(); else evictSmall();
        }
        if (g) { m[id] = {1, M.push_front(id, sz)}; return false; }
        if (sz >= Sc) return false;
        if (!evicted && S.bytes >= Sc) m[id] = {1, M.push_front(id, sz)};
        else m[id] = {0, S.push_front(id, sz)};
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t c) override {  // same migration rule as S3FIFO above
        if (c >= 2) m[id] = {1, M.push_front(id, sz)};
        else m[id] = {0, S.push_front(id, sz)};
    }
    unique_ptr<Policy> clone() const override { return make_unique<S3FIFOLCS>(*this); }
};

static const bool g_lcs = [] { const char* e = getenv("HAP_S3FIFO"); return e && string(e) == "lcs"; }();

struct TwoQ : Policy {  // A1in FIFO 25% bytes, A1out ghost (50% of |Am|), Am LRU
    DLL A1, Am; unordered_map<u32, pair<uint8_t, u32>> m; Ghost G;
    using Policy::Policy;
    void evict() {
        if (A1.n > 0 && (A1.bytes > cap / 4 || Am.n == 0)) {
            u32 t = A1.tail; u32 id = A1.v[t].id; A1.unlink(t); m.erase(id);
            G.add(id); G.trim(max<size_t>(1, (A1.n + Am.n + 1) / 2));
        } else { u32 t = Am.tail; m.erase(Am.v[t].id); Am.unlink(t); }
    }
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) {
            if (it->second.first == 1) { Am.unlink(it->second.second); it->second.second = Am.push_front(id, sz); }
            return true;
        }
        if (sz > cap) return false;
        bool g = G.take(id);
        while (A1.bytes + Am.bytes + sz > cap) evict();
        if (g) m[id] = {1, Am.push_front(id, sz)};
        else m[id] = {0, A1.push_front(id, sz)};
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t c) override {
        if (c >= 2) m[id] = {1, Am.push_front(id, sz)};
        else m[id] = {0, A1.push_front(id, sz)};
    }
    unique_ptr<Policy> clone() const override { return make_unique<TwoQ>(*this); }
};

// 2Q as implemented in libCacheSim TwoQ.c (commit 9fb64ef) with object sizes: Ain 25%, ghost Aout 50%, Am 75% of the
// capacity, all in bytes. Selected with HAP_S3FIFO=lcs (the size-aware pool then matches libCacheSim throughout).
struct TwoQLCS : Policy {
    DLL A1, Am, G; unordered_map<u32, pair<uint8_t, u32>> m; unordered_map<u32, u32> gm;
    u64 Ac, Gc, Mc;
    explicit TwoQLCS(u64 c) : Policy(c), Ac((u64)((double)c * 0.25)), Gc((u64)((double)c * 0.5)), Mc(c - Ac) {}
    void dropAm() { u32 t = Am.tail; m.erase(Am.v[t].id); Am.unlink(t); }
    void evict() {
        if (Am.bytes > 0 && A1.bytes <= Ac) { dropAm(); return; }
        u32 t = A1.tail; auto x = A1.v[t]; A1.unlink(t); m.erase(x.id);
        if (gm.count(x.id) || x.sz > Gc) return;
        while (G.bytes + x.sz > Gc) { u32 g = G.tail; gm.erase(G.v[g].id); G.unlink(g); }
        gm[x.id] = G.push_front(x.id, x.sz);
    }
    bool access(u32 id, u32 sz) override {
        auto it = m.find(id);
        if (it != m.end()) {
            if (it->second.first == 1) { Am.unlink(it->second.second); it->second.second = Am.push_front(id, sz); }
            return true;
        }
        bool g = false;
        auto gi = gm.find(id);
        if (gi != gm.end()) { G.unlink(gi->second); gm.erase(gi); g = true; }
        if (sz > Ac || sz > cap) return false;
        while (A1.bytes + Am.bytes + sz > cap) evict();
        if (g) {
            if (sz > Mc) return false;
            while (Am.bytes + sz > Mc) dropAm();
            m[id] = {1, Am.push_front(id, sz)};
        } else m[id] = {0, A1.push_front(id, sz)};
        return false;
    }
    void residents(vector<u32>& o) const override { for (auto& kv : m) o.push_back(kv.first); }
    void insertLoaded(u32 id, u32 sz, uint16_t c) override {  // same migration rule as TwoQ above
        if (c >= 2) m[id] = {1, Am.push_front(id, sz)};
        else m[id] = {0, A1.push_front(id, sz)};
    }
    unique_ptr<Policy> clone() const override { return make_unique<TwoQLCS>(*this); }
};

static const vector<string> POOL = {"LRU", "CLOCK", "2Q", "S3-FIFO", "SIEVE"};

static unique_ptr<Policy> mk(const string& n, u64 cap) {
    if (n == "LRU") return make_unique<LRU>(cap);
    if (n == "CLOCK") return make_unique<CLOCK>(cap);
    if (n == "2Q") { if (g_lcs) return make_unique<TwoQLCS>(cap); return make_unique<TwoQ>(cap); }
    if (n == "S3-FIFO") { if (g_lcs) return make_unique<S3FIFOLCS>(cap); return make_unique<S3FIFO>(cap); }
    if (n == "SIEVE") return make_unique<SIEVE>(cap);
    fprintf(stderr, "unknown policy %s\n", n.c_str()); exit(2);
}

struct WinStat { u64 bm = 0, om = 0; };

// Simulate [b,e); updates lastAcc/cntAcc only if track (global tracking is done once per window by caller).
static WinStat run(Policy& p, size_t b, size_t e) {
    WinStat s;
    for (size_t i = b; i < e; i++) if (!p.access(ids[i], szs[i])) { s.bm += szs[i]; s.om++; }
    return s;
}

static void track(size_t b, size_t e) {
    for (size_t i = b; i < e; i++) { lastAcc[ids[i]] = (u32)(i + 1); if (cntAcc[ids[i]] < 65535) cntAcc[ids[i]]++; }
}

static unique_ptr<Policy> migrate(const Policy& old, const string& to, u64 cap) {
    vector<u32> r;
    old.residents(r);
    sort(r.begin(), r.end(), [](u32 a, u32 b) { return lastAcc[a] < lastAcc[b]; });
    // most-recent suffix that fits
    u64 tot = 0; size_t st = r.size();
    while (st > 0) {
        u32 s = idSize.at(r[st - 1]);
        if (tot + s > cap) break;
        tot += s; st--;
    }
    auto p = mk(to, cap);
    for (size_t i = st; i < r.size(); i++) p->insertLoaded(r[i], idSize.at(r[i]), cntAcc[r[i]]);
    return p;
}


struct Node { unique_ptr<Policy> p; size_t pol; u64 obj; u64 other; vector<uint8_t> sched; };

int main(int argc, char** argv) {
    string idsP, szP, out, label = "trace", objective = "byte";
    double capFrac = 0.05; size_t window = 50000, beamW = 4;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        auto nx = [&]() { if (i + 1 >= argc) { fprintf(stderr, "missing value\n"); exit(2); } return string(argv[++i]); };
        if (a == "--ids") idsP = nx(); else if (a == "--sizes") szP = nx(); else if (a == "--out") out = nx();
        else if (a == "--label") label = nx(); else if (a == "--objective") objective = nx();
        else if (a == "--cap-frac") capFrac = stod(nx()); else if (a == "--window") window = stoul(nx());
        else if (a == "--beam") beamW = stoul(nx());
        else { fprintf(stderr, "unknown arg %s\n", a.c_str()); return 2; }
    }
    auto load = [](const string& f, vector<u32>& v) {
        ifstream in(f, ios::binary); if (!in) { fprintf(stderr, "cannot open %s\n", f.c_str()); exit(2); }
        in.seekg(0, ios::end); size_t n = (size_t)in.tellg() / 4; in.seekg(0); v.resize(n);
        in.read((char*)v.data(), (streamsize)(n * 4));
    };
    load(idsP, ids); load(szP, szs);
    if (ids.size() != szs.size()) { fprintf(stderr, "length mismatch\n"); return 2; }
    const bool byteObj = objective == "byte";
    u32 NP = 0; for (u32 x : ids) NP = max(NP, x + 1);
    idSize.assign(NP, 0);
    u64 byteWss = 0;
    for (size_t i = 0; i < ids.size(); i++) if (!idSize[ids[i]]) { idSize[ids[i]] = max<u32>(1, szs[i]); byteWss += idSize[ids[i]]; }
    for (size_t i = 0; i < ids.size(); i++) szs[i] = idSize[ids[i]];
    const u64 cap = max<u64>(1, (u64)llround(capFrac * (double)byteWss));
    const size_t warm = min<size_t>(100000, ids.size() / 10);
    const size_t nWin = (ids.size() - warm) / window;
    const size_t end = warm + nWin * window;
    u64 evalBytes = 0; for (size_t i = warm; i < end; i++) evalBytes += szs[i];
    const double evalObjs = (double)(end - warm);
    auto obj = [&](const WinStat& w) { return byteObj ? w.bm : w.om; };
    auto oth = [&](const WinStat& w) { return byteObj ? w.om : w.bm; };
    const double denO = byteObj ? (double)evalBytes : evalObjs, denX = byteObj ? evalObjs : (double)evalBytes;
    const size_t P = POOL.size();

    // 1. static runs: per-window misses per policy
    vector<vector<WinStat>> st(P, vector<WinStat>(nWin));
    vector<u64> stB(P, 0), stO(P, 0);
    for (size_t p = 0; p < P; p++) {
        auto pol = mk(POOL[p], cap);
        run(*pol, 0, warm);
        for (size_t w = 0; w < nWin; w++) { st[p][w] = run(*pol, warm + w * window, warm + (w + 1) * window); stB[p] += st[p][w].bm; stO[p] += st[p][w].om; }
    }
    // 2. beta=0 replay oracle
    vector<uint8_t> sched(nWin);
    u64 rep = 0;
    for (size_t w = 0; w < nWin; w++) {
        size_t b = 0;
        for (size_t p = 1; p < P; p++) if (obj(st[p][w]) < obj(st[b][w])) b = p;
        sched[w] = (uint8_t)b; rep += obj(st[b][w]);
    }
    size_t switches = 0; for (size_t w = 1; w < nWin; w++) switches += sched[w] != sched[w - 1];
    // 3. live execution of the replay schedule (state carried, migrated at switches)
    lastAcc.assign(NP, 0); cntAcc.assign(NP, 0);
    u64 liveO = 0, liveX = 0;
    {
        auto pol = mk(POOL[sched[0]], cap);
        run(*pol, 0, warm); track(0, warm);
        for (size_t w = 0; w < nWin; w++) {
            size_t b = warm + w * window;
            if (w > 0 && sched[w] != sched[w - 1]) pol = migrate(*pol, POOL[sched[w]], cap);
            WinStat s = run(*pol, b, b + window); track(b, b + window);
            liveO += obj(s); liveX += oth(s);
        }
    }
    // 4. state-aware beam (beta=0)
    lastAcc.assign(NP, 0); cntAcc.assign(NP, 0);
    vector<Node> beam;
    auto keep = [&](vector<Node>& v) {
        sort(v.begin(), v.end(), [](const Node& a, const Node& b) { return a.obj < b.obj; });
        if (v.size() > beamW) v.resize(beamW);
    };
    for (size_t p = 0; p < P; p++) {
        auto pol = mk(POOL[p], cap); run(*pol, 0, warm);
        WinStat s = run(*pol, warm, warm + window);
        beam.push_back({move(pol), p, obj(s), oth(s), {(uint8_t)p}});
    }
    keep(beam);
    track(0, warm + window);
    for (size_t w = 1; w < nWin; w++) {
        size_t b = warm + w * window;
        vector<Node> nxt;
        for (auto& nd : beam) {
            for (size_t p = 0; p < P; p++) {
                auto pol = p == nd.pol ? nd.p->clone() : migrate(*nd.p, POOL[p], cap);
                WinStat s = run(*pol, b, b + window);
                auto sc = nd.sched; sc.push_back((uint8_t)p);
                nxt.push_back({move(pol), p, nd.obj + obj(s), nd.other + oth(s), move(sc)});
            }
        }
        keep(nxt);
        beam = move(nxt);
        track(b, b + window);
    }
    size_t bestS = 0; for (size_t p = 1; p < P; p++) if ((byteObj ? stB[p] : stO[p]) < (byteObj ? stB[bestS] : stO[bestS])) bestS = p;
    size_t bestB = 0, bestOb = 0; for (size_t p = 1; p < P; p++) { if (stB[p] < stB[bestB]) bestB = p; if (stO[p] < stO[bestOb]) bestOb = p; }
    size_t beamSw = 0; for (size_t w = 1; w < nWin; w++) beamSw += beam[0].sched[w] != beam[0].sched[w - 1];

    FILE* f = fopen(out.c_str(), "w");
    if (!f) { fprintf(stderr, "cannot write %s\n", out.c_str()); return 2; }
    fprintf(f, "trace,cap_frac,cap_bytes,byte_wss,n_win,objective");
    for (auto& n : POOL) fprintf(f, ",bmr_%s,omr_%s", n.c_str(), n.c_str());
    fprintf(f, ",best_static,best_static_by_bmr,best_static_by_omr,static_best,replay,live,live_other,replay_switches,beam,beam_other,beam_switches\n");
    fprintf(f, "%s,%.2f,%llu,%llu,%zu,%s", label.c_str(), capFrac, (unsigned long long)cap, (unsigned long long)byteWss, nWin, objective.c_str());
    for (size_t p = 0; p < P; p++) fprintf(f, ",%.6f,%.6f", stB[p] / (double)evalBytes, stO[p] / evalObjs);
    fprintf(f, ",%s,%s,%s,%.6f,%.6f,%.6f,%.6f,%zu,%.6f,%.6f,%zu\n", POOL[bestS].c_str(), POOL[bestB].c_str(), POOL[bestOb].c_str(),
            (byteObj ? stB[bestS] : stO[bestS]) / denO, rep / denO, liveO / denO, liveX / denX, switches,
            beam[0].obj / denO, beam[0].other / denX, beamSw);
    fclose(f);
    return 0;
}
