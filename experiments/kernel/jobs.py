"""Guest job scripts for K1-K3, and parsing of their output."""
from .host.vm import DATA_FILE

MIB = 1 << 20
DESIGN_VALUE = {"classic": "n", "mglru": "y"}


def phase_cmd(ph, seed):
    off = ph["offset_mib"] * MIB
    size = ph["bytes_mib"] * MIB
    if ph["kind"] in ("mzipf", "zipf"):
        return f"wl {ph['kind']} {DATA_FILE} {off} {size} {ph['reads']} {ph['alpha']} {seed}"
    return f"wl {ph['kind']} {DATA_FILE} {off} {size} {ph['passes']}"


def phased_script(cfg, seed, condition, oracle=None):
    """condition: static_classic | static_mglru | oracle | online.
    oracle: dict phase name -> design, required for condition == 'oracle'."""
    lines = ["mount_data ro"]
    if condition == "static_classic":
        lines.append("lru_gen n")
    elif condition == "static_mglru":
        lines.append("lru_gen y")
    elif condition == "online":
        lines.append(f"lru_gen {DESIGN_VALUE[cfg['online']['start_design']]}")
    lines.append(f"make_cgroup {cfg['cgroup_memory_max']}")
    if condition == "online":
        o = cfg["online"]
        lines.append(f"wl ctl $CG {o['interval_ms']} {o['ewma']} {o['hysteresis']} "
                     f"{o['cooldown_ms']} /tmp/stop &")
        lines.append("CTLPID=$!")
    lines.append("snap start")
    zipf_i = 0
    for ph in cfg["phases"]:
        if condition == "oracle":
            lines.append(f"echo 'MARK oracle_toggle {ph['name']}'")
            lines.append(f"lru_gen {DESIGN_VALUE[oracle[ph['name']]]}")
        s = seed + zipf_i if "zipf" in ph["kind"] else seed
        if "zipf" in ph["kind"]:
            zipf_i += 1
        lines.append(f"echo 'MARK phase {ph['name']}'")
        lines.append(f"in_cg {phase_cmd(ph, s)}")
        lines.append(f"snap after_{ph['name']}")
    if condition == "online":
        lines += ["touch /tmp/stop", "wait $CTLPID"]
    return "\n".join(lines) + "\n"


def summarize_phased(parsed, cfg, condition):
    """Per-run metrics. RES lines are in script order: toggles, phases, ctl."""
    res = parsed["res"]
    phase_res = [r for r in res if r["mode"] in ("mzipf", "mseq", "zipf", "seq")]
    toggles = [r for r in res if r["mode"] == "toggle"]
    names = [p["name"] for p in cfg["phases"]]
    if len(phase_res) != len(names):
        raise RuntimeError(f"expected {len(names)} phase results, got {len(phase_res)}")
    snaps = parsed["snap"]
    out = {"condition": condition}
    prev = "start"
    for n, r in zip(names, phase_res):
        cur = f"after_{n}"
        out[f"{n}_elapsed_s"] = float(r["elapsed_s"])
        out[f"{n}_refaults"] = snaps[cur]["cg.workingset_refault_file"] - snaps[prev]["cg.workingset_refault_file"]
        out[f"{n}_majfaults"] = snaps[cur]["cg.pgmajfault"] - snaps[prev]["cg.pgmajfault"]
        prev = cur
    last = f"after_{names[-1]}"
    out["phases_elapsed_s"] = sum(out[f"{n}_elapsed_s"] for n in names)
    # Toggles between phases (oracle) run outside the timed phases; add them to the runtime.
    # Static and online runs set their start design before any data is read; not counted.
    # Online toggles happen inside the timed phases (controller runs concurrently).
    between = sum(float(t["elapsed_s"]) for t in toggles) if condition == "oracle" else 0.0
    out["toggle_time_outside_phases_s"] = between
    out["runtime_s"] = out["phases_elapsed_s"] + between
    out["refaults"] = snaps[last]["cg.workingset_refault_file"] - snaps["start"]["cg.workingset_refault_file"]
    out["majfaults"] = snaps[last]["cg.pgmajfault"] - snaps["start"]["cg.pgmajfault"]
    out["pgscan"] = snaps[last]["cg.pgscan"] - snaps["start"]["cg.pgscan"]
    out["pgsteal"] = snaps[last]["cg.pgsteal"] - snaps["start"]["cg.pgsteal"]
    out["vm_workingset_refault_file"] = (snaps[last]["vmstat.workingset_refault_file"]
                                         - snaps["start"]["vmstat.workingset_refault_file"])
    out["online_switches"] = sum(1 for c in parsed["ctl"] if "from" in c)
    out["lru_gen_at_start"] = snaps["start"]["lru_gen.enabled"]
    out["lru_gen_at_end"] = snaps[last]["lru_gen.enabled"]
    return out
