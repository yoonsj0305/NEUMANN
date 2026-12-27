"""Separation analysis (SEPARATION.md section 1; cause analysis on used development data only; nsub unchanged).
solve_rec is nsub.solve.solve with records added (same calls, same order); with rule F0 it reproduces the recorded C-4 and
C-5 runs (checked by 'check'). Formation rules:
  F0  tables inside the finally chosen structure (AR58 rule)
  FI  tables inside every structure that was the best at some time (top-level replacements)
  FV  like FI, but also counts improvements still inside a sub-solve (complete explanations smaller than the best so far)
  FA  every explained table (diagnostic upper bound only; unconditional keeping is forbidden as a design)
  V-1 V0 V1  by-products of every complete explanation whose size is <= best so far + d (d = -1 is FV; 0 adds ties)
      (added after A3 showed that 15 of 20 budget-induced losses are ties); engine C5s0 = C5 with the bound relaxed to ties
  E   event form of FI: every top-level improvement is an event that registers its tables, in the order they were explained
      (added after A1-A4: the order of offering matters, see SEPARATION.md); EU also counts the concepts used by events
One table keeps one explanation (the chosen one, else the smallest). Engine side reads only dev_fit.json (fit terms and
judged indices); verdicts are computed separately from the hidden terms.
  python3 l3pc_sep.py prepare
  python3 l3pc_sep.py check
  python3 l3pc_sep.py stream <stream> <C2c|C5> <rule> <factor> [noknow]
  python3 l3pc_sep.py event_log | budgets <stream> | pilot"""
import hashlib, json, os, sys, time
import l3pc_fast
l3pc_fast.install()
from nsub import solve as S, supply, run as R
from nsub.solve import ssize, show, uses
from nsub.ctx import Config, Context
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/phaseC/sep")
K = json.load(open(os.path.join(HERE, "results/L3/phaseB/ar58/calibration.json")))["k_cpu_per_application"]
STREAMS = ("REL", "REV", "UNREL", "REL59", "HID59", "UNREL59")


def truth_src(s):
    f = "results/L3/ar59/streams59.json" if s.endswith("59") else "results/L3/ar58/streams.json"
    return json.load(open(os.path.join(HERE, f)))[s]


def prepare():
    v = {s: [{"id": o["id"], "offset": o["offset"], "fit": o["terms"][:16], "judged_idx": [o["offset"] + j for j in range(16, 30)]}
             for o in truth_src(s)] for s in STREAMS}
    json.dump(v, open(os.path.join(OUT, "dev_fit.json"), "w"))
    print({s: len(x) for s, x in v.items()})


def view(s):
    return json.load(open(os.path.join(OUT, "dev_fit.json")))[s]


def verdicts(s, tasks):
    tr = {o["id"]: {o["offset"] + j: o["terms"][j] for j in range(16, 30)} for o in truth_src(s)}
    out = {}
    for t in tasks:
        p = {n: v for n, v in t["predictions"]}
        out[t["id"]] = "UNSOLVED" if t["struct"] is None else ("VERIFIED" if all(p.get(n) == y for n, y in tr[t["id"]].items()) else "WRONG")
    return out


def tkey(r):
    return tuple(sorted(r.items()))


def th(k):
    return hashlib.md5(repr(k).encode()).hexdigest()[:10]


class Rec:
    def __init__(self):
        self.inc, self.rej, self.virt, self.expl, self.u, self.know = [], [], [], {}, None, 0
        self.all = []                                  # every complete explanation: (apps, structure, by-products, best size before)


def _tags(ctx):
    p = ctx.stats["per_tag"]
    g = lambda t: p[t][1] if t in p else 0
    return g("tiny") + g("concept"), g("main")


SLACK = [-1]                                           # C-5 bound: search a residual path only if its size can be <= best + SLACK


def solve_rec(tab, lib, cids, depth, arm, t_end, formed, ctx, limit, rec, path, up):
    dmax, bnb = ctx.cfg.dmax, ctx.cfg.bnb
    if bnb and limit is not None and limit <= 0:
        return None
    k0, m0 = _tags(ctx)
    s = S.direct(tab, lib, cids if arm != "FIX" else [], ctx, ctx.now() + (t_end - ctx.now()) / 2
                 if arm in ("NOLAYER", "ML") and depth < (1 if arm == "NOLAYER" else dmax) else t_end, depth, limit if bnb else None)
    k1, m1 = _tags(ctx)
    rec.know += k1 - k0 + ((m1 - m0) if any(c is not None for _, c in path) else 0)
    if s is not None:
        up(s, [])
        if depth == 0:
            rec.inc.append((ctx.apps[0], s, []))
    if arm in ("FIX", "STD") or depth >= (1 if arm == "NOLAYER" else dmax) or (s is not None and ssize(s) <= 1):
        return s
    cands = supply.residuals(tab, lib, cids if arm == "ML" or (arm == "NOLAYER" and depth == 0) else [], ctx)
    best = s
    for q, cid, r in cands:
        if ctx.now() > t_end:
            break
        sub_limit = None
        if bnb:
            ub = ssize(best) + SLACK[0] + 1 if best is not None else limit
            if ub is not None and limit is not None:
                ub = min(ub, limit)
            if ub is not None:
                sub_limit = ub - 1 - (0 if cid is None else 1)
                if sub_limit <= 0:
                    continue
        sub_cids = cids if arm == "ML" else []
        sub_formed = []
        up2 = lambda b, fl, q=q, cid=cid, r=r: up(("R", q, cid, (r, b)), fl + [(r, b)])
        sub = solve_rec(r, lib, sub_cids, depth + 1, arm, t_end, sub_formed, ctx, sub_limit, rec, path + ((q, cid),), up2)
        if sub is not None:
            kr = tkey(r)
            if kr not in rec.expl or ssize(sub) < ssize(rec.expl[kr][1]):
                rec.expl[kr] = (r, sub)
            cand = ("R", q, cid, (r, sub))
            ch = sub_formed + [(r, sub)]
            if best is None or ssize(cand) < ssize(best):
                best = cand; chosen = ch
                if depth == 0:
                    rec.inc.append((ctx.apps[0], cand, ch))
            elif depth == 0:
                rec.rej.append((ctx.apps[0], cand, ch))
    if best is not None and best[0] == "R":
        formed.extend(chosen)
    return best


def solve_task(tab, lib, active, ctx, arm="ML"):
    rec, formed = Rec(), []

    def up0(b, fl):
        rec.all.append((ctx.apps[0], b, fl, rec.u))
        if rec.u is None or ssize(b) < rec.u:
            rec.u = ssize(b); rec.virt.append((ctx.apps[0], b, fl))
    s = solve_rec(tab, lib, active, 0, arm, ctx.now() + ctx.cfg.cpu, formed, ctx, None, rec, (), up0)
    return s, formed, rec


def formed_by(rule, formed, rec):
    """list of (table, explanation) kept beyond the chosen structure's own by-products"""
    have = {tkey(r) for r, _ in formed}
    if rule in ("E", "EU"):
        rule = "FI"
    if rule.startswith("V"):
        d = int(rule[1:])
        src = {rule: [x for _, b, fl, u in rec.all if u is None or ssize(b) <= u + d for x in fl]}[rule]
    else:
        src = {"F0": [], "FI": [x for _, _, ch in rec.inc for x in ch], "FV": [x for _, _, ch in rec.virt for x in ch],
           "FA": list(rec.expl.values())}[rule]
    ext = {}
    for r, sub in src:
        k = tkey(r)
        if k in have:
            continue
        if k not in ext or ssize(sub) < ssize(ext[k][1]):
            ext[k] = (r, sub)
    return list(ext.values())


def fresh_ctx(cfg, f):
    SLACK[0] = 0 if cfg == "C5s0" else -1
    cfg = "C5" if cfg == "C5s0" else cfg
    return Context(Config(**dict(R.CONFIGS[cfg], cpu=20.0 * f)), "wu", K)


def run(stream, cfg, rule="F0", f=1.0, know=True, hook=None, tasks=None):
    ctx = fresh_ctx(cfg, f)
    lib, meta, out = {}, {}, []
    for i, o in enumerate(tasks if tasks is not None else view(stream)):
        if not know:
            lib.clear(); meta.clear()
        tab = {o["offset"] + j: v for j, v in enumerate(o["fit"])}
        active = [c for c in lib if meta[c]["promoted"] or i - meta[c]["last"] <= ctx.cfg.window]
        if hook:
            hook(i, o, tab, lib, meta, active)
        a0 = ctx.apps[0]
        s, formed, rec = solve_task(tab, lib, active, ctx)
        apps = ctx.apps[0] - a0
        preds, extra = [], []
        if s is not None:
            fn = R.build_fn(tab, s, lib, ctx)
            preds = [[n, fn(n)] for n in o["judged_idx"]]
            used = sorted(uses(s) if rule != "EU" else set().union(*[uses(b) for _, b, _ in rec.inc]))
            for c in used:
                meta[c]["used_by"].append(o["id"]); meta[c]["last"] = i
                if len(set(meta[c]["used_by"])) >= 2:
                    meta[c]["promoted"] = True
            dep = 1 + max([meta[c]["depth"] for c in used] or [0])
            new = lambda kind: {"kind": kind, "depth": dep, "used_by": [], "last": i, "promoted": False}
            extra = formed_by(rule, formed, rec)
            lib[f"L{o['id']}"] = fn; meta[f"L{o['id']}"] = new("law")
            put = [("F", "formed", formed), ("X", "extra", extra)]
            for p, kind, items in (put[::-1] if rule[0] in "EV" else put):
                for k, (r, sub) in enumerate(items):
                    lib[f"{p}{o['id']}_{k}"] = R.build_fn(r, sub, lib, ctx); meta[f"{p}{o['id']}_{k}"] = new(kind)
        out.append({"id": o["id"], "struct": show(s) if s else None, "ssize": ssize(s) if s else None, "predictions": preds, "apps": apps,
                    "know_apps": rec.know, "active": len(active), "active_h": hashlib.md5(repr(active).encode()).hexdigest()[:10], "active_ids": active, "uses": sorted(uses(s)) if s else [],
                    "inc": [[a - a0, show(b), ssize(b)] for a, b, _ in rec.inc], "n_rej": len(rec.rej), "n_virt": len(rec.virt),
                    "n": {"F0": len(formed), "FI": len(formed) + len(formed_by("FI", formed, rec)), "FV": len(formed) + len(formed_by("FV", formed, rec)),
                          "FA": len(formed) + len(formed_by("FA", formed, rec))}, "extra": [show(b) for _, b in extra]})
    return {"stream": stream, "engine": cfg, "rule": rule, "factor": f, "knowledge": know, "tasks": out,
            "meta": {c: {"kind": m["kind"], "used_by": m["used_by"], "depth": m["depth"]} for c, m in meta.items()},
            "applications": ctx.apps[0], "per_tag": {t: [v[0], v[1]] for t, v in ctx.stats["per_tag"].items()}}


def rebind(f, ctx):
    f.ctx = ctx
    if f.struct[0] == "R":
        rebind(f.sub, ctx)
    for d in f.deps.values():
        rebind(d, ctx)


def on(lib, cfg, f):
    ctx = fresh_ctx(cfg, f)
    for fn in lib.values():
        rebind(fn, ctx)
    return ctx


def event_log(tid="A008487", stream="REL"):
    """A1: every replacement of the best and every rejected candidate at one task, from the C-4 1x state"""
    V = view(stream); n = [o["id"] for o in V].index(tid); snap = {}

    def hook(i, o, tab, lib, meta, active):
        if i == n:
            snap["x"] = (tab, dict(lib), list(active))
    run(stream, "C2c", tasks=V[:n + 1], hook=hook)
    tab, lib, act = snap["x"]; res = {}
    val = lambda r: [r[k] for k in sorted(r)][:9]
    for cfg, f in (("C2c", 1), ("C5", 1), ("C2c", 1.5), ("C2c", 4), ("C2c", 6), ("C5", 1.5), ("C5", 6)):
        ctx = on(lib, cfg, f)
        s, formed, rec = solve_task(tab, lib, act, ctx)
        res[f"{cfg} x{f}"] = {"apps": ctx.apps[0], "final": [show(s), ssize(s)],
                              "incumbents": [[a, show(b), ssize(b), [[show(x), val(r)] for r, x in ch]] for a, b, ch in rec.inc],
                              "virtual": [[a, show(b), ssize(b)] for a, b, ch in rec.virt],
                              "rejected": [[a, show(b), ssize(b), [[show(x), val(r)] for r, x in ch]] for a, b, ch in rec.rej], "n_expl": len(rec.expl)}
    json.dump(res, open(os.path.join(OUT, f"a1_{tid}.json"), "w"), indent=1)


def budgets(stream):
    """A3: at each task of the C-4 F0 1x stream (one state), solve with both engines at six budgets; tables formed by each rule"""
    rows = []

    def hook(i, o, tab, lib, meta, active):
        row = {"i": i, "id": o["id"], "active": len(active), "runs": {}}
        main_ctx = next((fn.ctx for fn in lib.values()), None)
        for cfg in ("C2c", "C5"):
            for f in (0.25, 0.5, 1, 2, 4, 8):
                ctx = on(lib, cfg, f)
                s, formed, rec = solve_task(tab, lib, active, ctx)
                sets = {r: sorted(th(tkey(x)) for x, _ in formed + formed_by(r, formed, rec)) for r in ("F0", "FI", "FV", "FA")}
                row["runs"][f"{cfg} {f:g}"] = {"struct": show(s) if s else None, "size": ssize(s) if s else None, "apps": ctx.apps[0], **sets,
                                               "chain": [[show(b), ssize(b)] for _, b, _ in rec.inc]}
        if main_ctx is not None:
            fresh_ctx("C2c", 1)
            for fn in lib.values():
                rebind(fn, main_ctx)
        rows.append(row)
    run(stream, "C2c", hook=hook)
    json.dump(rows, open(os.path.join(OUT, f"a3_{stream}.json"), "w"))


JITTER = (0.8, 0.9, 1.0, 1.1, 1.25)


def attribute(stream, a, b, f, ids):
    """engine x knowledge state at jittered budgets for given tasks, and state b without the items kept by separation"""
    def states(arm):
        st = {}

        def hook(i, o, tab, lib, meta, active):
            if o["id"] in ids:
                st[o["id"]] = (tab, dict(lib), list(active), o)
        run(stream, arm[0], arm[1], f, hook=hook)
        return st

    def ok(o, tab, lib, act, eng, g):
        ctx = on(lib, eng, g)
        s, _, _ = solve_task(tab, lib, act, ctx)
        if s is None:
            return "-"
        fn = R.build_fn(tab, s, lib, ctx)
        return {"VERIFIED": "Y", "WRONG": "W"}[verdicts(stream, [{"id": o["id"], "struct": "x", "predictions": [[n, fn(n)] for n in o["judged_idx"]]}])[o["id"]]]
    st, out = {"A": states(a), "B": states(b)}, {}
    for i in ids:
        r = {}
        for e in sorted({a[0], b[0]}):
            for nm in "AB":
                tab, lib, act, o = st[nm][i]
                r[f"engine {e}, state {nm} ({len(act)} active)"] = "".join(ok(o, tab, lib, act, e, f * j) for j in JITTER)
        tab, lib, act, o = st["B"][i]
        x = [c for c in act if c[0] == "X"]
        if x:
            r[f"engine {b[0]}, state B without {x}"] = "".join(ok(o, tab, lib, [c for c in act if c[0] != "X"], b[0], f * j) for j in JITTER)
        out[i] = r
        print(stream, i, f"x{f}", r, flush=True)
    return out


def pilot():
    res = {"jitter": JITTER, "REL x0.05 C4/F0 vs C5/E": attribute("REL", ("C2c", "F0"), ("C5", "E"), 0.05, ["A007900", "A007585", "A008742", "A008911"]),
           "REL x4 C4/F0 vs C5/F0": attribute("REL", ("C2c", "F0"), ("C5", "F0"), 4, ["A008488", "A008499"]),
           "REL x4 C5/F0 vs C5/E": attribute("REL", ("C5", "F0"), ("C5", "E"), 4, ["A008488", "A008499"])}
    json.dump(res, open(os.path.join(OUT, "attribution_pilot.json"), "w"), indent=1)


def check():
    for s, cfg, ref in (("REL", "C2c", "C4_REL_ML"), ("REL", "C5", "C5_REL_ML"), ("REV", "C2c", "C4_REV_ML"), ("REV", "C5", "C5_REV_ML"),
                        ("UNREL", "C2c", "C4_UNREL_ML"), ("UNREL", "C5", "C5_UNREL_ML")):
        d = json.load(open(os.path.join(HERE, f"results/L3/phaseC/runs/{ref}_wu.json")))
        r = run(s, cfg)
        same = sum(a["struct"] == b["struct"] and a["apps"] == b["apps"] and a["predictions"] == b["predictions"]
                   for a, b in zip(json.loads(json.dumps(r["tasks"])), d["tasks"]))
        print(json.dumps({"ref": ref, "identical": same, "tasks": len(r["tasks"]), "applications": [r["applications"], d["totals"]["applications"]]}), flush=True)


def stream_main(stream, cfg, rule, f, *opt):
    c0 = time.process_time()
    r = run(stream, cfg, rule, float(f), know="noknow" not in opt)
    r["cpu_of_analysis"] = round(time.process_time() - c0, 2)
    name = f"{stream}_{cfg}_{rule if 'noknow' not in opt else 'NK'}_x{float(f):g}"
    json.dump(r, open(os.path.join(OUT, "runs", name + ".json"), "w"))
    v = verdicts(stream, r["tasks"])
    print(name, {k: sum(x == k for x in v.values()) for k in ("VERIFIED", "WRONG", "UNSOLVED")}, f"apps {r['applications']/1e9:.3f}G cpu {r['cpu_of_analysis']}", flush=True)


if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "runs"), exist_ok=True)
    {"prepare": prepare, "check": check, "stream": stream_main, "event_log": event_log, "budgets": budgets, "pilot": pilot}[sys.argv[1]](*sys.argv[2:])
