# R8 design: the price of the ledger controller (simulation; not a result)

Simulated with the Redis-like cache of `experiments/redis/ghost` (sampled eviction, Redis LFU counters and clocks) on the
traces already used in R5d (`real`), R6a (`r6`) and R7a (`r7`), at 10% and 30% of the distinct keys, one seed. The
server is a ghost cache of the full size; the controller's ghosts follow 1/sample of the keys. Numbers: mean over cells of the
miss ratio from window 5 on, minus the better static policy of the cell, in percentage points. Scripts:
`experiments/redis/r8_design_sim1.py` and `r8_design_sim2.py`.

Check of the simulator: on the R7a traces it gives static LRU 1.52, static LFU 0.79 and the R6 ledger controller 0.21 points
behind, against 1.54, 0.87 and 0.27 measured on Redis (trace means).

## First run (sim1): other changes

```
r6 50 lru 2.288 lfu 0.226 ledger 0.101 l_s4 0.101 l_p05 0.066 l_p2 0.169 pre 0.097 pre_pick3 0.119 pre_pick5 0.121 pre_pick3_s4 0.116 pre_decay 0.156 pre_pick3_decay 0.155
r7 180 lru 1.518 lfu 0.786 ledger 0.205 l_s4 0.197 l_p05 0.148 l_p2 0.267 pre 0.211 pre_pick3 0.285 pre_pick5 0.284 pre_pick3_s4 0.288 pre_decay 0.268 pre_pick3_decay 0.295
ALL 258 lru 1.744 lfu 0.633 ledger 0.173 l_s4 0.167 l_p05 0.127 l_p2 0.228 pre 0.176 pre_pick3 0.234 pre_pick5 0.235 pre_pick3_s4 0.236 pre_decay 0.229 pre_pick3_decay 0.248
```

ledger = R6 controller (sample 8, price 0.10). l_s4: ghosts on 1/4 of the keys. l_p05, l_p2: price 0.05, 0.20. pre: ghosts sized
from the start. pick3/pick5: after the cache is full, take the policy with fewer ghost misses over the first 3 or 5 windows. decay:
the account is multiplied by 0.9 each window.

## Second run (sim2): price

```
real 28 lru 2.227 lfu 0.373 ledger 0.095 p07 0.084 p05 0.106 p03 0.160 p02 0.167 p01 0.193 s4p05 0.129 s4p03 0.149 s4p02 0.161 first02_then1 0.126 first02_then05 0.122
r6 50 lru 2.288 lfu 0.226 ledger 0.101 p07 0.082 p05 0.066 p03 0.067 p02 0.057 p01 0.056 s4p05 0.075 s4p03 0.086 s4p02 0.064 first02_then1 0.068 first02_then05 0.059
r7 180 lru 1.518 lfu 0.786 ledger 0.205 p07 0.185 p05 0.148 p03 0.247 p02 0.327 p01 0.398 s4p05 0.154 s4p03 0.264 s4p02 0.325 first02_then1 0.233 first02_then05 0.223
ALL 258 lru 1.744 lfu 0.633 ledger 0.173 p07 0.154 p05 0.127 p03 0.203 p02 0.258 p01 0.309 s4p05 0.136 s4p03 0.217 s4p02 0.256 first02_then1 0.189 first02_then05 0.180
```

pNN: price 0.NN with ghosts on 1/8 of the keys; s4pNN: on 1/4. first02_then1/05: price 0.02 for the first switch, then 0.10 or 0.05.

Choice: price 0.05, ghosts on 1/8 of the keys, start in LFU; nothing else changed.
