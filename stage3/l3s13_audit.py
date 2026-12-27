"""SR13 evaluator-side audit (contract: report only): do the 184 laws adopted by PF1 D hold on structured inputs far
outside the observation distribution? rel: single long cycles, long paths, two disjoint cycles, n = 8-16;
list: random lists of length 40-60; nat: values 10^6-10^12. Reference functions are the judge."""
import glob, json, random
import loop3, loop3_suite as S, l3s7_axiom as S7

def rel_inputs():
    out = []
    def R(n, edges):
        return (n, sum(1 << (i * n + j) for i, j in edges))
    for n in range(8, 17):
        out.append(R(n, [(i, (i + 1) % n) for i in range(n)]))                    # cycle
        out.append(R(n, [(i, i + 1) for i in range(n - 1)]))                       # path
        for a in range(2, n - 1):
            b = n - a
            out.append(R(n, [(i, (i + 1) % a) for i in range(a)] + [(a + i, a + (i + 1) % b) for i in range(b)]))
    return out

def list_inputs():
    r = random.Random(5); return [tuple(r.randrange(4) for _ in range(r.randrange(40, 61))) for _ in range(200)]

def nat_inputs():
    r = random.Random(5); return [int(10 ** (6 + 6 * r.random())) for _ in range(200)]

GEN = {"rel": rel_inputs, "list": list_inputs, "nat": nat_inputs}
out = {}
for f in sorted(glob.glob("results/L3/pf1/pf1_*.json")):
    d = json.load(open(f)); dom = d["domain"]; loop3.set_dom(dom); xs = GEN[dom]()
    for run in d["runs"]:
        if run["arm"] != "D":
            continue
        # PF1 rows do not keep the laws; re-derive from the stored session results is not available -> skipped
out_note = "PF1 rows do not store the adopted laws"
laws = {}
for dom in ("nat", "list", "rel"):
    for k, r in json.load(open(f"results/L3/sr12/runs_v2/D_{dom}.json"))["results"].items():
        if r["spec"] is not None:
            laws[(dom,) + tuple(k.split("|"))] = r["spec"]
fails = []
for (dom, fam, seed), spec in sorted(laws.items()):
    loop3.set_dom(dom); xs = GEN[dom](); ref = S.FAMILIES[dom][fam]; p = S7.predictor(spec)
    bad = 0; first = None
    for x in xs:
        try:
            y = ref(x)
        except Exception:
            continue
        if y is None:
            continue
        if p(x) != y:
            bad += 1; first = first or x
    if bad:
        fails.append({"domain": dom, "family": fam, "seed": seed, "form": spec["form"], "fails": bad, "of": len(xs), "first_scale": first[0] if dom == "rel" else (len(first) if dom == "list" else first)})
res = {"laws_checked": len(laws), "laws_failing": len(fails), "fails": fails,
       "inputs": {d: len(GEN[d]()) for d in GEN}, "note": "laws from SR12 D' development run (identical to the frozen deployment on all 196 attempts)"}
json.dump(res, open("results/L3/sr13_audit.json", "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str)[:3000])
