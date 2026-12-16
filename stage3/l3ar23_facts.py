"""AR23 P0-A experiment: FACT (enumeration-free) vs ENUM (l3struct) vs SEARCH (L2) on rel UNIF (sizes 2-8),
list HOM (long inputs), nat c*x (large inputs); growth of FACT with the rel carrier size. Usage: python3 l3ar23_facts.py"""
import json, os, random, time, tracemalloc, itertools
import loop2, loop3
import l3facts as LF, l3struct as LS, l3ar16 as A16

OUT = "results/L3/ar23"
ABS = [(("v", 0), ("v", 0)), (("v", 0), ("v", 1)), (("v", 1), ("v", 0)), (("v", 1), ("v", 1)), (("v", 0), ("*",)),
       (("*",), ("v", 0)), (("v", 1), ("*",)), (("*",), ("v", 1)), (("*",), ("*",))]
ABS_DIAG = [(("v", 0), ("v", 0)), (("v", 0), ("*",)), (("*",), ("v", 0)), (("*",), ("*",))]


def rel_unif(r):
    off = r.sample(ABS, r.choice((1, 2)))
    dia = r.sample(ABS_DIAG, r.choice((0, 1)))
    T = {LF.fact_class(None, (0, 1)): ("pattern", off), LF.fact_class(None, (0, 0)): ("pattern", dia)}
    return LF.FactLaw("rel", "union", T), repr((off, dia))


def rand_rel(r, n, dens=0.3):
    return (n, sum(1 << k for k in range(n * n) if r.random() < dens))


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    r = random.Random("AR23-A")
    tasks = []
    loop3.set_dom("rel")
    for _ in range(12):
        f, d = rel_unif(r); tasks.append(("rel", "UNIF", f, d))
    for _ in range(6):
        G = {a: tuple(r.choice((0, 1, 2, 3)) for _ in range(r.randrange(1, 4))) for a in (0, 1, 2, 3)}
        tasks.append(("list", "HOM", (lambda G: (lambda x: tuple(v for a in x for v in G[a])))(G), repr(G)))
    for _ in range(6):
        c = r.randrange(11, 61); tasks.append(("nat", "HOM", (lambda c: (lambda x: c * x))(c), f"{c}*x"))
    for ti, (dom, kind, f, desc) in enumerate(tasks):
        loop3.set_dom(dom)
        rf, rh = random.Random(f"AR23-A-fit/{ti}"), random.Random(f"AR23-A-hidden/{ti}")
        if dom == "rel":
            fit_x = [rand_rel(rf, rf.choice((2, 3))) for _ in range(3)]
            hid = [rand_rel(rh, n) for n in range(2, 9) for _ in range(6)]
            size = lambda x: x[0]
        elif dom == "list":
            fit_x = [tuple(rf.choice((0, 1, 2, 3)) for _ in range(rf.randrange(1, 8))) for _ in range(3)]
            hid = [tuple(rh.choice((0, 1, 2, 3)) for _ in range(rh.randrange(1, 41))) for _ in range(40)]
            size = len
        else:
            fit_x = [rf.randrange(0, 301) for _ in range(3)]
            hid = [rh.randrange(0, 10 ** 6) for _ in range(40)]
            size = lambda x: x
        fit = [(x, f(x)) for x in fit_x]
        row = {"task": ti, "dom": dom, "kind": kind, "desc": desc[:90]}
        for arm in ("FACT", "ENUM", "SEARCH"):
            loop3.set_dom(dom)
            q = {"n": 0}

            def ask(x, q=q):
                q["n"] += 1; return f(x)
            t0 = time.process_time()
            info = {}
            if arm == "FACT":
                F, info = LF.construct(dom, fit, ask)
            elif arm == "ENUM":
                sp, info = LS.construct(dom, fit, ask, ask)
                F = LS.predictor(sp) if sp else None
            else:
                rq = random.Random(f"AR23-A-sq/{ti}")
                extra = [x for x in (hid[:0])]
                n = A16.first_l2(fit + [(x, f(x)) for x in (_like(dom, rq) for _ in range(row.get("FACT", {}).get("queries", 4)))])
                F = A16.l2_fn(n)
            cpu = time.process_time() - t0
            by = {}
            for x in hid:
                s = size(x) if dom != "nat" else ("<=5000" if x <= 5000 else ">5000")
                y = f(x); p = F(x) if F else None
                b = by.setdefault(str(s), [0, 0, 0])
                b[0 if p == y else (1 if p is None else 2)] += 1      # correct / abstain(None) / wrong
            ok = all(b[1] == 0 and b[2] == 0 for b in by.values())
            row[arm] = {"correct_all": ok, "constructed": F is not None, "queries": q["n"], "cpu": round(cpu, 4),
                        "by_size": by, "why": info.get("why"), "status": info.get("status"), "wrong_any": any(b[2] for b in by.values())}
        rows.append(row)
        print(ti, dom, kind, {a: (row[a]["correct_all"], row[a]["queries"], row[a]["why"]) for a in ("FACT", "ENUM", "SEARCH")}, flush=True)
    # growth of FACT predictions with the carrier size
    growth = {}
    F = rel_unif(random.Random("AR23-growth"))[0]
    loop3.set_dom("rel")
    for n in (2, 3, 4, 6, 8, 12, 16):
        rg = random.Random(f"AR23-growth/{n}")
        xs = [rand_rel(rg, n) for _ in range(20)]
        tracemalloc.start(); t0 = time.process_time()
        for x in xs:
            F(x)
        cpu = (time.process_time() - t0) / 20
        peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        growth[n] = {"cpu_per_prediction": round(cpu, 6), "peak_mb": round(peak / 2 ** 20, 3), "universe_log2": n * n}
        print("growth", n, growth[n], flush=True)
    json.dump({"rows": rows, "growth": growth}, open(os.path.join(OUT, "A_facts.json"), "w"), indent=1, default=str)


def _like(dom, r):
    if dom == "rel":
        return rand_rel(r, r.choice((2, 3)))
    if dom == "list":
        return tuple(r.choice((0, 1, 2, 3)) for _ in range(r.randrange(1, 8)))
    return r.randrange(0, 301)


if __name__ == "__main__":
    main()
