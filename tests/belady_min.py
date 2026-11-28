#!/usr/bin/env python3
"""Belady MIN (offline optimal fixed-cache) miss-ratio computation.
NOT a switching oracle; fixed cache, complete future knowledge.
"""
from __future__ import annotations
import argparse, csv, heapq, os
from array import array

def read_trace(path):
    with open(path, 'rb') as f:
        data = f.read()
    if len(data) % 4 != 0:
        raise ValueError(f'trace size not multiple of 4: {path}')
    a = array('I')
    a.frombytes(data)
    if os.sys.byteorder != 'little':
        a.byteswap()
    return a

def belady_misses(refs, cap, warmup=0):
    n = len(refs)
    # next occurrence
    nxt = array('I', [n] * n)
    last = {}
    for i in range(n - 1, -1, -1):
        p = refs[i]
        nxt[i] = last.get(p, n)
        last[p] = i
    cache = {}  # page -> current next use index
    # max-heap by next use; heap items (-next_use, page)
    heap = []
    misses = 0
    eval_misses = 0
    for i, p in enumerate(refs):
        nu = nxt[i]
        is_eval = i >= warmup
        if p in cache:
            cache[p] = nu
            heapq.heappush(heap, (-nu, p))
            continue
        misses += 1
        if is_eval:
            eval_misses += 1
        if cap <= 0:
            continue
        if len(cache) < cap:
            cache[p] = nu
            heapq.heappush(heap, (-nu, p))
        else:
            # evict farthest future
            while heap:
                neg_nu, ep = heapq.heappop(heap)
                cur = cache.get(ep)
                if cur is None:
                    continue
                if -neg_nu != cur:
                    continue
                del cache[ep]
                break
            cache[p] = nu
            heapq.heappush(heap, (-nu, p))
    if warmup > 0:
        return eval_misses, misses
    return misses

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--trace', required=True)
    ap.add_argument('--cap', type=int, required=True)
    ap.add_argument('--warmup', type=int, default=0)
    args = ap.parse_args()
    refs = read_trace(args.trace)
    res = belady_misses(refs, args.cap, warmup=args.warmup)
    if args.warmup > 0:
        eval_misses, total_misses = res
        eval_refs = len(refs) - args.warmup
        print(f'eval_misses={eval_misses} eval_refs={eval_refs} mr={eval_misses/eval_refs:.9f} total_misses={total_misses} total_refs={len(refs)}')
    else:
        misses = res
        print(f'misses={misses} refs={len(refs)} mr={misses/len(refs):.9f}')

if __name__ == '__main__':
    main()
