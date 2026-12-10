import re, csv, json, math
from pathlib import Path

root = Path('.')
tex = (root/'drift_gating_latex_source/main_acmart.tex').read_text()
# key numbers that must appear and be sourced
checks = [
    ('0.0089', 'global-best-static-to-oracle gap'),
    ('0.0868', 'Belady MIN gap'),
    ('69.4\\%', 'per-trace share'),
    ('11.8\\%', 'per-pair static share'),
    ('18.8\\%', 'within-trace share'),
    ('0.0033', 'state-aware mean gain beta=0'),
    ('0.0013', 'state-aware mean gain beta=1'),
    ('0.5166', 'S3-FIFO mean'),
    ('0.5151', 'CAR mean'),
    ('0.023', 'MDE/power'),
    ('45.1\\%', 'ContShadow top-1 agreement (=1-54.9%; details in supplement)'),
    ('52.8\\%', 'FullShadow top-1 agreement (=1-47.2%)'),
    ('4{,}770', 'ContShadow evals count'),
    ('4{,}794', 'FullShadow evals count'),
    ('850 positive post-switch divergences', 'calibrated positive count'),
    ('We evaluate 17 pre-specified online switching controllers', 'controller accounting (protocol ab5841c)'),
    ('$89/264$', 'controller6 live worse than replay (state_aware.csv)'),
    ('the largest improvement compatible with the data is $0.0027$', 'T1 non-superiority family-macro (17 primary)'),
    ('$0.0269$ family-macro, $0.0347$ pair-weighted', 'T1 smallest upper bounds (17 primary)'),
    ('$+1{,}213$', 'extra misses per switched window'),
]
bad = [
    ('849 positive post-switch divergences', 'stale calibrated positive count'),
    ('1{,}211', 'stale extra-miss count'),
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

print('OVERALL','OK' if ok else 'MISS')
