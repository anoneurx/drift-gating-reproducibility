import re, csv, json, math
from pathlib import Path

root = Path('.')
# Numbers may live in the main text or, after the 2026-12-10 restructure, in the supplement.
tex = (root/'drift_gating_latex_source/main_acmart.tex').read_text() + '\n' + (root/'supplement/supplement.tex').read_text()
# key numbers that must appear and be sourced
checks = [
    ('0.0089', 'global-best-static-to-oracle gap'),
    ('0.0868', 'Belady MIN gap'),
    ('69.4\\%', 'per-trace share'),
    ('11.8\\%', 'per-pair static share'),
    ('18.8\\%', 'within-trace share'),
    ('0.0034', 'state-aware mean gain beta=0'),
    ('0.0013', 'state-aware mean gain beta=1'),
    ('0.5166', 'S3-FIFO mean'),
    ('0.5151', 'CAR mean'),
    ('0.023', 'MDE/power'),
    ('45.1\\%', 'ContShadow top-1 agreement (=1-54.9%; details in supplement)'),
    ('52.8\\%', 'FullShadow top-1 agreement (=1-47.2%)'),
    ('4{,}770', 'ContShadow evals count'),
    ('4{,}794', 'FullShadow evals count'),
    ('852 positive post-switch divergences', 'calibrated positive count'),
    ('We evaluate 17 pre-specified online switching controllers', 'controller accounting (protocol ab5841c)'),
    ('$93/264$', 'controller6 live worse than replay (state_aware.csv)'),
    ('the largest improvement compatible with the data is $0.0027$', 'T1 non-superiority family-macro (17 primary)'),
    ('$0.0269$ family-macro, $0.0347$ pair-weighted', 'T1 smallest upper bounds (17 primary)'),
    ('$+1{,}094$', 'extra misses per switched window'),
]
bad = [
    ('850 positive post-switch divergences', 'calibrated positive count before the correction'),
    ('849 positive post-switch divergences', 'stale calibrated positive count'),
    ('1{,}211', 'stale extra-miss count'),
    ('1{,}213', 'extra-miss count before the access-count correction'),
    ('@CS', 'unfilled placeholder'),
    ('$89/264$', 'case-study P2 count before the correction'),
    ('$130/159$', 'held-out P2 count of the first run'),
    ('can rule out large regressions', 'removed MDE wording'),
    ('P1--P6', 'stale six-step protocol label'),
    ('19 pre-specified', 'stale controller count (protocol lists 17)'),
    ('TODO(', 'unfilled placeholder'),
    ('PLACEHOLDER', 'unfilled placeholder'),
    ('m=19', 'stale Holm family size'),
]
ok=True
for needle,label in checks:
    found = needle in tex
    print(('OK' if found else 'MISS') + '\t' + label + '\t' + needle)
    if not found: ok=False
for needle,label in bad:
    found = needle in tex
    print(('BAD' if found else 'OK') + '\t' + label + '\t' + needle)
    if found: ok=False

# verify shadow numbers from raw
import pandas as pd
df=pd.read_csv('results/raw/shadow_ranking.csv')
for mode in ['ContShadow-0.2C','FullShadow-1.0C']:
    g=df[df['mode']==mode]
    agree=g['top1_agree'].sum(); evals=g['evals'].sum()
    print(f'RAW\t{mode}\tagree={agree}\tevals={evals}\tagree_pct={agree/evals:.4f}\tmismatch_pct={1-agree/evals:.4f}')

# verify finesweep numbers cited
fs=pd.read_csv('results/raw/finesweep.csv')
sub=fs[(fs['cap_frac'].isin([0.01,0.05,0.10])) & (fs['window'].isin([5000,10000,50000]))]
for w in [5000,10000,50000]:
    for cf in [0.0,0.1,0.5]:
        s=sub[(sub['window']==w)&(sub['cost_frac']==cf)]
        clears=(s['net_gain_vs_best']>=0.02).sum()
        print(f'RAW\tfinesweep\tW={w}\tcf={cf}\tn={len(s)}\tclears={clears}\tmax={s["net_gain_vs_best"].max():.4f}')

# verify shadow ablation
sa=pd.read_csv('results/raw/shadow_ablation.csv')
sub=sa[(sa['cap_frac'].isin([0.01,0.05,0.10]))&(sa['window']==50000)]
for c in ['PersistentShadow','S3-FIFO-static?']:
    pass
s3 = pd.read_csv('results/raw/controllers.csv')
s3 = s3[(s3['cap_frac'].isin([0.01,0.05,0.10]))&(s3['window']==50000)&(s3['controller']=='S3-FIFO')]
ps=sub[sub['controller']=='PersistentShadow']
print(f'RAW\tPersistentShadow\tmean_miss={ps["miss_ratio"].mean():.6f}\tdelta_vs_s3={(ps["miss_ratio"]-ps["s3fifo_miss_ratio"]).mean():.6f}\tn={len(ps)}')
print(f'RAW\tS3FIFO_controllers\tmean_miss={s3["miss_ratio"].mean():.6f}\tn={len(s3)}')


# Phase 2 (PREREG_ADDENDUM_REALSYSTEM.md): every number below is formatted from the result JSON and must appear in the paper.
def _f(x, sign=False): return (f"{x:+.4f}" if sign else f"{x:.4f}")
def _ci(c): return f"[{c[0]:.4f}, {c[1]:.4f}]"
R = json.load(open('results/redis_study/summary.json'))
Bz = json.load(open('results/bytesim/summary.json'))
U2 = json.load(open('results/holdout/published_claims2.json'))
S2 = json.load(open('results/holdout/published_claims2_sized.json'))
ph2 = []
for k, lab in (('RS1_live_minus_replay', 'RS1'), ('RS2_live_minus_replay_on_B', 'RS2'), ('RS3_gain_best_static_minus_live', 'RS3')):
    t = R[k]['trace_cluster']; st = R[k]['stratum_cluster_sensitivity']
    ph2 += [(f"${_f(t['mean'], True)}$ ${_ci((t['ci_low'], t['ci_high']))}$ (${_ci((st['ci_low'], st['ci_high']))}$)", lab)]
for k, lab in (('BH1_live_minus_replay_bmr', 'BH1'), ('BH2_beam_gain_bmr', 'BH2')):
    t = Bz[k]['trace_cluster']; st = Bz[k]['stratum_cluster_sensitivity']
    ph2 += [(f"${_f(t['mean'], k.startswith('BH1'))}$ ${_ci((t['ci_low'], t['ci_high']))}$ (${_ci((st['ci_low'], st['ci_high']))}$)", lab)]
c = R['RS1_live_minus_replay']['counts']; ph2 += [(f"live worse on {c['live_worse']}, better on {c['live_better']}", 'RS1 counts')]
c = Bz['BH1_live_minus_replay_bmr']['counts']; ph2 += [(f"live worse on {c['live_worse']}, better on {c['live_better']}", 'BH1 counts')]
r4 = R['RS4_noise_floor']; ph2 += [(f"mean ${r4['noise_gain']['mean']:.4f}$, max ${r4['noise_gain_max']:.4f}$", 'RS4 noise gain')]
ph2 += [(f"{100*Bz['descriptive']['share_best_static_differs_bmr_vs_omr']:.1f}\\%", 'byte vs object best-static share')]
names = {'s3fifo': 'S3-FIFO', 'sieve': 'SIEVE', 'arc': 'ARC', 'lru': 'LRU', 'wtinyLFU': 'W-TinyLFU'}
def _cell(v):
    lo, hi = v['trace_cluster_ci']; star = '$^{\\ast}$' if v['claim_supported_cluster'] else ''
    return f"${v['mean']:+.4f}${star} $[{lo:+.4f}, {hi:+.4f}]$"
for k in ['s3fifo_minus_lru', 's3fifo_minus_wtinyLFU', 's3fifo_minus_arc', 'sieve_minus_lru', 'sieve_minus_arc']:
    a, b = k.split('_minus_')
    ph2 += [(f"{names[a]} $-$ {names[b]} & {_cell(U2[k])} & {_cell(S2['omr'][k])} & {_cell(S2['bmr'][k])}", f'claims2 row {k}')]
v = S2['bmr']['sieve_minus_arc']
ph2 += [(f"${_ci(v['naive_pair_ci']).replace('[', '[').replace(', ', ', ')}$".replace(f"{v['naive_pair_ci'][0]:.4f}", f"{v['naive_pair_ci'][0]:.4f}"), 'P5 flip naive CI (sieve-arc bmr)'),
        (f"${_ci(v['trace_cluster_ci'])}$", 'P5 flip cluster CI'), (f"${_ci(v['stratum_cluster_ci'])}$", 'P5 flip stratum CI')]
for needle, label in ph2:
    found = needle in tex
    print(('OK' if found else 'MISS') + '\tphase2 ' + label + '\t' + needle[:90])
    if not found: ok = False


# Review fixes (2026-12-10 night): numbers formatted from the exploratory JSONs.
EL = json.load(open('results/holdout/exploratory_lcs_s3fifo_baseline.json'))
EM = json.load(open('results/exploratory_margin_sensitivity.json'))
EF = json.load(open('results/bytesim/exploratory_floor.json'))
fg = EF['floored_gain']
rv = [(f"${fg['mean']:.4f}$ $[{fg['ci_low']:.4f}, {fg['ci_high']:.4f}]$", 'P6 byte gain with fallback'),
      (f"happened on {EF['beam_below_static_pairs']} pairs", 'beam below static count'),
      (f"at most ${EM['upper_bounds']['HC2']:.4f}$", 'margin: HC2 upper bound'),
      (f"at most ${EM['upper_bounds']['BH2_floored']:.4f}$", 'margin: P6 byte upper bound'),
      (f"${100*EM['rows']['0.005']['RS4 share same-policy noise gain >= d (<=5%)']:.1f}\\%$ of pairs", 'margin: RS4 at 0.005')]
assert EL['modern6']['baseline_libcachesim']['non_superior_at_0.005'] == 17
assert not EM['rows']['0.005']['HC2 beam gain upper CI < d'] and all(v is True or v == 0.0 for k, v in EM['rows']['0.01'].items())
for needle, label in rv:
    found = needle in tex
    print(('OK' if found else 'MISS') + '\treview ' + label + '\t' + needle[:80])
    if not found: ok = False


# Second review: CAR diagnosis and HC4 without CAR.
import pandas as _pd
_c = _pd.read_csv('tests/external_validation/car_diff_diagnosis.csv')
_d1, _d2 = _c.ours_sim - _c.model_paper, _c.lcs_sim - _c.model_paper
_h = json.load(open('results/lcs_primary/holdout/summary.json'))['modern5']['HC4']['T_minus_S']['trace_cluster']
for needle, label in ((f"${_d1.mean():+.4f}$ on average (at most ${_d1.abs().max():.4f}$)", 'CAR ours vs published'),
                      (f"by ${_d2.mean():+.4f}$ (at most ${_d2.abs().max():.4f}$)", 'CAR lcs vs published'),
                      (f"${_h['mean']:.4f}$ $[{_h['ci_low']:.4f}, {_h['ci_high']:.4f}]$ still excludes 0", 'HC4 without CAR')):
    found = needle in tex
    print(('OK' if found else 'MISS') + '\treview2 ' + label + '\t' + needle[:80])
    if not found: ok = False

# Supervisor round 5 (2026-12-13): headline numbers, formatted from the final result files.
HO = json.load(open('results/lcs_primary/holdout/summary.json'))
MP = json.load(open('results/reproduced_statistics/case_study_numbers.json'))
_p = _pd.read_csv('results/planted_control_v2/planted_v2.csv')
_ab = _p[(_p.pool == 'modern6') & (_p.window == 50000) & (_p.types == 'AB') & (_p.K >= 3)].p6_gain
V3 = json.load(open('results/planted_control_v3/summary.json'))
h1 = HO['HC1_live_vs_replay_modern6']['trace_cluster']; h2 = HO['HC2_beam_gain_modern6']['trace_cluster']
c6 = MP['controller6_b0_B4']
_n = round(159 * json.load(open('results/material_pairs/summary_lcs.json'))['holdout_shares_trace_cluster']['modern6']['abs_ge_0.02']['share'])
r5 = [(f'{_n} of 159 pairs', 'headline: pairs with |live - replay| >= delta'),
      (f"$+{h1['mean']:.4f}$", 'HC1 mean error'), (f"${h2['mean']:.4f}$", 'HC2 mean gain'),
      (f"${_ab.min():.3f}$--${_ab.max():.3f}$", 'planted v2 unplanned gains'),
      (f"${c6['live_worse']}/264$", 'case-study P2 count'),
      (f"$+{c6['live_minus_replay'][0]:.4f}$", 'case-study P2 mean error'),
      (f"${c6['max_gain'][0]:.4f}$", 'case-study largest P6 gain')]
for needle, label in r5:
    found = needle in tex
    print(('OK' if found else 'MISS') + '\tround5 ' + label + '\t' + needle)
    if not found: ok = False
def _walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ('pass', 'passed'): yield v
            yield from _walk(v)
_v = list(_walk(V3)); print(('OK' if _v and all(_v) else 'MISS') + f'\tround5 planted v3: {sum(map(bool, _v))}/{len(_v)} criteria pass')
ok = ok and bool(_v) and all(_v)

print('OVERALL','OK' if ok else 'MISS')
