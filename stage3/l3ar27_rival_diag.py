"""AR27 pre-contract diagnostic: for every WRONG answer of the baseline C26F, would a cross-path competitor plus at most
two distinguishing queries have exposed it? Competitors: FACT (rel) and l3struct construction (rel/list/nat), built from the
task's fit and the run's own observations with the oracle (their queries counted). Distinguishing inputs are drawn at random
from the sizes the task actually observed (never from the hidden set). Also run over VERIFIED answers (false-alarm check)."""
import json, random, time, collections, sys
import loop3, l3s7_axiom as S7, l3facts as LF, l3struct as LS, l3ar25_domain as D

R = "results/L3/ar26/runs"
SETS = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "X21", "X22", "R24"]
tup = lambda v: tuple(tup(a) for a in v) if isinstance(v, list) else v
LF.FIT_FALLBACK = LF.UNIT_BASE = True


WIDE = "--wide" in sys.argv     # observable range (verdict AR25 1): also sizes beyond the observed ones


def samples(dom, xs, r, k=40):
    if dom == "rel":
        ns = sorted({x[0] for x in xs}); ns = ns + list(range(max(ns) + 1, max(ns) + 4)) if WIDE else ns
        return [(n, r.getrandbits(n * n)) for n in (r.choice(ns) for _ in range(k))]
    if dom == "list":
        m = max(len(x) for x in xs); al = sorted({a for x in xs for a in x}) or [0, 1]; m = 2 * m + 2 if WIDE else m
        return [tuple(r.choice(al) for _ in range(r.randrange(0, m + 1))) for _ in range(k)]
    m = max(xs); m = 10 * m + 10 if WIDE else m
    return [r.randrange(0, m + 1) for _ in range(k)]


def safe(p, x):
    try:
        return p(x)
    except Exception:
        return None


def main(verdicts=("WRONG",), limit=None):
    out = collections.Counter(); rows = []
    for s in SETS:
        T = {(t.name, t.generation): t for t in D.tasks_of(s)}
        for e in json.load(open(f"{R}/{s}_C26F.json")):
            if e["verdict"] not in verdicts or e["domain"] not in ("rel", "list", "nat") or not e.get("spec"):
                continue
            t = T[(e["name"], e["generation"])]; dom = t.domain; loop3.set_dom(dom)
            ev = list(t._fit()) + [(tup(x), tup(y)) for x, y in e["trace"] if y is not None]
            H = S7.predictor(S7._norm(e["spec"])); q = collections.Counter()

            def ask(x, q=q):
                q["n"] += 1; return t.function(x)
            comps = []
            t0 = time.process_time()
            if dom == "rel":
                try:
                    F, _ = LF.construct(dom, ev, ask)
                    if F: comps.append(("FACT", F))
                except Exception:
                    pass
            try:
                sp, _ = LS.construct(dom, ev, ask, ask)
                if sp: comps.append(("STRUCT", LS.predictor(sp)))
            except Exception:
                pass
            cpu = time.process_time() - t0
            r = random.Random(f"AR27-diag/{s}/{e['name']}")
            res = "no competitor"; dq = 0
            for name, C in comps:
                xs = [x for x in samples(dom, [x for x, _ in ev], r) if safe(C, x) is not None and safe(C, x) != safe(H, x)]
                if not xs:
                    res = res if res != "no competitor" else "competitor agrees"; continue
                for x in xs[:2]:
                    dq += 1; y = t.function(x)
                    if safe(H, x) != y:
                        res = f"exposed by {name}"; break
                if res.startswith("exposed"):
                    break
                res = "competitor refuted"
            out[e["verdict"], res] += 1
            rows.append([s, e["name"], e["verdict"], (e["spec"] or {}).get("form"), res, q["n"], dq, round(cpu, 2)])
            print(rows[-1], flush=True)
    return out, rows


if __name__ == "__main__":
    vs = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ("WRONG",)
    out, rows = main(vs)
    json.dump({"counts": {f"{a}|{b}": v for (a, b), v in out.items()}, "rows": rows},
              open(f"results/L3/ar27/diag_rival_{'_'.join(vs)}{'_wide' if WIDE else ''}.json", "w"), indent=1)
    print(dict(out))
