"""AR32 offline experiment (contract results/L3/L3_AR32_CONTRACT.md): goal-directed constants for K2 laws (nat).
ENUM: the engine's procedure - invent every constant term (invent_constants on the fit inputs), then for each constant in
size order the K2 terms (size <= 3) that reproduce the fit (_k_specs, k4 off); first law found.
GOAL: admissible constants from the goal, backward through the system's own tabulated operations (l3pre; no
per-operation code), then invent only a constant term whose value is admissible (enumeration stops at the first).
Tables are kept across all tasks of the run (knowledge), first-build cost counted separately.
Usage: python3 l3ar32_offline.py"""
import json, time, collections, sys
import loop3, loop2
import l3s5_axiom as X, l3s6_axiom as Z, l3pre as P, l3ar25_domain as D

OUT = sys.argv[1] if len(sys.argv) > 1 else "results/L3/ar32/offline.json"
SETS = ["X21", "X22", "eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]


def invent_targeted(P_, values, nq=12):
    """smallest constant term (invent_constants order) whose value is in values; None if none up to K_SIZE"""
    Q = P_[:nq]
    for t, s, v in X.enum_terms([("x", tuple(Q))], lambda t, i: X.ev_x(t, Q[i]), Z.K_SIZE, cap=Z.K_CAP):
        if v[0] is None or any(a != v[0] for a in v) or v[0] not in values:
            continue
        full = [X.ev_x(t, p) for p in P_]
        if all(a == full[0] for a in full):
            return t, full[0], s
    return None


def enum_k2(xs, ys):
    consts, _ = Z.invent_constants(list(xs), 0)
    for t_c, val, size in consts:
        for spec in Z._k_specs(xs, ys, t_c, val, size, False, k2max=3, k4=False):
            return spec, len(consts), max((c[1] for c in consts), default=None)
    return None, len(consts), max((c[1] for c in consts), default=None)


def main():
    loop3.set_dom("nat")
    K = P.PreKnowledge("nat")
    rows = []; agg = collections.Counter()
    for s in SETS:
        for t in D.tasks_of(s):
            if t.domain != "nat":
                continue
            fit = [(x, y) for x, y in t._fit() if isinstance(x, int) and isinstance(y, int)]
            if len(fit) < 2:
                continue
            xs, ys = tuple(x for x, _ in fit), tuple(y for _, y in fit)
            loop3.set_dom("nat")
            t0 = time.process_time(); spec, nconst, cmax = enum_k2(xs, ys); te = time.process_time() - t0
            b0 = P.STATS["table_cpu"]
            t0 = time.process_time(); adm, nsh = P.admissible(K, xs, ys, 3); ta = time.process_time() - t0
            tb = P.STATS["table_cpu"] - b0
            vals = set().union(*adm.values()) if adm else set()
            t0 = time.process_time(); tg = invent_targeted(list(xs), vals) if vals else None; tt = time.process_time() - t0
            e_val = spec["c_value"] if spec else None
            g_val = tg[1] if tg else None
            if spec and not tg:
                out = "ENUM only"
            elif tg and not spec:
                out = "GOAL only"
            elif spec and tg:
                out = "both, same constant" if e_val == g_val else "both, different constant"
            else:
                out = "neither" + (" (absence: no admissible constant)" if not vals else " (admissible values, no constant term)")
            agg[out] += 1
            agg["cpu_enum"] += te; agg["cpu_goal"] += ta + tt; agg["cpu_goal_tables"] += tb
            rows.append([s, t.name, t.generation, out, e_val, g_val, sorted(vals)[:8], len(vals), nconst, cmax, round(te, 3), round(ta, 3), round(tt, 3), round(tb, 3)])
            print(json.dumps(rows[-1], default=str), flush=True)
    agg = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in agg.items()}
    agg.update({"tables_built": P.STATS["tables_built"], "table_reused": P.STATS["table_reused"]})
    json.dump({"summary": agg, "rows": rows}, open(OUT, "w"), indent=1, default=str)
    print(agg)


if __name__ == "__main__":
    main()
