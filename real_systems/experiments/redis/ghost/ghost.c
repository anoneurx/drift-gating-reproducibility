/* Redis-like cache of keys without values: sampled eviction (5 samples, pool of 16), the LRU clock in
 * seconds, the LFU counter (factor 10, decay 1 per minute, initial 5), and the translation of the
 * metadata at a policy change (as lru-translate with lru-translate-freq log). Keys are small integers.
 * Used by the R6 controller (two small caches on sampled keys) and, at full size, to design it offline. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum { LRU = 0, LFU = 1, POOL = 16, SAMPLES = 5 };
typedef struct { int32_t key; double idle; } Cand;
typedef struct {
    int cap, n, policy, npool, nid;
    uint64_t rng;
    int32_t *keys, *pos;          /* resident keys; position of a key or -1 */
    uint32_t *t;                  /* LRU: second of last access. LFU: minute of last decrement */
    uint8_t *c;
    Cand pool[POOL];
} Ghost;

static uint64_t rnd(Ghost *g) { uint64_t x = g->rng; x ^= x << 13; x ^= x >> 7; x ^= x << 17; return g->rng = x; }
static double unit(Ghost *g) { return (rnd(g) >> 11) * (1.0 / 9007199254740992.0); }

Ghost *ghost_new(int cap, int policy, int nid, uint64_t seed) {
    Ghost *g = calloc(1, sizeof *g);
    g->cap = cap < 1 ? 1 : cap; g->policy = policy; g->nid = nid; g->rng = seed * 0x9E3779B97F4A7C15ull + 88172645463325252ull;
    g->keys = malloc(sizeof(int32_t) * (nid + 1)); g->pos = malloc(sizeof(int32_t) * (nid + 1));
    g->t = calloc(nid + 1, 4); g->c = calloc(nid + 1, 1);
    memset(g->pos, 0xff, sizeof(int32_t) * (nid + 1));
    return g;
}
void ghost_free(Ghost *g) { free(g->keys); free(g->pos); free(g->t); free(g->c); free(g); }
int ghost_size(Ghost *g) { return g->n; }

static int decayed(Ghost *g, int32_t k, uint32_t min) { int d = (int)(min - g->t[k]); int c = g->c[k] - d; return c < 0 ? 0 : c; }
static double idle(Ghost *g, int32_t k, double now) {
    return g->policy == LRU ? (double)((int64_t)now - (int64_t)g->t[k]) : 255 - decayed(g, k, (uint32_t)(now / 60));
}
static void drop(Ghost *g, int32_t k) {
    int i = g->pos[k]; int32_t last = g->keys[--g->n]; g->keys[i] = last; g->pos[last] = i; g->pos[k] = -1;
}
static void evict(Ghost *g, double now) {
    for (;;) {
        for (int s = 0; s < SAMPLES; s++) {                  /* evictionPoolPopulate */
            int32_t k = g->keys[rnd(g) % g->n]; double v = idle(g, k, now); int i = 0, dup = 0;
            for (int j = 0; j < g->npool; j++) dup |= g->pool[j].key == k;
            if (dup) continue;
            while (i < g->npool && g->pool[i].idle < v) i++;
            if (g->npool == POOL) {
                if (i == 0) continue;
                memmove(g->pool, g->pool + 1, sizeof(Cand) * (i - 1)); i--;
            } else { memmove(g->pool + i + 1, g->pool + i, sizeof(Cand) * (g->npool - i)); g->npool++; }
            g->pool[i].key = k; g->pool[i].idle = v;
        }
        while (g->npool) { int32_t k = g->pool[--g->npool].key; if (g->pos[k] >= 0) { drop(g, k); return; } }
    }
}
void ghost_setcap(Ghost *g, int cap, double now) { g->cap = cap < 1 ? 1 : cap; while (g->n > g->cap) evict(g, now); }
/* One request; returns 1 on a hit. A miss inserts the key. */
static int access_key(Ghost *g, int32_t k, double now) {
    uint32_t min = (uint32_t)(now / 60);
    if (g->pos[k] >= 0) {
        if (g->policy == LRU) g->t[k] = (uint32_t)now;
        else {
            int c = decayed(g, k, min);
            if (c < 255) { double b = c > 5 ? c - 5 : 0; if (unit(g) < 1.0 / (b * 10 + 1)) c++; }
            g->c[k] = c; g->t[k] = min;
        }
        return 1;
    }
    while (g->n >= g->cap) evict(g, now);
    g->pos[k] = g->n; g->keys[g->n++] = k;
    g->t[k] = g->policy == LRU ? (uint32_t)now : min; g->c[k] = 5;
    return 0;
}
static int cmpu(const void *a, const void *b) { uint32_t x = *(uint32_t *)a, y = *(uint32_t *)b; return (x > y) - (x < y); }
void ghost_switch(Ghost *g, int policy, double now) {
    if (policy == g->policy) return;
    uint32_t min = (uint32_t)(now / 60), sec = (uint32_t)now;
    if (policy == LFU && g->n) {
        uint32_t *s = malloc(4 * g->n);
        for (int i = 0; i < g->n; i++) s[i] = g->t[g->keys[i]];
        qsort(s, g->n, 4, cmpu);
        for (int i = 0; i < g->n; i++) {
            int32_t k = g->keys[i]; int lo = 0, hi = g->n;
            while (lo < hi) { int m = (lo + hi) / 2; if (s[m] <= g->t[k]) lo = m + 1; else hi = m; }
            g->c[k] = (uint8_t)lrint(5.0 * (1.0 - (double)(g->n - lo) / g->n)); 
        }
        for (int i = 0; i < g->n; i++) g->t[g->keys[i]] = min;
        free(s);
    } else for (int i = 0; i < g->n; i++) {
        int32_t k = g->keys[i]; uint32_t d = min - g->t[k];
        uint32_t off = 60 * d + 59 - (uint32_t)floor(59 * log(1 + g->c[k] / 4.0) / log(1 + 255 / 4.0));
        g->t[k] = sec > off ? sec - off : 0;
    }
    g->policy = policy; g->npool = 0;
}
/* Requests ids[0..n) spread evenly over [t0, t0 + n / rate). Only keys whose hash is 0 modulo `sample`
 * count. Returns the misses; *seen is the number of requests that counted. */
int ghost_run(Ghost *g, const int32_t *ids, int n, double t0, double rate, int sample, int *seen) {
    int miss = 0, m = 0;
    for (int i = 0; i < n; i++) {
        uint32_t h = (uint32_t)ids[i] * 2654435761u; h ^= h >> 16; h *= 0x85ebca6bu; h ^= h >> 13;
        if (sample > 1 && h % sample) continue;
        m++; miss += !access_key(g, ids[i], t0 + i / rate);
    }
    if (seen) *seen = m;
    return miss;
}
