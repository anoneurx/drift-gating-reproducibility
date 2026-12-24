"""R14 patches (Redis v5, Valkey v2): a switch to LRU converts nothing by default."""
import time

import pytest

from test_r5_patches import EXPECT, IDLES, N, need, read, restore, server, switch

BOTH = [pytest.param("patched5", "stock", marks=need("patched5", "redis-server")),
        pytest.param("valkey-patched2", "valkey-stock", marks=need("valkey-patched2", "valkey-server"))]
COUNTERS = [(7 * i) % 256 for i in range(N)]


def conversions(r):
    s = r.info("stats")
    return int(s["lru_translate_objects"]), int(s["lru_translate_lazy_conversions"])


@pytest.mark.parametrize("new,stock", BOTH)
@pytest.mark.parametrize("mode", ["eager", "lazy"])
def test_to_lru_reads_the_same_field_as_stock(new, stock, mode):
    with server(new, "allkeys-lfu", lru_translate=mode) as a, server(stock, "allkeys-lfu") as b:
        for _ in range(3):  # both fills must fall into the same minute
            if time.time() % 60 > 50:
                time.sleep(61 - time.time() % 60)
            m = int(time.time() // 60)
            for s in (a, b):
                restore(s.client, "FREQ", COUNTERS)
            if int(time.time() // 60) == m:
                break
        for s in (a, b):
            switch(s.client, "allkeys-lru")
        x, y = read(a.client, "IDLETIME", N), read(b.client, "IDLETIME", N)
        assert all(abs(p - q) <= 2 for p, q in zip(x, y))
        assert min(x) > 86400  # the raw field, not a converted one
        assert conversions(a.client) == (0, 0)


@pytest.mark.parametrize("new,stock", BOTH)
@pytest.mark.parametrize("mode", ["eager", "lazy"])
def test_lfu_counters_survive_a_visit_to_lru(new, stock, mode):
    with server(new, "allkeys-lfu", lru_translate=mode) as s:
        r = s.client
        restore(r, "FREQ", COUNTERS)
        switch(r, "allkeys-lru")
        read(r, "IDLETIME", N)  # reading under LRU must not relabel the field
        r.config_set("maxmemory-samples", 10)
        switch(r, "allkeys-lfu")
        got = read(r, "FREQ", N)
        assert all(0 <= c - g <= 1 for c, g in zip(COUNTERS, got))  # one decay at most
        assert conversions(r) == (0, 0)


@pytest.mark.parametrize("new,stock", BOTH)
def test_eviction_under_lru_keeps_the_lfu_label(new, stock):
    """Eviction sampling scores keys under LRU; survivors must still be LFU-format afterwards."""
    with server(new, "allkeys-lfu", lru_translate="lazy") as s:
        r = s.client
        restore(r, "FREQ", [200] * N)
        switch(r, "allkeys-lru")
        r.config_set("maxmemory", r.info("memory")["used_memory"] + 200_000)
        for i in range(3000):
            r.set(f"new{i}", b"x" * 200)
        assert int(r.info("stats")["evicted_keys"]) > 0
        r.config_set("maxmemory", 0)
        left = [i for i in range(N) if r.exists(f"k{i}")]  # EXISTS does not touch the field
        switch(r, "allkeys-lfu")
        got = [r.execute_command("OBJECT", "FREQ", f"k{i}") for i in left]
        assert all(g is None or g >= 198 for g in got)


@pytest.mark.parametrize("new,stock", BOTH)
@pytest.mark.parametrize("kind", ["string", "hash", "list"])
def test_to_lfu_unchanged(new, stock, kind):
    with server(new, "allkeys-lru", lru_translate="eager") as s:
        r = s.client
        restore(r, "IDLETIME", IDLES, kind)
        switch(r, "allkeys-lfu")
        assert read(r, "FREQ", N) == EXPECT
    with server(new, "allkeys-lru", lru_translate="lazy") as s:
        r = s.client
        restore(r, "IDLETIME", IDLES, kind)
        switch(r, "allkeys-lfu")
        assert all(abs(a - b) <= 1 for a, b in zip(read(r, "FREQ", N), EXPECT))


@pytest.mark.parametrize("new,stock", BOTH)
@pytest.mark.parametrize("mode", ["eager", "lazy"])
def test_old_behaviour_on_request(new, stock, mode):
    with server(new, "allkeys-lfu", lru_translate=mode, lru_translate_to_lru="yes") as s:
        r = s.client
        for i in range(N):
            r.set(f"k{i}", b"v")
        switch(r, "allkeys-lru")
        assert all(0 <= x <= 63 for x in read(r, "IDLETIME", N))
        assert max(conversions(r)) == N
