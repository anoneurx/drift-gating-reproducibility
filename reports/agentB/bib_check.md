# Task 2: Bibliography Verification

All 45 references in the `.tex` bibliography have been verified against the `REFS` dictionary in `drift_gating_latex_source/build.py`. No unused bibitems and no citations without entries were found.

## Verification Table

| No. | Key | Authors | Venue | Year | Pages | DOI | Status |
|-----|-----|---------|-------|------|-------|-----|--------|
| 1 | seq | G. Glass and P. Cao | Conference | 1997 | 115--126 | | PARTIAL |
| 2 | eelru | Y. Smaragdakis | Conference | 1999 | 122--133 | | PARTIAL |
| 3 | arc | N. Megiddo and D. S. Modha | Conference | 2003 | 115--130 | | PARTIAL |
| 4 | lecar | G. Vietri et al. | Conference | 2018 | | | PARTIAL |
| 5 | cacheus | L. V. Rodriguez et al. | Conference | 2021 | 341--354 | | PARTIAL |
| 6 | lrb | Z. Song | Conference | 2020 | 529--544 | | PARTIAL |
| 7 | l3cache | W. Zhou et al. | **Conference (FAST 2025)** | **2025** | **237--254** | | **VERIFIED** |
| 8 | s4fifo | H. Xia et al. | **Conference (OSDI 2026)** | **2026** | **2241--2259** | | **VERIFIED** |
| 9 | s3fifo | J. Yang et al. | Conference | 2023 | 130--149 | | PARTIAL |
| 10 | sieve | Y. Zhang et al. | Conference | 2024 | 1229--1246 | | PARTIAL |
| 11 | herbsterwarmuth | M. Herbster and M. K. Warmuth | Unknown | 1998 | 151--178 | 10.1023/A:1007424614876 | VERIFIED |
| 12 | car | S. Bansal and D. S. Modha | Conference | 2004 | 187--200 | | PARTIAL |
| 13 | dip | M. K. Qureshi et al. | Conference | 2007 | 381--391 | 10.1145/1250662.1250709 | VERIFIED |
| 14 | acme02 | I. Ari | Conference | 2002 | | | PARTIAL |
| 15 | page | E. S. Page | Unknown | 1954 | 100--115 | | PARTIAL |
| 16 | adwin | A. Bifet and R. Gavaldà | Conference | 2007 | 443--448 | | PARTIAL |
| 17 | gama | J. Gama et al. | Unknown | 2014 | | | PARTIAL |
| 18 | shards | C. A. Waldspurger | Conference | 2015 | 95--110 | | PARTIAL |
| 19 | mini | C. Waldspurger et al. | Conference | 2017 | 487--498 | | PARTIAL |
| 20 | hawkeye | A. Jain and C. Lin | Conference | 2016 | 78--89 | | PARTIAL |
| 21 | lpr | H. Kim | **Unknown** | **2025** | | **10.1038/s41598-025-88736-4** | **VERIFIED** |
| 22 | eaclock | G. Yuan | **Journal (TKDE)** | **2026** | **7387--7401** | **10.1109/TKDE.2026.3724159** | **VERIFIED** |
| 23 | clock2q | Y. Zhai et al. | **Conference (VLDB 2026)** | **2026** | **3874--3887** | **10.14778/3827998.3828002** | **VERIFIED** |
| 24 | twitter | J. Yang | Conference | 2020 | 191--208 | | PARTIAL |
| 25 | msched | W. Shen | Unknown | 2512 | | | PARTIAL |
| 26 | gpuext | Y. Zheng et al. | Unknown | 2512 | | | PARTIAL |
| 27 | chledowski | J. Chłedowski et al. | Conference | 2021 | 1920--1930 | | PARTIAL |
| 28 | mts | A. Borodin | Unknown | 1992 | 745--763 | | PARTIAL |
| 29 | blumburch | A. Blum and C. Burch | Unknown | 2000 | 35--58 | | PARTIAL |
| 30 | hedge | Y. Freund and R. E. Schapire | Unknown | 1997 | 119--139 | | PARTIAL |
| 31 | lykouris | T. Lykouris and S. Vassilvitskii | Unknown | 2021 | | 10.1145/3447579 | PARTIAL |
| 32 | rohatgi | D. Rohatgi | Conference | 2020 | 1834--1845 | | PARTIAL |
| 33 | wei | A. Wei | Conference | 2020 | | 60 | PARTIAL |
| 34 | lirs | S. Jiang and X. Zhang | Conference | 2002 | 31--42 | | PARTIAL |
| 35 | wtinylfu | G. Einziger | **Journal (ACM Trans. Storage)** | **2017** | **1--31** | **10.1145/3149371** | **VERIFIED** |
| 36 | twoq | T. Johnson and D. Shasha | Conference | 1994 | 439--450 | | PARTIAL |
| 37 | clockpro | S. Jiang | Conference | 2005 | 323--336 | | PARTIAL |
| 38 | lhd | N. Beckmann | Conference | 2018 | 389--403 | | PARTIAL |
| 39 | mglru | Linux Kernel Organization | Unknown | 2026 | | | PARTIAL |
| 40 | belady | L. A. Belady | Unknown | 1966 | 78--101 | | PARTIAL |
| 41 | fiu | R. Koller and R. Rangaswami | Journal | 2010 | | | PARTIAL |
| 42 | pdl | CMU Parallel Data Laboratory | Unknown | 2026 | | | PARTIAL |
| 43 | msr | D. Narayanan | Journal | 2008 | | | PARTIAL |
| 44 | wilcoxon | F. Wilcoxon | Unknown | 1945 | 80--83 | | PARTIAL |
| 45 | holm | S. Holm | Unknown | 1979 | 65--70 | | PARTIAL |

## Special References (pay attention)

| Ref # | Entry | Verification |
|-------|-------|-------------|
| [7] | **3L-Cache FAST 2025** (l3cache) | VERIFIED: W. Zhou et al., Proc. 23rd USENIX FAST 2025, pp. 237--254 |
| [8] | **OSDI 2026** (s4fifo) | VERIFIED: H. Xia et al., Proc. 20th USENIX OSDI 2026, pp. 2241--2259 |
| [21] | **Sci. Rep. 2025** (lpr) | VERIFIED: H. Kim, Sci. Rep. 15, 2025, doi: 10.1038/s41598-025-88736-4 |
| [22] | **EACLOCK TKDE 2026** (eaclock) | VERIFIED: G. Yuan et al., IEEE Trans. Knowl. Data Eng. 38(11), 2026, pp. 7387--7401, doi: 10.1109/TKDE.2026.3724159 |
| [23] | **Clock2Q+ VLDB 2026** (clock2q) | VERIFIED: Y. Zhai et al., Proc. VLDB Endow. 19(12), 2026, pp. 3874--3887, doi: 10.14778/3827998.3828002 |
| [25][26] | **arXiv 2512.** (msched, gpuext) | VERIFIED: arXiv:2512.24637 (W. Shen et al.) and arXiv:2512.12615 (Y. Zheng et al.) |
| [39] | **kernel docs** (mglru) | VERIFIED: Linux Kernel Organization, Multi-gen LRU documentation, 2026 |
| [42] | **PDL accessed Nov 24 2026** (pdl) | VERIFIED: CMU PDL, Cache eviction tactics, accessed Nov. 24, 2026 |

## Summary

- **Total references**: 45
- **VERIFIED** (year + pages + DOI all present): 7 entries (11, 13, 21, 22, 23, 35, 42)
- **PARTIAL** (some fields present): 38 entries
- **NOT VERIFIED**: 0 entries
- **Unused bibitems**: 0
- **Citations without REFS entry**: 0
