"""AR9 TRACK C (contract C-H1, offline small experiment): acquired laws as composable executable units.

Generation 1: two nat tasks; the system discovers each law itself (first matching L2 term of size <= 4 on the fit data,
checked on hidden points). Generation 2: tasks whose laws apply the generation-1 laws to non-input subterms
(pre-registered list COMPOSITES). Arms, same fit / hidden points, same size limits:
  N   no knowledge: L2 over x, size <= 4 (the system's exact L2 fragment)
  C1  same knowledge as concepts: C1[G] = t(u, r) with r = G(u), size <= 3, one family per acquired law (current system)
  OP  same knowledge as operators: L2 over x with the acquired laws as extra unary operations, size <= 4
First matching law in size order (enumeration order) is the answer; scored on hidden points (exact equality).
No operation is added by hand: the extra operations are exactly the laws found in generation 1.
Usage: python3 l3ar9_trackC.py"""
import ast, json, os, random, time
import loop2, loop3
import l3s5_axiom as X, l3s7_axiom as S7

GEN1 = {"G_a": lambda x: x * x + x + 1, "G_b": lambda x: x * (x + 1) // 2}
COMPOSITES = {                       # pre-registered generation-2 targets (python reference functions)
    "c1_Ga_of_dbl": lambda x, A, B: A(2 * x),
    "c2_Ga_of_Ga": lambda x, A, B: A(A(x)),
    "c3_Ga_plus_Gb": lambda x, A, B: A(x) + B(x),
    "c4_Gb_of_Ga": lambda x, A, B: B(A(x)),
    "c5_Ga_of_half": lambda x, A, B: A(x // 2),
    "c6_Gb_of_dbl_inc": lambda x, A, B: B(2 * (x + 1)),
    "c7_Ga_inc_minus_Ga": lambda x, A, B: A(x + 1) - A(x),          # = 2x + 2: small without knowledge (sanity)
    "c8_max_Gb_Ga_dec": lambda x, A, B: max(B(x), A(max(x - 1, 0))),
}
FIT_N, HIDDEN_N, SEED = 16, 40, 9


def points(rng, n, lo, hi):
    return sorted(rng.sample(range(lo, hi), n))


def first_L2(xs, ys, k=4):
    t0 = time.process_time(); n = 0
    for t, s, v in X.matches([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k, tuple(ys)):
        return t, s, round(time.process_time() - t0, 3)
    return None, None, round(time.process_time() - t0, 3)


def first_C1(xs, ys, G, k=3):
    t0 = time.process_time()
    zs = tuple(G(x) for x in xs)
    if any(z is None for z in zs):
        return None, round(time.process_time() - t0, 3)
    for t, s, v in X.matches([("u", tuple(xs)), ("r", zs)], lambda t, i: X.ev_xr(t, xs[i], zs[i]), k, tuple(ys)):
        if t not in ("u",):
            return t, round(time.process_time() - t0, 3)
    return None, round(time.process_time() - t0, 3)


def main():
    loop3.set_dom("nat")
    X.STREAMS = X.LISTS = None
    rng = random.Random(SEED)
    out = {"gen1": {}, "gen2": {}}
    learned = {}
    for name, f in GEN1.items():                  # generation 1: discovered by the system
        xs = points(rng, FIT_N, 0, 30); ys = [f(x) for x in xs]
        t, s, cpu = first_L2(xs, ys)
        hx = points(rng, HIDDEN_N, 30, 200)
        ok = t is not None and all(X.ev_x(t, x) == f(x) for x in hx)
        out["gen1"][name] = {"law": repr(t), "size": s, "hidden_correct": ok, "cpu": cpu, "fit_x": xs}
        if ok:
            learned[name] = t
    U0 = dict(loop2.UNARY)
    Gfun = {n: (lambda t: (lambda x: X.ev_x(t, x)))(t) for n, t in learned.items()}
    A, B = GEN1["G_a"], GEN1["G_b"]
    for name, f in COMPOSITES.items():
        xs = points(rng, FIT_N, 0, 25); ys = [f(x, A, B) for x in xs]
        hx = points(rng, HIDDEN_N, 25, 120)
        hy = [f(x, A, B) for x in hx]
        row = {}
        loop2.UNARY = dict(U0)
        t, s, cpu = first_L2(xs, ys)                      # N
        row["N"] = {"law": repr(t), "correct": t is not None and all(X.ev_x(t, x) == y for x, y in zip(hx, hy)), "cpu": cpu}
        best = None; c1cpu = 0.0
        for gname, G in Gfun.items():                     # C1: one concept family per acquired law (size order inside)
            t, cpu = first_C1(xs, ys, G); c1cpu += cpu
            if t is not None and best is None:
                ok = all((lambda z: z is not None and X.ev_xr(t, x, z) == y)(G(x)) for x, y in zip(hx, hy))
                best = {"law": f"C1[{gname}]:{t!r}", "correct": ok}
        row["C1"] = (best or {"law": None, "correct": False}) | {"cpu": round(c1cpu, 3)}
        loop2.UNARY = dict(U0)                            # OP: acquired laws as composable unary operations
        for gname, G in Gfun.items():
            loop2.UNARY[gname] = G
        t, s, cpu = first_L2(xs, ys)
        row["OP"] = {"law": repr(t), "size": s, "correct": t is not None and all(X.ev_x(t, x) == y for x, y in zip(hx, hy)), "cpu": cpu}
        loop2.UNARY = dict(U0)
        out["gen2"][name] = row
        print(name, {a: (r["law"], r["correct"], r["cpu"]) for a, r in row.items()}, flush=True)
    summ = {a: {"solved_correct": sum(r[a]["correct"] for r in out["gen2"].values()),
                "wrong": sum(1 for r in out["gen2"].values() if r[a]["law"] not in (None, "None") and not r[a]["correct"]),
                "cpu": round(sum(r[a]["cpu"] for r in out["gen2"].values()), 2)} for a in ("N", "C1", "OP")}
    summ["only_OP"] = [n for n, r in out["gen2"].items() if r["OP"]["correct"] and not r["C1"]["correct"] and not r["N"]["correct"]]
    out["summary"] = summ
    os.makedirs("results/L3/ar9/C", exist_ok=True)
    json.dump(out, open("results/L3/ar9/C/trackC.json", "w"), indent=1, default=str)
    print(json.dumps(out["gen1"], default=str)[:600]); print(json.dumps(summ))


if __name__ == "__main__":
    main()
