"""AR9 TRACK B (contract B-H1, offline small experiment): learning the discovery grammar from solved laws.

Generation 1: three nat tasks; the system discovers each law (first matching L2 term, size <= 4, checked on hidden
points). The learned grammar = the operations that occur in the discovered laws (learned from the system's own
solutions, not given). Generation 2: pre-registered tasks with size-5 laws. Arms, same fit / hidden points, same
enumeration cap (150000 candidates per search):
  N4   full grammar, size <= 4 (the system's L2 fragment)
  C1   same knowledge as concepts (one C1 family per generation-1 law, size <= 3)
  F5   full grammar, size <= 5 (deeper search without learning)
  LG5  learned grammar, size <= 5
Answer = first matching law in enumeration order; scored by exact equality on hidden points. A wrong short law counts.
Usage: python3 l3ar9_trackB.py"""
import json, os, random, time
import loop2, loop3
import l3s5_axiom as X

GEN1 = {"L_a": lambda x: x * x + 2 * x, "L_b": lambda x: 2 * x * x + 1, "L_c": lambda x: (2 * x + 1) ** 2}
GEN2 = {
    "b1": lambda x: (2 * x) ** 2 + 2 * x + 1,
    "b2": lambda x: 2 * (x + 1) ** 2 + x * x,
    "b3": lambda x: 5 * x * x + 1,
    "b4": lambda x: 2 * ((x + 1) ** 2 + 2 * x),
    "b5": lambda x: (3 * x) ** 2 + x + 1,
    "b6": lambda x: (x * x + 1) ** 2 + 2 * x,
}
FIT_N, HIDDEN_N, SEED, CAP = 16, 40, 11, 150000


def pts(rng, n, lo, hi):
    return sorted(rng.sample(range(lo, hi), n))


def first(leaves, ev, k, ys):
    t0 = time.process_time(); c0 = X.CAP_HITS[0]
    for t, s, v in X.matches(leaves, ev, k, tuple(ys), cap=CAP):
        if t not in ("u",):
            return t, round(time.process_time() - t0, 3), False
    return None, round(time.process_time() - t0, 3), X.CAP_HITS[0] != c0


def ops_of(t, acc):
    if isinstance(t, tuple):
        acc.add(t[0])
        for a in t[1:]:
            ops_of(a, acc)
    return acc


def main():
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    U0, B0 = dict(loop2.UNARY), dict(loop2.BINARY)
    rng = random.Random(SEED)
    out = {"gen1": {}, "gen2": {}}
    laws, used = {}, set()
    for n, f in GEN1.items():
        xs = pts(rng, FIT_N, 0, 30); ys = [f(x) for x in xs]
        t, cpu, cap = first([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), 4, ys)
        hx = pts(rng, HIDDEN_N, 30, 200)
        ok = t is not None and all(X.ev_x(t, x) == f(x) for x in hx)
        out["gen1"][n] = {"law": repr(t), "hidden_correct": ok, "cpu": cpu}
        if ok:
            laws[n] = t; ops_of(t, used)
    out["learned_grammar"] = sorted(used)
    for n, f in GEN2.items():
        xs = pts(rng, FIT_N, 0, 25); ys = [f(x) for x in xs]
        hx = pts(rng, HIDDEN_N, 25, 120); hy = [f(x) for x in hx]
        chk = lambda t: t is not None and all(X.ev_x(t, x) == y for x, y in zip(hx, hy))
        row = {}
        loop2.UNARY, loop2.BINARY = dict(U0), dict(B0)
        L = [("x", tuple(xs))]; ev = lambda t, i: X.ev_x(t, xs[i])
        t, cpu, cap = first(L, ev, 4, ys); row["N4"] = {"law": repr(t), "correct": chk(t), "cpu": cpu, "cap_hit": cap}
        best, c1cpu = None, 0.0
        for g, gt in laws.items():
            zs = tuple(X.ev_x(gt, x) for x in xs)
            t, cpu, cap = first([("u", tuple(xs)), ("r", zs)], lambda t, i, zs=zs: X.ev_xr(t, xs[i], zs[i]), 3, ys); c1cpu += cpu
            if t is not None and best is None:
                ok = all(X.ev_xr(t, x, X.ev_x(gt, x)) == y for x, y in zip(hx, hy))
                best = {"law": f"C1[{g}]:{t!r}", "correct": ok}
        row["C1"] = (best or {"law": None, "correct": False}) | {"cpu": round(c1cpu, 3)}
        t, cpu, cap = first(L, ev, 5, ys); row["F5"] = {"law": repr(t), "correct": chk(t), "cpu": cpu, "cap_hit": cap}
        loop2.UNARY = {k: v for k, v in U0.items() if k in used}
        loop2.BINARY = {k: v for k, v in B0.items() if k in used}
        t, cpu, cap = first(L, ev, 5, ys); row["LG5"] = {"law": repr(t), "correct": chk(t), "cpu": cpu, "cap_hit": cap}
        loop2.UNARY, loop2.BINARY = dict(U0), dict(B0)
        out["gen2"][n] = row
        print(n, {a: (r["law"], r["correct"], r["cpu"], r.get("cap_hit")) for a, r in row.items()}, flush=True)
    out["summary"] = {a: {"correct": sum(r[a]["correct"] for r in out["gen2"].values()),
                          "wrong": sum(1 for r in out["gen2"].values() if r[a]["law"] not in (None, "None") and not r[a]["correct"]),
                          "cpu": round(sum(r[a]["cpu"] for r in out["gen2"].values()), 2)} for a in ("N4", "C1", "F5", "LG5")}
    out["summary"]["only_LG5"] = [n for n, r in out["gen2"].items() if r["LG5"]["correct"] and not any(r[a]["correct"] for a in ("N4", "C1", "F5"))]
    os.makedirs("results/L3/ar9/B", exist_ok=True)
    json.dump(out, open("results/L3/ar9/B/trackB.json", "w"), indent=1, default=str)
    print(json.dumps(out["gen1"]), out["learned_grammar"]); print(json.dumps(out["summary"]))


if __name__ == "__main__":
    main()
