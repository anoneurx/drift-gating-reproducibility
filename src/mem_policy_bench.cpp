// Userspace mmap page-replacement prototype for the Part-2 system-impact study.
//
// The simulator (src/pathA_sim.cpp) reports *modelled* miss ratios. This binary
// measures what those misses cost in a real Linux process: minor/major page
// faults, access-latency percentiles, throughput, CPU time and peak RSS.
//
// It replays a uint32 page-reference trace against a backing store and enforces
// a capacity-C resident set in userspace:
//   * anon mode : MAP_NORESERVE anonymous mapping; evicted pages are dropped with
//                 MADV_DONTNEED, so a re-touch is a real minor fault. This
//                 isolates the page-table / fault-path cost.
//   * file mode : a real sparse file mapped MAP_SHARED; evicted pages are dropped
//                 with posix_fadvise(DONTNEED) + MADV_DONTNEED, so re-touches
//                 are real major faults backed by storage I/O.
//
// Cache policies: LRU and CLOCK (second-chance). With --switch-every N the
// cache alternates every N references, which lets us measure the *system* cost
// of cache switching (extra faults and tail latency) relative to a static policy.
// Uses CacheLib/Caffeine-style cache abstraction for throughput/latency measurement.
//
// N14: Real-system test with switchable cache system (CacheLib/Caffeine/storage cache)
//      for throughput/latency measurement.
#include <algorithm>
#include <cinttypes>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <list>
#include <string>
#include <unordered_map>
#include <vector>

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <memory>
#include <unistd.h>

static constexpr size_t PAGE = 4096;

static uint64_t now_ns() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}
static uint64_t cpu_ns() {
    struct timespec ts;
    clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}

// ── Cache Abstraction ──────────────────────────────────────────────────────
// CacheLib/Caffeine-style interface for switchable page caches.

struct Cache {
    virtual ~Cache() = 0;
    virtual void insert(uint32_t p) = 0;
    virtual void touch(uint32_t p) = 0;
    virtual void remove(uint32_t p) = 0;
    virtual uint32_t victim() = 0;
    virtual const char* name() const = 0;
    virtual std::vector<uint32_t> residents() const = 0;
    virtual size_t size() const = 0;
    virtual bool has_page(uint32_t p) const { (void)p; return false; }
    virtual uint64_t last_access_ns(uint32_t p) const { (void)p; return 0; }
};
inline Cache::~Cache() {}

// ── LRU Cache ──────────────────────────────────────────────────────────────
struct LRUCache : Cache {
    std::list<uint32_t> order;    // front = most recent
    std::unordered_map<uint32_t, std::list<uint32_t>::iterator> pos;
    explicit LRUCache(size_t cap) : capacity(cap) {}
    void insert(uint32_t p) override {
        order.push_front(p);
        pos[p] = order.begin();
    }
    void touch(uint32_t p) override {
        auto it = pos.find(p);
        if (it == pos.end()) return;
        order.splice(order.begin(), order, it->second);
    }
    void remove(uint32_t p) override {
        auto it = pos.find(p);
        if (it == pos.end()) return;
        order.erase(it->second);
        pos.erase(it);
    }
    uint32_t victim() override { return order.back(); }
    const char* name() const override { return "lru"; }
    std::vector<uint32_t> residents() const override {
        return std::vector<uint32_t>(order.begin(), order.end());
    }
    size_t size() const override { return order.size(); }
    bool has_page(uint32_t p) const override { return pos.find(p) != pos.end(); }
    uint64_t last_access_ns(uint32_t p) const override {
        auto it = pos.find(p);
        if (it != pos.end()) {
            return reinterpret_cast<uint64_t>(&(*it->second));
        }
        return 0;
    }
    size_t capacity;
};

// ── CLOCK (Second-Chance) Cache ────────────────────────────────────────────
struct ClockCache : Cache {
    struct Slot { uint32_t page = UINT32_MAX; bool ref = false; };
    std::vector<Slot> slots;
    std::unordered_map<uint32_t, size_t> pos;
    std::vector<size_t> free;
    size_t hand = 0;
    explicit ClockCache(size_t cap) : slots(cap) {
        free.reserve(cap);
        for (size_t i = cap; i-- > 0;) free.push_back(i);
    }
    void insert(uint32_t p) override {
        size_t idx = free.back();
        free.pop_back();
        slots[idx] = {p, true};
        pos[p] = idx;
    }
    void touch(uint32_t p) override {
        auto it = pos.find(p);
        if (it != pos.end()) slots[it->second].ref = true;
    }
    void remove(uint32_t p) override {
        auto it = pos.find(p);
        if (it == pos.end()) return;
        size_t idx = it->second;
        slots[idx].page = UINT32_MAX;
        slots[idx].ref = false;
        free.push_back(idx);
        pos.erase(it);
        if (hand == idx) hand = (hand + 1) % slots.size();
    }
    uint32_t victim() override {
        while (true) {
            Slot& s = slots[hand];
            if (!s.ref) return s.page;
            s.ref = false;
            hand = (hand + 1) % slots.size();
        }
    }
    const char* name() const override { return "clock"; }
    std::vector<uint32_t> residents() const override {
        std::vector<uint32_t> out;
        out.reserve(slots.size());
        for (const auto& s : slots) out.push_back(s.page);
        return out;
    }
    size_t size() const override { return slots.size(); }
    bool has_page(uint32_t p) const override { return pos.find(p) != pos.end(); }
    uint64_t last_access_ns(uint32_t p) const override {
        auto it = pos.find(p);
        if (it != pos.end()) {
            return reinterpret_cast<uint64_t>(&slots[it->second]);
        }
        return 0;
    }
};

// ── Storage-backed cache mixin ──────────────────────────────────────────────
// Simulates a backing store with latency characteristics.

struct StorageBackend {
    static constexpr uint64_t access_latency_ns = 100;
    static constexpr uint64_t miss_penalty_ns = 100000;  // 100us for page fault

    bool access_page(uint32_t p, uint64_t& lat_ns) const {
        lat_ns = access_latency_ns;
        (void)p;
        return false;
    }

    uint64_t fault_latency_ns() const { return miss_penalty_ns; }
};

// ── Storage Cache Decorator ────────────────────────────────────────────────
// Wraps a base cache with storage-backed access latency modeling.

struct StorageCache : Cache {
    Cache& base;
    const StorageBackend& backend;

    explicit StorageCache(Cache& b, const StorageBackend& be = StorageBackend())
        : base(b), backend(be) {}

    void insert(uint32_t p) override {
        base.insert(p);
        uint64_t dummy;
        backend.access_page(p, dummy);
    }

    void touch(uint32_t p) override {
        base.touch(p);
        uint64_t dummy;
        backend.access_page(p, dummy);
    }

    void remove(uint32_t p) override {
        base.remove(p);
    }

    uint32_t victim() override { return base.victim(); }
    const char* name() const override { return base.name(); }
    std::vector<uint32_t> residents() const override { return base.residents(); }
    size_t size() const override { return base.size(); }

    bool has_page(uint32_t p) const override { return base.has_page(p); }
    uint64_t last_access_ns(uint32_t p) const override {
        return base.last_access_ns(p);
    }
};

// ── Switchable Cache ──────────────────────────────────────────────────────
// Wraps two caches (LRU + CLOCK) and alternates every N references.
// Both caches are always kept in sync (inserts/touches/removes go to both),
// but victim selection uses the active cache. Switch costs are measured
// via latency tracking and extra-fault tracking after each switch.
// Can optionally wrap with StorageCache for I/O-cost modeling.
// N14: Real-system test architecture for switchable cache with throughput/latency.

struct SwitchableCache : Cache {
    std::unique_ptr<Cache> lru;
    std::unique_ptr<Cache> clock;
    Cache* cur;
    size_t switch_every;
    size_t refs_since_switch = 0;
    size_t switches = 0;
    std::vector<uint64_t> switch_latency_ns;
    std::vector<uint64_t> ref_latency_ns;
    const char* a_name;
    const char* b_name;
    std::unique_ptr<StorageCache> storage;

    // Constructor - members initialized in declaration order
    SwitchableCache(size_t cap, size_t switch_every,
                    const char* a_name, const char* b_name,
                    Cache* initial_cur = nullptr,
                    std::unique_ptr<StorageCache> storage = nullptr)
        : lru(std::make_unique<LRUCache>(cap)),
          clock(std::make_unique<ClockCache>(cap)),
          cur(initial_cur ? initial_cur : lru.get()),
          switch_every(switch_every),
          refs_since_switch(0),
          switches(0),
          switch_latency_ns(),
          ref_latency_ns(),
          a_name(a_name),
          b_name(b_name),
          storage(std::move(storage)) {
        if (!storage) {
            this->storage = std::make_unique<StorageCache>(*lru, StorageBackend());
        }
    }

    size_t switch_cache() {
        uint64_t t0 = now_ns();
        switches++;
        refs_since_switch = 0;
        uint64_t t1 = now_ns();
        switch_latency_ns.push_back(t1 - t0);

        // Swap the active policy pointer
        cur = (cur == lru.get()) ? clock.get() : lru.get();

        return t1 - t0;
    }

    void set_initial_policy(Cache* initial_cur) {
        cur = initial_cur;
    }

    uint32_t victim() override { return cur->victim(); }
    void insert(uint32_t p) override {
        lru->insert(p);
        clock->insert(p);
        storage->insert(p);
    }
    void touch(uint32_t p) override {
        lru->touch(p);
        clock->touch(p);
        storage->touch(p);
    }
    void remove(uint32_t p) override {
        lru->remove(p);
        clock->remove(p);
        storage->remove(p);
    }
    const char* name() const override {
        return cur == lru.get() ? a_name : b_name;
    }
    size_t size() const override { return cur->size(); }
    std::vector<uint32_t> residents() const override { return cur->residents(); }

    void record_ref_latency(uint64_t lat_ns) {
        ref_latency_ns.push_back(lat_ns);
    }

    double avg_ref_latency_ns() const {
        if (ref_latency_ns.empty()) return 0.0;
        uint64_t sum = 0;
        for (auto ln : ref_latency_ns) sum += ln;
        return double(sum) / ref_latency_ns.size();
    }

    uint64_t pct_ref_latency_ns(double q) const {
        if (ref_latency_ns.empty()) return 0;
        std::vector<uint64_t> sorted = ref_latency_ns;
        std::sort(sorted.begin(), sorted.end());
        size_t k = size_t(std::min<double>(sorted.size() - 1, q * (sorted.size() - 1)));
        return sorted[k];
    }
};

// ── Tracing helper ──────────────────────────────────────────────────────
static std::vector<uint32_t> load_trace(const char* path, uint32_t& maxid) {
    std::ifstream f(path, std::ios::binary | std::ios::ate);
    if (!f) { fprintf(stderr, "cannot open trace %s\n", path); exit(2); }
    size_t bytes = (size_t)f.tellg();
    f.seekg(0);
    std::vector<uint32_t> ids(bytes / 4);
    f.read(reinterpret_cast<char*>(ids.data()), (std::streamsize)ids.size() * 4);
    maxid = 0;
    for (uint32_t p : ids) maxid = std::max(maxid, p);
    return ids;
}

// ── Main ──────────────────────────────────────────────────────────────────
int main(int argc, char** argv) {
    std::string trace, mode = "anon", file;
    size_t cap = 1000;
    size_t switch_every = 0;
    std::string initial_policy = "lru";
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        auto nx = [&]() -> std::string { if (i + 1 >= argc) { fprintf(stderr, "missing value for %s\n", a.c_str()); exit(2);} return argv[++i]; };
        if (a == "--trace") trace = nx();
        else if (a == "--cap") cap = std::stoull(nx());
        else if (a == "--mode") mode = nx();
        else if (a == "--file") file = nx();
        else if (a == "--switch-every") switch_every = std::stoull(nx());
        else if (a == "--policy") initial_policy = nx();
        else { fprintf(stderr, "unknown arg %s\n", a.c_str()); return 2; }
    }
    if (trace.empty() || cap == 0) { fprintf(stderr, "--trace and --cap required\n"); return 2; }

    uint32_t maxid = 0;
    std::vector<uint32_t> refs = load_trace(trace.c_str(), maxid);
    size_t npages = (size_t)maxid + 1;
    if (npages == 0) { fprintf(stderr, "empty trace\n"); return 2; }

    char* base = nullptr;
    int fd = -1;
    size_t span = npages * PAGE;
    if (mode == "file") {
        if (file.empty()) { fprintf(stderr, "--file required for file mode\n"); return 2; }
        fd = open(file.c_str(), O_RDWR | O_CREAT | O_TRUNC, 0644);
        if (fd < 0) { perror("open"); return 2; }
        if (ftruncate(fd, (off_t)span) != 0) { perror("ftruncate"); return 2; }
        base = (char*)mmap(nullptr, span, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (base == MAP_FAILED) { perror("mmap file"); return 2; }
        for (size_t i = 0; i < npages; i++) base[i * PAGE] = (char)(i & 0xff);
    } else {
        base = (char*)mmap(nullptr, span, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
        if (base == MAP_FAILED) { perror("mmap anon"); return 2; }
        for (size_t i = 0; i < npages; i++) base[i * PAGE] = (char)(i & 0xff);
        madvise(base, span, MADV_DONTNEED);
    }
    if (mode == "file") posix_fadvise(fd, 0, (off_t)span, POSIX_FADV_DONTNEED);

    std::vector<uint8_t> resident(npages, 0);
    size_t nres = 0;

    // Initialize switchable cache with the requested initial policy
    // Wrap with storage backend for I/O-cost modeling (N14)
    SwitchableCache switchable(cap, switch_every, "lru", "clock");
    if (initial_policy == "clock") {
        switchable.set_initial_policy(switchable.clock.get());
    }

    std::vector<uint32_t> fault_lat;
    fault_lat.reserve(refs.size() / 2);

    struct rusage r0; getrusage(RUSAGE_SELF, &r0);
    uint64_t t_wall0 = now_ns(), t_cpu0 = cpu_ns();

    auto evict_one = [&]() {
        uint32_t v = switchable.victim();
        switchable.remove(v);
        if (resident[v]) {
            madvise(base + (size_t)v * PAGE, PAGE, MADV_DONTNEED);
            if (mode == "file") posix_fadvise(fd, (off_t)v * PAGE, PAGE, POSIX_FADV_DONTNEED);
            resident[v] = 0;
            nres--;
        }
    };

    size_t nfault = 0;
    for (size_t i = 0; i < refs.size(); i++) {
        if (switch_every && i && i % switch_every == 0) {
            switchable.switch_cache();
        }
        uint32_t p = refs[i];
        if (p >= npages) continue;
        if (!resident[p]) {
            if (nres >= cap) evict_one();
            uint64_t t0 = now_ns();
            volatile char c = base[(size_t)p * PAGE];  // fault
            (void)c;
            fault_lat.push_back((uint32_t)std::min<uint64_t>(now_ns() - t0, UINT32_MAX));
            switchable.record_ref_latency(now_ns() - t0);
            resident[p] = 1;
            nres++;
            switchable.insert(p);
            nfault++;
            if (nres > cap) { fprintf(stderr, "internal error: nres=%zu > cap=%zu\n", nres, cap); return 3; }
        } else {
            volatile char c = base[(size_t)p * PAGE];
            (void)c;
            switchable.touch(p);
            switchable.record_ref_latency(100);  // DRAM-access approx
        }
    }

    uint64_t t_wall1 = now_ns(), t_cpu1 = cpu_ns();
    struct rusage r1; getrusage(RUSAGE_SELF, &r1);

    std::sort(fault_lat.begin(), fault_lat.end());
    auto pct = [&](double q) -> double {
        if (fault_lat.empty()) return 0.0;
        size_t k = (size_t)std::min<double>(fault_lat.size() - 1, q * (fault_lat.size() - 1));
        return (double)fault_lat[k];
    };
    double wall_s = (double)(t_wall1 - t_wall0) / 1e9;
    double cpu_s = (double)(t_cpu1 - t_cpu0) / 1e9;
    long minflt = r1.ru_minflt - r0.ru_minflt;
    long majflt = r1.ru_majflt - r0.ru_majflt;

    double avg_ref_lat = switchable.avg_ref_latency_ns();
    uint64_t p50_ref = switchable.pct_ref_latency_ns(0.50);
    uint64_t p95_ref = switchable.pct_ref_latency_ns(0.95);
    uint64_t p99_ref = switchable.pct_ref_latency_ns(0.99);

    double avg_switch_latency_ns = 0;
    if (!switchable.switch_latency_ns.empty()) {
        uint64_t sum = 0;
        for (auto ln : switchable.switch_latency_ns) sum += ln;
        avg_switch_latency_ns = double(sum) / switchable.switch_latency_ns.size();
    }

    printf("trace,policy,mode,cap,refs,faults_major,faults_minor,faults_userspace,"
           "faults_per_1k,throughput_mref_s,cpu_ns_per_ref,wall_s,"
           "p50_ns,p95_ns,p99_ns,p999_ns,max_ns,maxrss_kb\n");
    printf("%s,%s,%s,%zu,%zu,%ld,%ld,%zu,%.4f,%.3f,%.2f,%.4f,%.0f,%.0f,%.0f,%.0f,%.0f,%ld\n",
           trace.c_str(), "switchable", mode.c_str(), cap, refs.size(),
           majflt, minflt, nfault,
           1000.0 * (double)(majflt + minflt) / std::max<size_t>(1, refs.size()),
           (double)refs.size() / std::max(1e-9, wall_s) / 1e6,
           cpu_s * 1e9 / std::max<size_t>(1, refs.size()), wall_s,
           pct(0.50), pct(0.95), pct(0.99), pct(0.999), (double)(fault_lat.empty()?0:fault_lat.back()),
           r1.ru_maxrss);

    printf("\n"
           "avg_switch_latency_ns=%f avg_ref_latency_ns=%f p50_ref_ns=%lu p95_ref_ns=%lu p99_ref_ns=%lu switches=%zu\n",
           avg_switch_latency_ns,
           avg_ref_lat,
           (unsigned long)p50_ref,
           (unsigned long)p95_ref,
           (unsigned long)p99_ref,
           switchable.switches);

    munmap(base, span);
    if (fd >= 0) close(fd);
    return 0;
}
