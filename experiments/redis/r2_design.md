# R2 design: translating the `lru` field on a policy change

Patch: `patches/r2-translation.diff` against Redis 8.0.6 (built by `build.sh patched`).
Written 2026-12-18, before the R2 measured run. Not reviewed by the author before the run (see
the plan's Deviations).

## Hook

`maxmemory-policy` gets an apply function (`updateMaxmemoryPolicy` in `config.c`) that calls
`lruTranslatePolicyChanged()` (`evict.c`). The server keeps `lru_fmt_lfu_current`, the format new
objects are written in (set in `initServer` from the configured policy). The handler acts only when
the new policy's `MAXMEMORY_FLAG_LFU` differs from it, so `allkeys-lru` → `volatile-lru` or →
`allkeys-random` converts nothing. If another config in the same `CONFIG SET` fails, Redis restores
the old value and calls the apply function again, which converts back.

A new modifiable config `lru-translate no|eager|lazy` (default `no`) picks the mode. With `no` the
patched server behaves like stock on a switch (checked by `tests/test_r2_patch.py`).

## Per-object format flag

`struct redisObject` had `type:4`; object types only go up to 6 (`OBJ_STREAM`), so the patch uses
`type:3` plus a 1-bit `lru_fmt_lfu`. The struct size is unchanged: no per-object memory cost.
Every write of the field sets the flag: `createObject`, `createEmbeddedStringObject`,
`initObjectLRUOrLFU`, `updateLFU`, the LRU write in `lookupKey`, `dbSetValue` (copies it with the
field) and `objectSetLRUOrLFU` (RESTORE / RDB load).

Because the flag records the format the field is actually in, repeated switches stay correct: after
LRU→LFU→LRU with no access in between, an untouched key is still in LRU format and is not
converted at all.

## Conversions

Both use the time of the switch: LRU clock `T` and LFU minutes clock `M`. The key's idle time is
read in its own format: LRU `(T − lru) mod 2^24` seconds; LFU `(M − ldt) mod 2^16` minutes × 60.

- LFU → LRU: `lru = (T − idle) mod 2^24`, with idle clamped to 2^24 − 1. Recency is kept at
  minute resolution; the counter is dropped.
- LRU → LFU: `ldt = M`, counter `= round(LFU_TRANSLATE_MAX × (1 − q))`, where `q` is the share of
  keys with a strictly smaller idle time (0 for the most recent key) and `LFU_TRANSLATE_MAX` =
  `LFU_INIT_VAL` = 5. Most recent keys get 5, the same as a new key, so a translated key never
  outranks a key created after the switch; the oldest get 0. Recency order is kept in six levels.
  The value 5 is a choice made without data; other values were not tried here. R8 (`docs/PLAN_R8.md`) later searched
  the limit and tested 15 on new seeds; the patch v4 makes it a setting, `lru-translate-max`.

## Eager

At the switch, one pass over all databases converts every object whose flag differs. For LRU→LFU it
first collects all idle times (4 bytes per key, freed after) and sorts them to get exact `q`.
Blocking time = the handler's duration, reported as INFO `lru_translate_usec`; objects converted as
`lru_translate_objects`.

## Lazy

At the switch only the reference point (`T`, `M`) is stored, plus, for LRU→LFU, a sorted sample of
idle times from 4096 keys drawn with `kvstoreDictGetFairRandomKey` (16 KiB). The field's two
readers, `estimateObjectIdleTime` and `LFUDecrAndReturn`, call `lruFieldEnsureFormat()` first, which
converts a stale object using the stored reference and the sample's `q`. This covers key access
(`updateLFU` reads through `LFUDecrAndReturn`), eviction sampling, `OBJECT FREQ/IDLETIME`,
`DEBUG OBJECT` and RDB saving. Count: INFO `lru_translate_lazy_conversions`.
An LRU write in `lookupKey` overwrites the field without reading it, which is already correct.

## Not covered

- Shared objects (`OBJ_SHARED_REFCOUNT`) are skipped, as in `initObjectLRUOrLFU`.
- Switching `lru-translate` from `lazy` to another mode while stale objects exist leaves them stale.
- Replicas: the config change is local to each server; nothing is replicated.

## Tests

`tests/test_r2_patch.py` (10 tests, run against the built binaries): exact counters after eager
LRU→LFU for strings, hashes and lists; stock and `lru-translate no` identical; eager LFU→LRU idle
within the current minute; stock LFU→LRU idle > 1 day; lazy within one counter step of exact and
counting conversions; lazy double switch leaves untouched keys exact; same-format change converts
nothing; first access after translation increments from the translated counter.

## Redis test suite

Redis's own test suite (`./runtest --clients 16`, Redis 8.0.6 tests) passed on the patched build on 2026-12-19: 3,634 tests, "All tests passed without errors!" (log: `results/r2/redis_testsuite_patched.log`). It was run from a short path on /home because the repository path makes the tests' Unix socket paths exceed the 108-character limit.
