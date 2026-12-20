# Checksums (SHA-256)

| File | SHA-256 |
|---|---|
| redis-8.0.6.tar.gz | 6d0a9913887a4972536f9da226f1575859c34d86354129163260a5f9c6bd4229 |
| valkey-9.2.2.tar.gz | 3f9c5968701a17f16497f77396e2d1ea658c65533a455a0584d7d93fb6c072c8 |
| linux-6.6.165.tar.xz | d843e7bf83dda952fd3630f3eca90130898c96727af8801eaf12b5b27d6b4d08 |
| `experiments/redis/patches/r2-translation.diff` | f2f56843f0d2785cc290818aa0e36a5f522b870c2562c8b194c7dde4c67be067 |
| `experiments/redis/patches/r4-translation-v2.diff` | d29bfe1a85079f5a09814c2945a42130a0ee4eb4a8e3728522d7bde2c82f8a07 |
| `experiments/redis/patches/r5-redis-translation-v3.diff` | 5b4af81488f070034e3935135686fa2bd336cd29f03189588b66d0f2ea8e8206 |
| `experiments/redis/patches/r5-valkey-translation.diff` | 8beae471f8671fdd7c2b88997408c13a90b229863112206809fa3cabb4a7e2f1 |
| `experiments/kernel/build/mglru-switch-fix.patch` | 412b3034dba6396a255968de2414637d00aea0bf470119681a9690941760fff9 |
| `experiments/kernel/build/out/bzImage-swap` | 401bb85e9f391e0a677827e60e33536565321c7e3124ea88309ba57a1acfa79d |
| `experiments/kernel/build/out/bzImage-swap-mglrufix` | ce0488f50737476b5551262273efb1c3369c6e6c2cd6f9932ad248f04b0002fc |

The kernel images are not in the repository; a rebuild with another compiler gives other hashes.

## Traces of R5d

Twitter samples from github.com/twitter/cache-trace, commit `1c503676d6972d4394a360e09162149a6c00f516`. MSR Cambridge traces from the
cache-datasets copy named in `experiments/redis/workloads/realtraces.py`. "Replayed" is the array of keys that the
replay used. All 22 candidates are in `results/r5/trace_selection.json`.

| Trace | Source file | Replayed |
|---|---|---|
| twitter_001 | 0b6a5a61ec8b88e92205a07ef3d31c0e09adb77bc2e6aa6105f34ea88bc15ea9 | e657cc7d89c5c1328830e01348a0ed9da75dea6753f9274db929c680ede9d1c3 |
| twitter_002 | 8ea838a66bf9bc8adefd89f3a9e18c73052915eb2b4e52a39bd4268baac525b3 | 1ee4a9941772ab76dbd1f2f4e5ed6d4e2594d5008d44935421a4e25c84376ca6 |
| twitter_003 | 808349d0b06b78cc6c3878cdba2531606c47c3557e1f0698ae5bd1847a1f4d44 | 28f3fca5d076c86aadef57d5f4c053f76c633ce8871564bb8ef095d03753982e |
| twitter_004 | 7b27bf8558fa83d50df8905b578031c08ff8a86e7c518001553e324fb03d065d | 9c6aaa3f35deaf58b6a85c504112089a3736eaf79215261f6814e73f72ccfd00 |
| twitter_006 | cf5e825582f26b127c2901ced71be55e845b8eafa8747efe9d6e17ed095dd250 | 44d1c97e0cbeec891fb1bfd4d2b827cab6e9b23291122e30683e03bc74716b6e |
| twitter_007 | 56d9a344544aefa68a4c6f0bca9f7311dd913889c7ebeedb437d8c5770cdc022 | 9fe7bc100eb5a54f4bcd579ede5a1b0fb228081b80edc5aa6db61a3c75d9439f |
| twitter_008 | c23fd9f9e32ef84ce07584cefde3bad44cbc1929910eb79107e63aed1e658a6f | e8de17c18049e9bb373ea7502232a9d9c844ef7e1beda00d5a6199b570fffddf |
| twitter_009 | be0016a1ac7e2467f50abfcc5393ef47954b3452c6f41846ec384657286cb659 | 2739e45620b021e8556b144501a2558cb0e5f7f3f06d71724b49ceb35af591ba |
| twitter_014 | d129078c7fa63472e8105fbaa37b94a63fb912a2432fd71e0e7142dad1cb9cce | ac529a7b66c961c25bce0e46e1eee482202dc4a0724c09d6307ec7d3b65e5b1e |
| twitter_016 | b9e39eedc5ac9c71f114db88b6678c7fef78043fca8547612a474dd810fe2694 | 205b67bfc315289a5c0cc0fa3a8938f6796cc96cf61a4127a13c31c920d2a10e |
| msr_hm_0 | 5fc99e798d5e06f61ad97019298ea7226d1afff9ef577e87b447c63a4480de17 | d2ac891559be5d4b804acce601297305a53afe74b4726ddcd8a0467efc6b2659 |
| msr_prn_0 | a7131a3f04673cd4d2122377344cab919182f8d28ed2678c2d5270b530f4c1ea | 580a24a656b1fd159f33600d96f1b53537157e103db70eee9567ed95f547615e |
| msr_proj_0 | dc408c090ffda06a1d3d5638bd0bc0fb78fc47188620e7d88e57a25145cf6faa | 1de2a85004beb812884265f8ce31c852c4ee6feb851259799cbc37092a5255a5 |
| msr_prxy_0 | 8dac49720740de8c27c6c121c3cff94da573d5f63235e8d34e92a6f6badee751 | afa594de077c728cf66de95961358cd805e5abe82154a7467e8900405a8c10d8 |
