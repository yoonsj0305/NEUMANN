"""AR28 pre-contract audit: is every adopted rel law equivariant (exhaustive n <= 3), by form and by the forms of the
knowledge it calls? Source: C27A runs (all sets)."""
import json, collections
import loop3, l3s7_axiom as S7, l3equiv as E
R = "results/L3/ar27/runs"
S = ["eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3", "X21", "X22", "R24", "L26"]


def kforms(sp, acc):
    if isinstance(sp, dict):
        acc.add(sp.get("form"))
        for k in ("concept", "ops"):
            v = sp.get(k)
            if isinstance(v, dict) and "form" in v:
                kforms(v, acc)
            elif isinstance(v, dict):
                for w in v.values():
                    kforms(w, acc)
    return acc


loop3.set_dom("rel")
c = collections.Counter(); bad = []
for s in S:
    for e in json.load(open(f"{R}/{s}_C27A.json")):
        if e["domain"] != "rel" or not e["spec"]:
            continue
        fs = kforms(e["spec"], set())
        ok = E.equivariant_exhaustive(S7.predictor(S7._norm(e["spec"])))
        key = (e["spec"]["form"], "uses STRUCT" if "STRUCT" in fs - {e["spec"]["form"]} or e["spec"]["form"] == "STRUCT" else "-", ok)
        c[key] += 1
        if not ok and "STRUCT" not in fs:
            bad.append([s, e["name"], e["spec"]["form"], sorted(f for f in fs if f)])
out = {"counts": {"|".join(map(str, k)): v for k, v in sorted(c.items(), key=str)}, "non_equivariant_without_STRUCT": bad}
json.dump(out, open("results/L3/ar28/audit_equivariance.json", "w"), indent=1)
print(out)
