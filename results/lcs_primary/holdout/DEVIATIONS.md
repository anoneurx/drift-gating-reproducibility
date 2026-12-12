- 2026-12-12: power cut during the held-out rerun; twitter__cluster13 at 0.05 was left as an empty file, deleted and recomputed. The other 36 finished pairs parsed completely and were kept.
- 2026-12-12: second power cut (last pair saved 18:29); no finished pair was damaged; run resumed at 18:58.
- 2026-12-12: run interrupted again before any new pair was saved; resumed 19:10 as a detached process.
- 2026-12-12: P2, P6 and the WAKMan/ghost tools started the per-page access counts passed to Policy::load() at 1
  (the online controllers start at 0), so a page accessed once was migrated as "seen twice". Found after the count-1
  rerun had finished and its results had been seen. Corrected to 0 (--mig-count-init); every affected step rerun on
  all corpora. Count-1 results are kept in results/lcs_primary_count1/. Static policies and online controllers do not
  use these counts and are copied from that run.
