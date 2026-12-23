/* R5e/R5f guest workload: one process with persistent anonymous memory, file access and swap.
 *
 *   wl5 phases FILE ANON_MIB SEED SCHED SPEC...   run phases in order; SCHED is "-" or one letter per
 *                                                 phase (y = MGLRU, n = classic) written before it
 *       SPEC: zipf:REGION_MIB:TOUCHES             Zipf(0.9) touches of anonymous pages, 1 in 8 a write
 *             stream:REGION_MIB:TOUCHES:FILE_MIB  the same while a thread reads FILE_MIB once, in order
 *             loop:FILE_MIB:PASSES                mmap loop over a file range
 *   wl5 lat FILE ANON_MIB SEED RPS SECONDS TOGGLE_AT VALUE
 *       open-loop requests (16 Zipf page touches each) at RPS while a thread loops over a file range;
 *       VALUE (y, n or -) is written to lru_gen/enabled at TOGGLE_AT. Latency counts from the
 *       scheduled send time, so a stall delays and is charged to every request behind it.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#define PAGE 4096L
#define MIB (1L << 20)
static char *anon_mem;
static const char *file_path;
static volatile int stop_io;
static volatile long io_bytes;

static double now_s(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}
static void die(const char *w) { printf("FATAL %s: %s\n", w, strerror(errno)); exit(1); }
static uint64_t rs;
static uint64_t xs(void) {
    rs ^= rs >> 12; rs ^= rs << 25; rs ^= rs >> 27;
    return rs * 2685821657736338717ULL;
}
static double u01(void) { return (xs() >> 11) * (1.0 / 9007199254740992.0); }

static long zn;
static double *zcdf;
static uint32_t *zperm;
static void zipf_init(long pages, uint64_t seed) {
    if (zn == pages) return;
    free(zcdf); free(zperm);
    zn = pages;
    zcdf = malloc(sizeof(double) * zn);
    zperm = malloc(sizeof(uint32_t) * zn);
    double s = 0;
    for (long i = 0; i < zn; i++) { s += pow(i + 1, -0.9); zcdf[i] = s; zperm[i] = i; }
    for (long i = 0; i < zn; i++) zcdf[i] /= s;
    uint64_t keep = rs;
    rs = 0x9E3779B97F4A7C15ULL ^ (seed * 0xD1B54A32D192ED03ULL);
    for (long i = zn - 1; i > 0; i--) { long j = xs() % (i + 1); uint32_t t = zperm[i]; zperm[i] = zperm[j]; zperm[j] = t; }
    rs = keep;
}
static void touch(void) {
    double u = u01();
    long lo = 0, hi = zn - 1;
    while (lo < hi) { long m = (lo + hi) / 2; if (zcdf[m] < u) lo = m + 1; else hi = m; }
    volatile char *p = anon_mem + (long)zperm[lo] * PAGE;
    if ((xs() & 7) == 0) *p = (char)lo; else (void)*p;
}
struct io { long off, len; int loop; };
static void *reader(void *a) {
    struct io *q = a;
    char *buf = malloc(128 << 10);
    int fd = open(file_path, O_RDONLY);
    if (fd < 0) die("open");
    do {
        for (long p = q->off; p < q->off + q->len && !stop_io; p += 128 << 10) {
            ssize_t n = pread(fd, buf, 128 << 10, p);
            if (n <= 0) die("pread");
            io_bytes += n;
        }
    } while (q->loop && !stop_io);
    close(fd);
    return NULL;
}
static double toggle(char v) {
    int fd = open("/sys/kernel/mm/lru_gen/enabled", O_WRONLY);
    if (fd < 0) die("lru_gen");
    double t = now_s();
    if (write(fd, &v, 1) != 1) die("lru_gen write");
    t = now_s() - t;
    close(fd);
    return t;
}
static void counters(const char *label) {
    const char *f[] = {"/sys/fs/cgroup/wl/memory.stat", "/proc/vmstat"};
    const char *k[] = {"workingset_refault_anon", "workingset_refault_file", "pgscan", "pgsteal", "pgmajfault", "anon",
                       "file", "pswpin", "pswpout"};
    char line[256], key[128];
    long v;
    for (int i = 0; i < 2; i++) {
        FILE *h = fopen(f[i], "r");
        if (!h) die(f[i]);
        while (fgets(line, sizeof line, h))
            if (sscanf(line, "%127s %ld", key, &v) == 2)
                for (int j = i ? 7 : 0; j < (i ? 9 : 7); j++)
                    if (!strcmp(key, k[j])) printf("CNT %s %s %ld\n", label, key, v);
        fclose(h);
    }
}
static void setup(const char *file, long mib, uint64_t seed) {
    file_path = file;
    rs = seed * 0x9E3779B97F4A7C15ULL + 1;
    anon_mem = mmap(NULL, mib * MIB, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (anon_mem == MAP_FAILED) die("mmap");
    /* Half random, half text-like bytes per page, so zram compresses to a realistic ratio. */
    for (long p = 0; p < mib * MIB; p += PAGE) {
        uint64_t *q = (uint64_t *)(anon_mem + p);
        for (int i = 0; i < 256; i++) q[i] = xs();
        memset(q + 256, 'a' + (p / PAGE) % 26, PAGE / 2);
    }
}

struct tg { double at; char v; double began, took; };
static void *toggler(void *a) {
    struct tg *t = a;
    double d = t->at - now_s();
    if (d > 0) usleep(d * 1e6);
    t->began = now_s();
    if (t->v != '-') t->took = toggle(t->v);
    return NULL;
}
static int cmp(const void *a, const void *b) { double x = *(double *)a, y = *(double *)b; return (x > y) - (x < y); }

int main(int c, char **v) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (c < 6) return 2;
    uint64_t seed = strtoull(v[4], 0, 10);
    setup(v[2], atol(v[3]), seed);
    pthread_t th, tt;
    if (!strcmp(v[1], "phases")) {
        counters("start");
        for (int i = 6; i < c; i++) {
            long a = 0, b = 0, d = 0;
            double tw = v[5][0] == '-' ? 0 : toggle(v[5][i - 6]);
            char *s = strchr(v[i], ':');
            sscanf(s + 1, "%ld:%ld:%ld", &a, &b, &d);
            struct io q = {0, d * MIB, 0};
            if (v[i][0] != 'l') zipf_init(a * MIB / PAGE, seed);
            double t0 = now_s();
            if (v[i][0] == 'l') {
                int fd = open(file_path, O_RDONLY);
                volatile char *m = mmap(NULL, a * MIB, PROT_READ, MAP_SHARED, fd, 2048L * MIB);
                if (m == MAP_FAILED) die("mmap file");
                for (long r = 0; r < b; r++) for (long p = 0; p < a * MIB; p += PAGE) (void)m[p];
                munmap((void *)m, a * MIB);
                close(fd);
            } else {
                if (d) { stop_io = 0; pthread_create(&th, 0, reader, &q); }
                for (long k = 0; k < b; k++) touch();
                if (d) pthread_join(th, 0);
            }
            printf("PHASE %d %s elapsed_s=%.4f toggle_s=%.6f\n", i - 6, v[i], now_s() - t0, tw);
            char l[16]; snprintf(l, sizeof l, "p%d", i - 6); counters(l);
        }
        return 0;
    }
    long rps = atol(v[5]), n = rps * atol(v[6]);
    zipf_init(atol(v[3]) * MIB / PAGE, seed);
    for (long k = 0; k < zn; k++) touch();
    struct io q = {0, 1024 * MIB, 1};
    pthread_create(&th, 0, reader, &q);
    double *lat = malloc(n * sizeof(double)), *w = malloc(n * sizeof(double));
    memset(lat, 0, n * sizeof(double)); memset(w, 0, n * sizeof(double));
    sleep(5);
    counters("start");
    double t0 = now_s() + 0.01;
    struct tg g = {t0 + atof(v[7]), v[8][0], 0, 0};
    pthread_create(&tt, 0, toggler, &g);
    for (long k = 0; k < n; k++) {
        double due = t0 + (double)k / rps, d = due - now_s();
        if (d > 60e-6) usleep((d - 50e-6) * 1e6);
        while (now_s() < due) ;
        for (int j = 0; j < 16; j++) touch();
        lat[k] = now_s() - due;
    }
    counters("end");
    stop_io = 1;
    pthread_join(tt, 0); pthread_join(th, 0);
    printf("TOGGLE at_s=%.4f value=%c took_s=%.6f io_mib=%ld\n", g.began - t0, g.v, g.took, io_bytes / MIB);
    double at = atof(v[7]), from[] = {at - 5, at - 0.5, at + 0.5}, to[] = {at - 0.5, at + 0.5, at + 5};
    const char *nm[] = {"before", "near", "after"};
    for (int i = 0; i < 3; i++) {
        long a = from[i] * rps, m = (to[i] - from[i]) * rps;
        memcpy(w, lat + a, m * sizeof(double));
        qsort(w, m, sizeof(double), cmp);
        printf("WIN %s n=%ld p50_us=%.1f p99_us=%.1f p999_us=%.1f max_us=%.1f\n", nm[i], m, w[m / 2] * 1e6,
               w[m * 99 / 100] * 1e6, w[m * 999 / 1000] * 1e6, w[m - 1] * 1e6);
    }
    for (long sec10 = 0; sec10 < atol(v[6]) * 10; sec10++) { /* 100 ms bins */
        long a = sec10 * rps / 10, m = rps / 10;
        memcpy(w, lat + a, m * sizeof(double));
        qsort(w, m, sizeof(double), cmp);
        printf("BIN %ld p50_us=%.1f p99_us=%.1f max_us=%.1f\n", sec10, w[m / 2] * 1e6, w[m * 99 / 100] * 1e6, w[m - 1] * 1e6);
    }
    return 0;
}
