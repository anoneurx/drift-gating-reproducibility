/* Guest workload and control tool for K1-K3. Built static, runs inside the QEMU guest.
 *
 *   wl fill   PATH BYTES                          write pseudo-random data, fsync
 *   wl seq    PATH OFFSET BYTES PASSES            sequential read (128 KiB reads), PASSES times
 *   wl zipf   PATH OFFSET BYTES NREADS ALPHA SEED 4 KiB preads, Zipf(ALPHA) over the pages
 *   wl mseq   PATH OFFSET BYTES PASSES            as seq, through mmap (one byte touched per page)
 *   wl mzipf  PATH OFFSET BYTES NREADS ALPHA SEED as zipf, through mmap
 *   wl toggle VALUE                               write VALUE to /sys/kernel/mm/lru_gen/enabled, timed
 *   wl ctl    CGROUP INTERVAL_MS EWMA HYST COOLDOWN_MS STOPFILE
 *                                                 online switcher (see k3 config); runs until STOPFILE
 *
 * Every mode prints one "RES key=value ..." line with its result; ctl also prints "CTL ..." lines.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/mman.h>

#define LRU_GEN "/sys/kernel/mm/lru_gen/enabled"
#define PAGE 4096

static double now_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

static void die(const char *what) {
    fprintf(stderr, "wl: %s: %s\n", what, strerror(errno));
    exit(1);
}

static uint64_t xs_state;
static uint64_t xs(void) {  /* xorshift64* */
    xs_state ^= xs_state >> 12;
    xs_state ^= xs_state << 25;
    xs_state ^= xs_state >> 27;
    return xs_state * 2685821657736338717ULL;
}

static int cmd_fill(const char *path, long long bytes) {
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) die("open");
    size_t bs = 1 << 20;
    uint64_t *buf = malloc(bs);
    xs_state = 0x9E3779B97F4A7C15ULL;
    double t0 = now_s();
    for (long long done = 0; done < bytes; done += bs) {
        for (size_t i = 0; i < bs / 8; i++) buf[i] = xs();
        if (write(fd, buf, bs) != (ssize_t)bs) die("write");
    }
    if (fsync(fd)) die("fsync");
    close(fd);
    printf("RES mode=fill bytes=%lld elapsed_s=%.3f\n", bytes, now_s() - t0);
    return 0;
}

static int cmd_seq(const char *path, long long off, long long bytes, int passes) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) die("open");
    size_t bs = 128 << 10;
    char *buf = malloc(bs);
    double t0 = now_s();
    long long total = 0;
    for (int p = 0; p < passes; p++) {
        for (long long pos = off; pos < off + bytes; pos += bs) {
            ssize_t n = pread(fd, buf, bs, pos);
            if (n <= 0) die("pread");
            total += n;
        }
    }
    close(fd);
    printf("RES mode=seq bytes_read=%lld passes=%d elapsed_s=%.3f\n", total, passes, now_s() - t0);
    return 0;
}

static int cmd_zipf(const char *path, long long off, long long bytes, long long nreads,
                    double alpha, uint64_t seed, int use_mmap) {
    long long npages = bytes / PAGE;
    double *cdf = malloc(sizeof(double) * npages);
    double s = 0;
    for (long long i = 0; i < npages; i++) { s += 1.0 / pow((double)(i + 1), alpha); cdf[i] = s; }
    for (long long i = 0; i < npages; i++) cdf[i] /= s;
    /* Rank r maps to page (r * A) mod npages with A odd and coprime to npages if npages is a power
     * of two; otherwise a fixed random permutation. Use a permutation to be safe. */
    long long *perm = malloc(sizeof(long long) * npages);
    for (long long i = 0; i < npages; i++) perm[i] = i;
    xs_state = 0xD1B54A32D192ED03ULL ^ (seed * 0x9E3779B97F4A7C15ULL);
    if (!xs_state) xs_state = 1;
    for (long long i = npages - 1; i > 0; i--) {
        long long j = xs() % (i + 1);
        long long t = perm[i]; perm[i] = perm[j]; perm[j] = t;
    }
    int fd = open(path, O_RDONLY);
    if (fd < 0) die("open");
    char buf[PAGE];
    volatile unsigned char *map = NULL;
    if (use_mmap) {
        map = mmap(NULL, bytes, PROT_READ, MAP_SHARED, fd, off);
        if (map == MAP_FAILED) die("mmap");
        madvise((void *)map, bytes, MADV_RANDOM);
    }
    unsigned long sink = 0;
    double t0 = now_s();
    for (long long k = 0; k < nreads; k++) {
        double u = (xs() >> 11) * (1.0 / 9007199254740992.0);
        long long lo = 0, hi = npages - 1;
        while (lo < hi) { long long mid = (lo + hi) / 2; if (cdf[mid] < u) lo = mid + 1; else hi = mid; }
        if (use_mmap) sink += map[perm[lo] * PAGE];
        else if (pread(fd, buf, PAGE, off + perm[lo] * PAGE) != PAGE) die("pread");
    }
    double el = now_s() - t0;
    if (use_mmap) munmap((void *)map, bytes);
    close(fd);
    printf("RES mode=%s reads=%lld pages=%lld alpha=%.3f elapsed_s=%.3f sink=%lu\n",
           use_mmap ? "mzipf" : "zipf", nreads, npages, alpha, el, sink & 1);
    return 0;
}

static int cmd_mseq(const char *path, long long off, long long bytes, int passes) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) die("open");
    volatile unsigned char *map = mmap(NULL, bytes, PROT_READ, MAP_SHARED, fd, off);
    if (map == MAP_FAILED) die("mmap");
    unsigned long sink = 0;
    double t0 = now_s();
    for (int p = 0; p < passes; p++)
        for (long long pos = 0; pos < bytes; pos += PAGE) sink += map[pos];
    double el = now_s() - t0;
    munmap((void *)map, bytes);
    close(fd);
    printf("RES mode=mseq bytes=%lld passes=%d elapsed_s=%.3f sink=%lu\n", bytes, passes, el, sink & 1);
    return 0;
}

static double toggle(const char *value) {
    int fd = open(LRU_GEN, O_WRONLY);
    if (fd < 0) die("open lru_gen");
    double t0 = now_s();
    if (write(fd, value, strlen(value)) < 0) die("write lru_gen");
    double dt = now_s() - t0;
    close(fd);
    return dt;
}

static int lru_gen_on(void) {
    char b[64] = {0};
    int fd = open(LRU_GEN, O_RDONLY);
    if (fd < 0) die("open lru_gen");
    if (read(fd, b, sizeof(b) - 1) < 0) die("read lru_gen");
    close(fd);
    return strtoul(b, NULL, 0) != 0;
}

static long long memstat(const char *cg, const char *key) {
    char path[512], line[256];
    snprintf(path, sizeof(path), "%s/memory.stat", cg);
    FILE *f = fopen(path, "r");
    if (!f) die("memory.stat");
    size_t kl = strlen(key);
    long long v = -1;
    while (fgets(line, sizeof(line), f))
        if (!strncmp(line, key, kl) && line[kl] == ' ') { v = atoll(line + kl + 1); break; }
    fclose(f);
    return v;
}

/* Online switcher. Every interval: refault rate r = d(file + anonymous refaults)/dt in the cgroup.
 * EWMA per design: e[cur] = a*r + (1-a)*e[cur]. Switch to the other design when
 * e[cur] > (1+HYST) * e[other] and at least COOLDOWN has passed since the last switch.
 * e[other] starts at 0, so the first sustained refaults make the controller try the other design
 * once; after that it compares the last estimates it has for each design. */
static long long refaults(const char *cg) { /* K3 has no anonymous refaults, so this equals its file count */
    return memstat(cg, "workingset_refault_file") + memstat(cg, "workingset_refault_anon");
}

static int cmd_ctl(const char *cg, int interval_ms, double a, double hyst, int cooldown_ms,
                   const char *stopfile) {
    double e[2] = {0, 0};
    int seen[2] = {0, 0};
    long long prev = refaults(cg);
    double t_prev = now_s(), t_switch = -1e9, t0 = t_prev;
    int switches = 0;
    while (access(stopfile, F_OK) != 0) {
        usleep(interval_ms * 1000);
        double t = now_s();
        long long cur = refaults(cg);
        double r = (cur - prev) / (t - t_prev);
        prev = cur; t_prev = t;
        int d = lru_gen_on();
        e[d] = seen[d] ? a * r + (1 - a) * e[d] : r;
        seen[d] = 1;
        int sw = 0;
        if (e[d] > (1 + hyst) * e[!d] && (t - t_switch) * 1000 >= cooldown_ms && r > 0) {
            double dt = toggle(d ? "n" : "y");
            t_switch = t; sw = 1; switches++;
            printf("CTL t=%.3f rate=%.1f ewma_cur=%.1f ewma_other=%.1f from=%s toggle_s=%.6f\n",
                   t - t0, r, e[d], e[!d], d ? "mglru" : "classic", dt);
        }
        if (!sw)
            printf("CTL t=%.3f rate=%.1f ewma_cur=%.1f ewma_other=%.1f state=%s\n",
                   t - t0, r, e[d], e[!d], d ? "mglru" : "classic");
        fflush(stdout);
    }
    printf("RES mode=ctl switches=%d\n", switches);
    return 0;
}

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (argc < 2) { fprintf(stderr, "usage: see source\n"); return 2; }
    const char *m = argv[1];
    if (!strcmp(m, "fill") && argc == 4) return cmd_fill(argv[2], atoll(argv[3]));
    if (!strcmp(m, "seq") && argc == 6)
        return cmd_seq(argv[2], atoll(argv[3]), atoll(argv[4]), atoi(argv[5]));
    if ((!strcmp(m, "zipf") || !strcmp(m, "mzipf")) && argc == 8)
        return cmd_zipf(argv[2], atoll(argv[3]), atoll(argv[4]), atoll(argv[5]), atof(argv[6]),
                        strtoull(argv[7], NULL, 10), m[0] == 'm');
    if (!strcmp(m, "mseq") && argc == 6)
        return cmd_mseq(argv[2], atoll(argv[3]), atoll(argv[4]), atoi(argv[5]));
    if (!strcmp(m, "toggle") && argc == 3) {
        int before = lru_gen_on();
        double dt = toggle(argv[2]);
        printf("RES mode=toggle value=%s before=%d after=%d elapsed_s=%.6f\n", argv[2], before,
               lru_gen_on(), dt);
        return 0;
    }
    if (!strcmp(m, "ctl") && argc == 8)
        return cmd_ctl(argv[2], atoi(argv[3]), atof(argv[4]), atof(argv[5]), atoi(argv[6]), argv[7]);
    fprintf(stderr, "wl: bad arguments\n");
    return 2;
}
