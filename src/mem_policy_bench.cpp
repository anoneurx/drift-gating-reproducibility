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
// Policies: LRU and CLOCK (second-chance). With --switch-every N the policy
// alternates every N references, which lets us measure the *system* cost of
// policy switching (extra faults and tail latency) relative to a static policy.
//
// Usage:
//   mem_policy_bench --trace T.bin --cap 1000 --policy lru --mode anon
//   mem_policy_bench --trace T.bin --cap 1000 --policy clock --mode file
//                    --file /path/backing.dat --switch-every 50000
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

struct Policy {
    virtual ~Policy() {}
    virtual void insert(uint32_t) = 0;
    virtual void touch(uint32_t) = 0;
    virtual void remove(uint32_t) = 0;
    virtual uint32_t victim() = 0;  // caller guarantees membership >= 1
    virtual const char* name() const = 0;
};

// ── LRU ─────────────────────────────────────────────────────────────────────
struct LRU : Policy {
    std::list<uint32_t> order;  // front = most recent
    std::unordered_map<uint32_t, std::list<uint32_t>::iterator> pos;
    void insert(uint32_t p) override { order.push_front(p); pos[p] = order.begin(); }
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
};

// ── CLOCK (second chance) ───────────────────────────────────────────────────
struct Clock : Policy {
    struct Slot { uint32_t page = UINT32_MAX; bool ref = false; };
    std::vector<Slot> slots;
    std::unordered_map<uint32_t, size_t> pos;
    std::vector<size_t> free;
    size_t hand = 0;
    explicit Clock(size_t cap) : slots(cap) {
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
};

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

int main(int argc, char** argv) {
    std::string trace, policy = "lru", mode = "anon", file;
    size_t cap = 1000;
    size_t switch_every = 0;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        auto nx = [&]() -> std::string { if (i + 1 >= argc) { fprintf(stderr, "missing value for %s\n", a.c_str()); exit(2);} return argv[++i]; };
        if (a == "--trace") trace = nx();
        else if (a == "--cap") cap = std::stoull(nx());
        else if (a == "--policy") policy = nx();
        else if (a == "--mode") mode = nx();
        else if (a == "--file") file = nx();
        else if (a == "--switch-every") switch_every = std::stoull(nx());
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
        // Populate the backing store so pages are real (not sparse holes).
        for (size_t i = 0; i < npages; i++) base[i * PAGE] = (char)(i & 0xff);
    } else {
        base = (char*)mmap(nullptr, span, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
        if (base == MAP_FAILED) { perror("mmap anon"); return 2; }
        for (size_t i = 0; i < npages; i++) base[i * PAGE] = (char)(i & 0xff);
        madvise(base, span, MADV_DONTNEED);  // start cold
    }
    if (mode == "file") posix_fadvise(fd, 0, (off_t)span, POSIX_FADV_DONTNEED);

    std::vector<uint8_t> resident(npages, 0);
    size_t nres = 0;

    LRU lru;
    Clock clockp(cap);
    Policy* a = &lru;
    Policy* b = &clockp;
    Policy* cur = (policy == "clock") ? b : a;

    std::vector<uint32_t> fault_lat;
    fault_lat.reserve(refs.size() / 2);

    struct rusage r0; getrusage(RUSAGE_SELF, &r0);
    uint64_t t_wall0 = now_ns(), t_cpu0 = cpu_ns();

    auto evict_one = [&]() {
        uint32_t v = cur->victim();
        lru.remove(v);
        clockp.remove(v);
        if (resident[v]) {
            madvise(base + (size_t)v * PAGE, PAGE, MADV_DONTNEED);
            if (mode == "file") posix_fadvise(fd, (off_t)v * PAGE, PAGE, POSIX_FADV_DONTNEED);
            resident[v] = 0;
            nres--;
        }
    };

    size_t nfault = 0;
    for (size_t i = 0; i < refs.size(); i++) {
        if (switch_every && i && i % switch_every == 0) cur = (cur == a) ? b : a;
        uint32_t p = refs[i];
        if (p >= npages) continue;
        if (!resident[p]) {
            if (nres >= cap) evict_one();
            // Time only the cold touch: this is the actual page-fault service
            // time (the eviction syscall is measured by CPU/wall instead).
            uint64_t t0 = now_ns();
            volatile char c = base[(size_t)p * PAGE];  // fault
            (void)c;
            fault_lat.push_back((uint32_t)std::min<uint64_t>(now_ns() - t0, UINT32_MAX));
            resident[p] = 1;
            nres++;
            lru.insert(p);
            clockp.insert(p);
            nfault++;
            if (nres > cap) { fprintf(stderr, "internal error: nres=%zu > cap=%zu\n", nres, cap); return 3; }
        } else {
            volatile char c = base[(size_t)p * PAGE];
            (void)c;
            lru.touch(p);
            clockp.touch(p);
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

    printf("trace,policy,mode,cap,refs,faults_major,faults_minor,faults_userspace,"
           "faults_per_1k,throughput_mref_s,cpu_ns_per_ref,wall_s,"
           "p50_ns,p95_ns,p99_ns,p999_ns,max_ns,maxrss_kb\n");
    printf("%s,%s,%s,%zu,%zu,%ld,%ld,%zu,%.4f,%.3f,%.2f,%.4f,%.0f,%.0f,%.0f,%.0f,%.0f,%ld\n",
           trace.c_str(), policy.c_str(), mode.c_str(), cap, refs.size(),
           majflt, minflt, nfault,
           1000.0 * (double)(majflt + minflt) / std::max<size_t>(1, refs.size()),
           (double)refs.size() / std::max(1e-9, wall_s) / 1e6,
           cpu_s * 1e9 / std::max<size_t>(1, refs.size()), wall_s,
           pct(0.50), pct(0.95), pct(0.99), pct(0.999), (double)(fault_lat.empty()?0:fault_lat.back()),
           r1.ru_maxrss);

    munmap(base, span);
    if (fd >= 0) close(fd);
    return 0;
}
