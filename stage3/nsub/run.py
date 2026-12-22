"""Stream runner on the substrate (AR58 arms FIX, STD, NOLAYER, ML, MLREMOVE; HUMAN is excluded: it hands the engine
base-sequence values beyond the fit window, i.e. information the engine cannot observe).
Resource condition: the process address space is capped at cfg.mem_cap_gib (RLIMIT_AS, fixed before any run); a task
that exhausts it is UNKNOWN (Degraded Mode) and its cost stays in every total.
Knowledge records keep the executable structure (lib: Fn) apart from the claim about it (meta[cid]["claim"]: the
indices where it agrees with observations, status OBSERVED) and its justification (meta[cid]["justification"]).
Information boundary: the engine side sees only the 16 fit terms of each task and the judged INDICES; it writes
predictions; verdicts come from the separate judge (l3pc_judge.py), which alone reads the hidden terms.
Writes the common comparison format (see l3pc_old.py). Usage:
  python3 -m nsub.run <stream> <arm> <cpu|wu> <config> <outfile>     config: C1 | C2a | C2b | C2c | C2"""
import json, os, resource, sys, time
from .ctx import Config, Context
from .apply import Fn
from .solve import solve, uses, residual_layers, show, ssize

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from types import MappingProxyType as _RO
CONFIGS = _RO({"C1": _RO({}), "C2a": _RO({"obs_key": True}), "C2b": _RO({"share_bank": True}), "C2c": _RO({"skip_bound": True}),
               "C2": _RO({"obs_key": True, "share_bank": True, "skip_bound": True}),
               "C5": _RO({"skip_bound": True, "bnb": True})})


def build_fn(tab, st, lib, ctx):
    if st[0] == "R":
        _, q, cid, (r, sub) = st
        deps = {cid: lib[cid]} if cid is not None else {}
        return Fn(tab, ("R", q, cid, build_fn(r, sub, lib, ctx)), deps, ctx)
    deps = {st[2]: lib[st[2]]} if st[2] is not None else {}
    return Fn(tab, st, deps, ctx)


def fit_view(stream):
    """the only task data the engine receives: id, offset, 16 fit terms, the judged indices"""
    return json.load(open(os.path.join(HERE, "results/L3/phaseC/fit_streams.json")))[stream]   # written by the judge side


def run_stream(tasks, arm, ctx, audit=None):
    cfg = ctx.cfg
    lib, meta, out = {}, {}, []
    if audit is not None:
        audit["lib"], audit["meta"] = lib, meta
    for i, o in enumerate(tasks):
        if arm == "MLREMOVE" and i == len(tasks) // 2:
            lib.clear(); meta.clear()
        tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}
        ctx.stats["observation_reads"] = ctx.stats.get("observation_reads", 0) + len(tab)
        active = [c for c in lib if meta[c]["promoted"] or i - meta[c]["last"] <= cfg.window]
        ctx.trace = []
        a0, c0 = ctx.apps[0], time.process_time()
        t0 = ctx.now()
        formed = []
        unknown = None
        try:
            s = solve(tab, lib, active, 0, "ML" if arm == "MLREMOVE" else arm, t0 + cfg.cpu, formed, ctx)
        except MemoryError:
            s, unknown = None, "memory"
            ctx.end_task()
        apps, cpu = ctx.apps[0] - a0, time.process_time() - c0
        preds = []
        if s is not None:
            try:
                f = build_fn(tab, s, lib, ctx)
                preds = [[n, f(n)] for n in o["judged_idx"]]
                ctx.stats["verification_queries"] = ctx.stats.get("verification_queries", 0) + len(preds)
            except MemoryError:
                s, unknown, preds = None, "memory", []
        if s is not None:
            used = sorted(uses(s))
            for c in used:
                if c in meta:
                    meta[c]["used_by"].add(o["id"]); meta[c]["last"] = i
                    if len(meta[c]["used_by"]) >= 2:
                        meta[c]["promoted"] = True
            if arm != "FIX":
                dep = 1 + max([meta[c]["depth"] for c in used if c in meta] or [0])
                cid = f"L{o['id']}"
                lib[cid] = f; meta[cid] = {"kind": "law", "depth": dep, "used_by": set(), "last": i, "promoted": False,
                                           "claim": {"agrees_on": sorted(tab), "status": "OBSERVED"},
                                           "justification": {"task": o["id"], "method": "reproduces the fit table"}}
                if arm in ("ML", "MLREMOVE"):
                    for k, (r, sub) in enumerate(formed):
                        fid = f"F{o['id']}_{k}"
                        lib[fid] = build_fn(r, sub, lib, ctx)
                        meta[fid] = {"kind": "formed", "depth": dep, "used_by": set(), "last": i, "promoted": False,
                                     "claim": {"agrees_on": sorted(r), "status": "OBSERVED"},
                                     "justification": {"task": o["id"], "method": "inverted residual of the fit table"}}
        out.append({"id": o["id"], "struct": show(s) if s else None, "predictions": preds, "apps": apps, "cpu": round(cpu, 4),
                    "calls": ctx.trace, "layers": residual_layers(s) if s else 0, "unknown": unknown,
                    "ssize": ssize(s) if s else None})
        ctx.trace = None
        ctx.end_task()
        print(arm, i, o["id"], out[-1]["struct"], round(cpu, 2), flush=True)
    return out


def main(stream, arm, mode, config, outfile, limit=None):
    k = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
    ctx = Context(Config(**CONFIGS[config]), mode, k)
    cap = int(ctx.cfg.mem_cap_gib * 2 ** 30)
    resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    c0 = time.process_time()
    tasks = run_stream(fit_view(stream)[:int(limit)] if limit else fit_view(stream), arm, ctx)
    total = time.process_time() - c0
    json.dump({"engine": f"nsub {config}", "stream": stream, "arm": arm, "mode": mode, "k": k, "tasks": tasks,
               "totals": {"process_cpu": round(total, 2), "applications": ctx.apps[0] if mode == "wu" else None,
                          "maxrss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                          "per_tag": {t: [v[0], v[1], round(v[2], 2)] for t, v in ctx.stats["per_tag"].items()},
                          "bottoms": ctx.stats["bottom"], "bank_hits": ctx.stats["bank_hits"], "bank_resumes": ctx.stats["bank_resumes"],
                          "virtual_apps": ctx.stats.get("virtual_apps", 0), "mem_cap_gib": ctx.cfg.mem_cap_gib,
                          "observation_reads": ctx.stats.get("observation_reads", 0), "verification_queries": ctx.stats.get("verification_queries", 0),
                          "unknown": sum(1 for t in tasks if t.get("unknown")),
                          "bnb": ctx.stats.get("bnb", {}),
                          "supply": {k2: [v[0], v[1], round(v[2], 2)] for k2, v in ctx.stats.get("supply", {}).items()}}},
              open(outfile, "w"))


if __name__ == "__main__":
    main(*sys.argv[1:7])
