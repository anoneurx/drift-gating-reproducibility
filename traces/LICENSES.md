# Trace License Documentation

This file documents the redistribution status and licenses for all traces used in
"When Does Policy Switching Beat the Best Static Policy? A Reproducible Headroom Study"
(ACM Transactions on Storage submission).

---

## 📜 CMU Parallel Data Laboratory (PDL) Traces — Non-Commercial Research License

**Source**: `https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/`
**Copyright**: Authors retain rights; provided for "timely dissemination of scholarly
and technical work on a non-commercial basis" (see `https://pdl.cmu.edu/Publications/copyright.shtml`)

### Applicable Families (6 traces):

| Family | Upstream Citation | Redistribution Status |
|--------|-------------------|----------------------|
| **Twitter** | Yang et al., OSDI 20 — "A large scale analysis of hundreds of in-memory cache clusters at Twitter" | ✅ **Research use only** — obtain `.zst` directly from CMU PDL. Do not mirror or redistribute converted `.bin` files. |
| **CloudPhysics** | Yang et al., OSDI 20 (same dataset) | ✅ **Research use only** — obtain `.zst` directly from CMU PDL. Do not mirror or redistribute converted `.bin` files. |
| **MSR Cambridge** | CMU PDL dataset | ✅ **Research use only** — obtain `.zst` directly from CMU PDL. Do not mirror or redistribute converted `.bin` files. |
| **Alibaba** | CMU PDL dataset | ✅ **Research use only** — obtain `.zst` directly from CMU PDL. Do not mirror or redistribute converted `.bin` files. |
| **Tencent** | CMU PDL dataset | ✅ **Research use only** — obtain `.zst` directly from CMU PDL. Do not mirror or redistribute converted `.bin` files. |
| **metaCDN** | CMU PDL dataset (meta_reag, meta_rnha, meta_rprn) | ✅ **Research use only** — obtain `.zst` directly from CMU PDL. Do not mirror or redistribute converted `.bin` files. |

### License Terms (per author/copyright notice):

- ✅ **Permitted**: Use traces for personal/non-commercial research, academic publication, and reproducibility within the downloading research group.
- ❌ **Prohibited**: Mirroring, redistribution (including via GitHub, Zenodo, or other repositories), commercial use, or inclusion in any distribution bundle without explicit written permission from CMU PDL and/or original trace authors.
- ⚠️ **Converted `.bin` files**: The `.bin` files in this repository are converted from the original `.zst` format (stripping timestamps, object sizes, and next-access vtime). These are **derived works** subject to the same non-commercial redistribution restrictions.
- 📧 **Permission requests**: Contact PDL at `contact-pdl@ece.cmu.edu` or the individual authors cited in each trace's `README`.

### Attribution Requirements:

When using these traces in publications, include the following attribution:

```
Trace data obtained from CMU Parallel Data Laboratory cacheDatasets
(https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/).
Original traces are zstd-compressed 24-byte records:
  {uint32 timestamp, uint64 obj_id, uint32 obj_size, int64 next_access_vtime}.
Redistribution permitted for non-commercial research only;
see https://pdl.cmu.edu/Publications/copyright.shtml for full terms.
```

---

## 📦 In-Repository Traces — MIT License

The following trace families are distributed under the **MIT license** of this repository:

| Family | Count | Location | License |
|--------|-------|----------|---------|
| **Instrumented kernels** (`bfs`, `dfs`, `sqlite`, `redis`, …) | 60 | `traces_real/` | MIT (this repo) |
| **Real-app page-level traces** (`git_repo`, `npm_install`, …) | 10 | `reproduction/app_traces/bins/` | MIT (this repo) |

These traces were captured locally via `tracer/pc_trace.c` (`LD_PRELOAD` interposition) and are fully redistributable.

---

## 🌐 FIU WebSearch Traces

| Family | Source | URL | Redistribution |
|--------|--------|-----|----------------|
| `homes`, `ikki`, `madmax`, `online`, `topgun`, `webresearch` | Koller & Rangaswami 2010 | `https://ftp.pdl.cmu.edu/pub/datasets/twemcacheWorkload/cacheDatasets/` | ❌ **Non-commercial academic terms** — do not mirror without upstream permission |

**Note**: FIU traces are verified via `traces/SHA256SUMS` but must be obtained separately by the researcher. They are **not included** in this repository.

---

## 📄 Citation for Each Trace Family

| Family | BibTeX Key | Primary Reference |
|--------|-----------|-------------------|
| Twitter | `osdi20_workload` | Yang et al., OSDI 20 |
| CloudPhysics | `osdi20_workload` | Yang et al., OSDI 20 |
| MSR Cambridge | `osdi20_workload` | Yang et al., OSDI 20 |
| Alibaba | `osdi20_workload` | Yang et al., OSDI 20 |
| Tencent | `osdi20_workload` | Yang et al., OSDI 20 |
| metaCDN | `fast23_glcache` | Yang et al., FAST 23 — "GL-Cache: Group-level learning for efficient and high-performance caching" |
| metaKV | `nsdi21_segcache` | Yang et al., NSDI 21 — "Segcache: a memory-efficient and scalable in-memory key-value cache for small objects" |

---

## ✅ Verification

After obtaining and converting traces, verify integrity:

```bash
# From repository root
cd /home/kashie/Sem 5/research
sha256sum -c traces/SHA256SUMS  # checks 60 instrumented + 10 real-app traces
```

For PDL traces, verify the original `.zst` checksums match those in `reproduction/phase6_pdl/manifest.csv` before conversion.

---

## 📬 Contact

For license exceptions or redistribution permission, contact:
- **CMU PDL**: `contact-pdl@ece.cmu.edu`
- **Paper corresponding author**: Anonymous (double-blind review)
- **Repository maintainer**: See `README.md` → Section 13 for release/contact info