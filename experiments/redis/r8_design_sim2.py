"""R8 design simulation on traces already used (R5d, R6a, R7a); not a result (docs/PLAN_R8.md, docs/r8_design/controller.md).
Usage: python experiments/redis/r8_design_sim2.py"""
import os, sys, json, itertools, numpy as np
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from experiments.redis.ghost import Ghost
R = ROOT + '/experiments/redis/traces/'
W = 20000

def traces():
    out = []
    for d, f in (('real', '../../../results/r5/trace_selection.json'), ('r6', 'r6/selection.json'), ('r7', 'r7/selection.json')):
        s = json.load(open(R + f))
        out += [(d, c['trace']) for c in s['candidates'] if c['selected']]
    return out

def ctl(win, cap, nid, start, v, seed=1):
    s = v['sample']
    srv = Ghost(cap, start, nid, seed); cur = start
    gs = [Ghost(max(1, cap // s) if v.get('presize') else nid, p, nid, seed + 9) for p in (0, 1)]
    A = 0.0; full = False; tot = 0; sw = 0; cum = np.zeros(2); decided = not v.get('pick')
    for i, w in enumerate(win):
        t = 1000. + i
        x, _ = srv.run(w, t, W)
        if i >= 5: tot += x
        m = np.array([g.run(w, t, W, s)[0] * s for g in gs], float)
        if not full and len(srv) >= cap * 0.99:
            full = True
            if not v.get('presize'):
                for g in gs: g.set_capacity(max(1, cap // s), t + 1)
            continue
        if not full: 
            cum += m; continue
        if not decided:
            cum += m; 
            if i >= v['pick']:
                decided = True
                b = int(np.argmin(cum))
                if b != cur: cur = b; srv.switch(cur, t + 1); sw += 1
            continue
        A = max(0.0, A * v.get('decay', 1.0) + m[cur] - m[1 - cur])
        if A > (v['first'] if (sw == 0 and 'first' in v) else v['price']) * cap:
            cur = 1 - cur; srv.switch(cur, t + 1); A = 0.0; sw += 1
    return tot, sw

VARIANTS = {
 'ledger': dict(sample=8, price=.1),
 'p07': dict(sample=8, price=.07), 'p05': dict(sample=8, price=.05), 'p03': dict(sample=8, price=.03),
 'p02': dict(sample=8, price=.02), 'p01': dict(sample=8, price=.01),
 's4p05': dict(sample=4, price=.05), 's4p03': dict(sample=4, price=.03), 's4p02': dict(sample=4, price=.02),
 'first02_then1': dict(sample=8, price=.1, first=.02), 'first02_then05': dict(sample=8, price=.05, first=.02),
}

def job(a):
    d, name, f = a
    ids = np.load(R + d + '/' + name + '.npy').astype(np.int32)
    n = len(ids) // W; win = [ids[i*W:(i+1)*W] for i in range(n)]; nid = int(ids.max()) + 1
    cap = int(f * len(np.unique(ids)))
    st = {}
    for p in (0, 1):
        g = Ghost(cap, p, nid, 1); st[p] = sum(g.run(win[i], 1000.+i, W)[0] for i in range(n) if True) - sum(0 for _ in [])
    # static misses windows 5+
    st = {}
    for p in (0, 1):
        g = Ghost(cap, p, nid, 1); tot = 0
        for i in range(n):
            x, _ = g.run(win[i], 1000.+i, W)
            if i >= 5: tot += x
        st[p] = tot
    res = {'lru': st[0], 'lfu': st[1], 'n': W * (n - 5)}
    for k, v in VARIANTS.items():
        res[k] = ctl(win, cap, nid, 1, v)
    return d, name, f, res

if __name__ == '__main__':
    J = [(d, t, f) for d, t in traces() for f in (.1, .3)]
    with ProcessPoolExecutor(6) as ex: R_ = list(ex.map(job, J))
    json.dump(R_, open(os.environ.get('TMPDIR', '/tmp') + '/r8_sim2.json', 'w'))
    for grp in ('real', 'r6', 'r7', None):
        Q = [r for d, _, _, r in R_ if grp is None or d == grp]
        reg = lambda k: np.mean([100 * ((r[k][0] if isinstance(r[k], (list, tuple)) else r[k]) - min(r['lru'], r['lfu'])) / r['n'] for r in Q])
        print(grp or 'ALL', len(Q), 'lru %.3f lfu %.3f' % (reg('lru'), reg('lfu')), ' '.join('%s %.3f' % (k, reg(k)) for k in VARIANTS))
