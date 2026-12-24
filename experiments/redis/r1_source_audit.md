# R1 step 1: source audit of Redis 8.0.6

Source: official tarball `redis-8.0.6.tar.gz`, SHA-256
`6d0a9913887a4972536f9da226f1575859c34d86354129163260a5f9c6bd4229` (matches
github.com/redis/redis-hashes). Line numbers below refer to that tarball, unpatched.
Audit written 2026-12-18. It replaces an earlier draft whose line numbers and "empirical" section
had no recorded basis.

## Question

Does `CONFIG SET maxmemory-policy` convert the per-object `lru` field when the policy moves between
an LRU-family policy and an LFU-family policy?

Answer: no. The value written under the old policy stays in place and is read under the new policy's
format until the key is next accessed or overwritten.

## The shared field

`server.h:1003` declares `unsigned lru:LRU_BITS;` with `LRU_BITS` = 24 (`server.h:993`). The two
formats:

- LRU (any policy without `MAXMEMORY_FLAG_LFU`, including `noeviction`): the LRU clock, which is
  `(mstime()/1000) & 0xFFFFFF`, i.e. seconds modulo 2^24 (`evict.c:53-55`, `LRU_CLOCK_RESOLUTION` =
  1000 ms at `server.h:995`).
- LFU: `(LFUGetTimeInMinutes() << 8) | counter`, with the high 16 bits a minutes timestamp
  (`(unixtime/60) & 65535`, `evict.c:266-268`) and the low 8 bits a logarithmic counter.

The format is chosen by the current value of `server.maxmemory_policy & MAXMEMORY_FLAG_LFU`
(`MAXMEMORY_FLAG_LFU` = 1<<1, `server.h:619`) at every place the field is written or read.

## Where the field is written

1. Object creation, `initObjectLRUOrLFU`, `object.c:33-44`: LFU format with counter `LFU_INIT_VAL`
   (= 5, `server.h:3762`) if the current policy is LFU, else `LRU_CLOCK()`.
2. Key access, `lookupKey`, `db.c:177-183`: `updateLFU(val)` under LFU, else `val->lru = LRU_CLOCK()`.
   Skipped when `LOOKUP_NOTOUCH` is set, when the client is in no-touch mode, or while a fork child
   (RDB/AOF rewrite) is active.
3. `updateLFU`, `db.c:49-53`: decays the counter with `LFUDecrAndReturn`, increments it with
   `LFULogIncr`, and writes the current minutes timestamp.
4. `objectSetLRUOrLFU`, `object.c:1424` onward, used by `RESTORE`/RDB loading with an explicit
   frequency or idle time.

## Where the policy change is applied

`config.c:3155`:

```c
createEnumConfig("maxmemory-policy", NULL, MODIFIABLE_CONFIG, maxmemory_policy_enum,
                 server.maxmemory_policy, MAXMEMORY_NO_EVICTION, NULL, NULL),
```

The last argument is the apply function, and it is `NULL`. `CONFIG SET` therefore stores the new
enum value in `server.maxmemory_policy` and does nothing else. No code path walks the keyspace on a
policy change.

## Redis documents the effect

Both `OBJECT IDLETIME` (`object.c:1499-1502`) and `OBJECT FREQ` (`object.c:1507-1510`) refuse to run
under the "wrong" policy family, and their error text says: "Please note that when switching between
policies at runtime LRU and LFU data will take some time to adjust." The lack of conversion is a
known, accepted behaviour. The paper must not present it as a discovery; what is new is measuring its
effect and testing a conversion.

## Stale state clears on access

Because of write path 2, any key that is read or written after the switch gets a field in the new
format. Only keys not touched since the switch keep stale values. For a workload with a hot set, the
hot keys are corrected within a few accesses, and the stale values matter mainly for (a) cold keys
and (b) how cold keys rank against hot keys and new keys in eviction sampling. R1 step 3 measures
this.

`OBJECT FREQ` and `OBJECT IDLETIME` use `objectCommandLookup` (`object.c:1456-1458`), which passes
`LOOKUP_NOTOUCH|LOOKUP_NONOTIFY`, so reading them does not change the field. The probe relies on this.

## Predictions for the probe (R1 step 2)

These follow from the code. The probe checks them.

### LRU → LFU

A key last accessed at Unix second `s` holds `lru = s mod 2^24`. Read as LFU:

- `ldt = lru >> 8 = (s >> 8) mod 2^16` (units of 256 s, not minutes)
- `counter = lru & 255 = s mod 256` (unrelated to access count)

`OBJECT FREQ` returns `LFUDecrAndReturn` (`evict.c:302-309`): with the default `lfu-decay-time` 1
(`config.c:3182`), it subtracts `LFUTimeElapsed(ldt)` (`evict.c:274-278`) from the counter, floored at 0.
Here "elapsed" compares a minutes clock with a 256-second clock, so its value depends on the date, not
on the key's history. It drifts by about 0.0128 per second and wraps every ~59.4 days; it is below
255 for about 5.5 hours in each cycle. At the time of writing (Unix 1797627391) the computed elapsed
value was 875.

Prediction: outside that window, `OBJECT FREQ` is 0 for every stale key, so the reported values carry
no information and rank correlation with true access counts is undefined (constant output). Inside
the window it would be `max(0, (s mod 256) − E)`, which depends on the second of last access, not on
frequency.

Eviction consequence (`evict.c:155-163`, score `255 − LFUDecrAndReturn`): stale keys all score as
least frequent. A stale key on its first access goes 0 → 1 (`LFULogIncr`, `evict.c:282-290`: the
increment probability is 1 while the counter is below `LFU_INIT_VAL`), and reaches 5 after five
accesses. Any key created after the switch starts at 5. So after LRU→LFU, new keys outrank old hot
keys until those have been accessed about five times.

### LFU → LRU

A key whose last LFU update was at minute `m` with counter `c` holds `lru = ((m mod 2^16) << 8) | c`.
`estimateObjectIdleTime` (`evict.c:73-81`) computes `(LRU_CLOCK() − lru) mod 2^24` seconds.

Prediction:

- The absolute idle time is meaningless. At the time of writing it came to about 1.66×10^7 s
  (~192 days) for any key.
- The ordering is not random. Keys last touched in a later minute have a larger `lru` (by 256 per
  minute) and so a smaller reported idle time, which keeps minute-level recency order (barring a wrap
  of the 2^24 clock between the values). Within the same minute, a higher counter gives a smaller
  idle time, so ties are broken by frequency.
- Every key accessed after the switch gets the true `LRU_CLOCK()` and a small idle time, so all stale
  keys rank as older than every key touched after the switch.

So LFU→LRU loses recency inside each minute and replaces it with frequency, but it keeps a coarse
ordering. LRU→LFU loses the information entirely. The probe should show a sharp asymmetry between the
two directions.

## Consequences for R2

A conversion has to do what the code above does not:

- LFU→LRU: `lru = (LRU_CLOCK() − LFUTimeElapsed(ldt) × 60) mod 2^24`. This recovers recency at minute
  resolution. The counter is lost, which is acceptable for an LRU target.
- LRU→LFU: `ldt = LFUGetTimeInMinutes()` and a counter derived from recency (the plan says from
  recency rank). The exact mapping is a design choice for `r2_design.md`.
- Skip shared objects (`OBJ_SHARED_REFCOUNT`, as `initObjectLRUOrLFU` does), cover all value types and
  databases, and act only when `MAXMEMORY_FLAG_LFU` changes.
