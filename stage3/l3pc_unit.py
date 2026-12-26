"""Phase C unit-level differential checks (development data only: AR58 REL tables). Frozen code is imported read-only.
  sem   C1: frozen l3f55.ev vs nsub.apply.ev vs the independent reference (Phase B HB3 grid: 2000 terms x 24 inputs)
  enum  frozen l3f55.enum_first vs nsub enumeration variants, both on work-unit clocks with the same k:
        per call the answer and the operation applications must be equal (C1 fresh, C2a keyed, C2c skip_bound);
        for C2b (shared bank, several calls per leaf set in random order) the answer and the CHARGED (logical)
        applications must be equal, and the real applications are reported
Usage: python3 l3pc_unit.py sem|enum [n_cases]"""
import json, math, os, random, sys, time, types
import loop2, loop3
import l3f55
from nsub.ctx import Config, Context
from nsub import apply as NA, search as NS
import l3pb_diff as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/phaseC")
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]


def sem_check():
    loop3.set_dom("nat")
    ctx = Context(Config(), "cpu")
    terms = D.gen_terms()
    def tupl(t):
        return t if isinstance(t, str) else tuple([t[0]] + [tupl(c) for c in t[1:]])
    T = [tupl(t) for t in terms]
    X = list(range(21)) + [10 ** 5, 10 ** 7, 10 ** 14]
    old = [[l3f55.ev(t, {"x": x}) for x in X] for t in T]
    new = [[NA.ev(t, {"x": x}, ctx) for x in X] for t in T]
    ref = [[D.ref_ev(t, {"x": x}) for x in X] for t in T]
    out = {"cells": len(T) * len(X), "frozen_vs_new": len(D.c1_semantics(old, new, terms, X)),
           "new_vs_reference": len(D.c1_semantics(new, ref, terms, X)), "bottom_kinds_new": ctx.stats["bottom"]}
    json.dump(out, open(os.path.join(OUT, "unit_sem.json"), "w"), indent=1)
    print(out)


APPS = [0]


def enum_check(n_cases=400):
    loop3.set_dom("nat")
    for Dct in (loop2.UNARY, loop2.BINARY):                 # count frozen applications (this process only)
        for k, f in list(Dct.items()):
            def g(*a, _f=f):
                APPS[0] += 1
                return _f(*a)
            Dct[k] = g
    clock = types.SimpleNamespace(process_time=lambda: APPS[0] * K)
    l3f55.time = clock
    st = json.load(open(os.path.join(HERE, "results/L3/ar58/streams.json")))["REL"]
    r = random.Random("PC-UNIT")
    groups = []
    for o in st:
        tab = {o["offset"] + j: o["terms"][j] for j in range(16)}
        xs = [n for n in sorted(tab) if n - 3 in tab]
        base = {"x": tuple(xs), "r1": tuple(tab[n - 1] for n in xs), "r2": tuple(tab[n - 2] for n in xs), "r3": tuple(tab[n - 3] for n in xs)}
        ys = tuple(tab[n] for n in xs)
        leaves = dict(base)
        if r.random() < 0.5:                                  # a concept-like extra leaf (another task's table prefix)
            o2 = r.choice(st)
            zv = tuple(o2["terms"][j % 16] for j in range(len(xs)))
            leaves["z"] = zv
        calls = []
        for _ in range(4):
            tgt = ys if r.random() < 0.4 else tuple(0 for _ in xs)
            if r.random() < 0.5:                                # a reachable target: value of a random small term
                tt = _rand_term(r, list(leaves))
                vals = tuple(D.ref_ev(tt, {k: v[i] for k, v in leaves.items()}) for i in range(len(xs)))
                if None not in vals:
                    tgt = vals
            max_ops = r.choice([None, 2, 3])
            need = ["z"] if ("z" in leaves and r.random() < 0.5) else []
            budget = r.choice([float("inf"), 2e5, 2e6, 2e7])   # applications
            calls.append((tgt, max_ops, need, budget))
        groups.append((leaves, calls))
        if len(groups) * 4 >= n_cases:
            break
    res = {"calls": 0, "mismatch": {}, "apps_mismatch": {}, "real_apps": {}, "logical_apps": 0}
    variants = {"C1": {}, "C2a": {"obs_key": True}, "C2c": {"skip_bound": True}, "C2b": {"share_bank": True}, "C2": {"obs_key": True, "share_bank": True, "skip_bound": True}}
    for v in variants:
        res["mismatch"][v] = 0; res["apps_mismatch"][v] = 0; res["real_apps"][v] = 0
    examples = []
    for leaves, calls in groups:
        frozen = []
        for tgt, max_ops, need, budget in calls:
            a0 = APPS[0]
            t_end = (a0 + budget) * K if budget != float("inf") else float("inf")
            rr = l3f55.enum_first(leaves, tgt, t_end, max_ops=max_ops, need=need)
            frozen.append((repr(rr), APPS[0] - a0))
        res["calls"] += len(calls)
        res["logical_apps"] += sum(a for _, a in frozen)
        for vname, opts in variants.items():
            ctx = Context(Config(**opts), "wu", K)
            for (tgt, max_ops, need, budget), (fr, fa) in zip(calls, frozen):
                a0 = ctx.apps[0]
                t_end = (a0 + budget) * K if budget != float("inf") else float("inf")
                v0 = ctx.stats.get("virtual_apps", 0)
                rr = NS.enum_first(leaves, tgt, ctx, t_end, max_ops=max_ops, need=need)
                da = ctx.apps[0] - a0
                res["real_apps"][vname] += da - (ctx.stats.get("virtual_apps", 0) - v0)
                if repr(rr) != fr:
                    res["mismatch"][vname] += 1
                    if len(examples) < 10:
                        examples.append({"variant": vname, "frozen": fr, "new": repr(rr), "max_ops": max_ops, "need": need, "budget": budget})
                if da != fa:
                    res["apps_mismatch"][vname] += 1
                    if len(examples) < 10:
                        examples.append({"variant": vname, "apps_frozen": fa, "apps_new": da, "max_ops": max_ops, "need": need, "budget": budget})
    res["examples"] = examples
    json.dump(res, open(os.path.join(OUT, "unit_enum.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "examples"}))
    for e in examples:
        print(e)


def _rand_term(r, names, size=None):
    size = r.randint(1, 3) if size is None else size
    if size == 0:
        return r.choice(names)
    if r.random() < 0.5:
        return (r.choice(sorted(D.RU)), _rand_term(r, names, size - 1))
    k = r.randrange(size)
    return (r.choice(sorted(D.RB)), _rand_term(r, names, k), _rand_term(r, names, size - 1 - k))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "sem":
        sem_check()
    else:
        enum_check(int(sys.argv[2]) if len(sys.argv) > 2 else 400)
