"""AR9 TRACK D (contract D-H1, offline small experiment): cross-domain structural transfer of law skeletons.

Skeleton of a law = its term shape with every operation replaced by its arity class (U1 / B2) and leaves kept
(x / u / r): no operation names, so no surface (name) similarity. Step 1 (diagnostic): skeletons of the verified L2
answers of I8 per domain (public + E/R runs of AR8 runsF and dev196), and how many skeletons of each domain occur in
another domain. Step 2 (transfer test): for each verified L2 task of the target domain, search only terms whose
skeleton occurs among the OTHER domains' answers (transfer) against the full L2 enumeration (control, same target
knowledge = none); count candidates evaluated, CPU, and whether the same law (by hidden-point equality) is found.
Usage: python3 l3ar9_trackD.py"""
import ast, json, os, time
from collections import defaultdict
import loop2, loop3
import l3ar_harness as H, l3s5_axiom as X

SETS = ("eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2")


def skel(t):
    if isinstance(t, str):
        return t if t in ("x", "u", "r") else "x"
    return ("B" if len(t) == 3 else "U",) + tuple(skel(a) for a in t[1:])


def answers():
    out = defaultdict(list)              # domain -> [(set, name, term)]
    for s in SETS:
        for r in json.load(open(f"results/L3/ar8/runsF/{s}_I8.json")):
            sp = r.get("spec") or {}
            if r["verdict"] == "VERIFIED" and sp.get("form") == "L2":
                t = sp["t"]; t = "x" if t == "x" else ast.literal_eval(t)
                out[r["domain"]].append((s, r["name"], t))
    for d in ("nat", "list", "rel"):
        for k, v in json.load(open(f"results/L3/ar8/dev196/dev196_I8_{d}.json"))["results"].items():
            sp = v.get("spec") or {}
            if sp.get("form") == "L2":
                t = sp["t"]; t = "x" if t == "x" else ast.literal_eval(t)
                out[d].append(("dev196", k, t))
    return out


def task_of(s, name):
    ts = H.family_tasks(s) if s in ("E1", "E2", "R1", "R2") else H.public_tasks(s)
    return [t for t in ts if t.name == name][0]


def main():
    A = answers()
    S = {d: {skel(t) for _, _, t in v} for d, v in A.items()}
    diag = {}
    for d in S:
        others = set().union(*[S[e] for e in S if e != d])
        diag[d] = {"answers": len(A[d]), "skeletons": len(S[d]), "shared_with_other_domains": len(S[d] & others),
                   "answers_with_shared_skeleton": sum(1 for _, _, t in A[d] if skel(t) in others)}
    print(json.dumps(diag))
    test = []
    X.STREAMS = X.LISTS = None
    for d in ("list", "nat", "rel"):
        others = set().union(*[S[e] for e in S if e != d])
        for s, name, t in A[d]:
            if s == "dev196" or skel(t) not in others:
                continue
            task = task_of(s, name); loop3.set_dom(d)
            fit = task._fit(); xs = [x for x, _ in fit]; ys = tuple(y for _, y in fit)
            L = [("x", tuple(xs))]; ev = lambda u, i: X.ev_x(u, xs[i])
            t0 = time.process_time(); nf = 0; full = None
            for u, sz, v in X.enum_terms(L, ev, 4, 150000):
                nf += 1
                if v == ys:
                    full = u; break
            cf = time.process_time() - t0
            t0 = time.process_time(); nt = 0; tr = None
            for u, sz, v in X.enum_terms(L, ev, 4, 150000):
                if skel(u) not in others:
                    continue
                nt += 1
                if v == ys:
                    tr = u; break
            ct = time.process_time() - t0
            test.append({"domain": d, "task": f"{s}:{name}", "control_law": repr(full), "control_candidates_checked": nf,
                         "transfer_law": repr(tr), "transfer_candidates_checked": nt, "same_law": full == tr,
                         "cpu_control": round(cf, 3), "cpu_transfer": round(ct, 3)})
    out = {"diagnostic": diag, "transfer_test": test,
           "summary": {"tasks": len(test), "same_law": sum(r["same_law"] for r in test),
                       "candidates_control": sum(r["control_candidates_checked"] for r in test),
                       "candidates_transfer": sum(r["transfer_candidates_checked"] for r in test),
                       "cpu_control": round(sum(r["cpu_control"] for r in test), 2), "cpu_transfer": round(sum(r["cpu_transfer"] for r in test), 2)}}
    os.makedirs("results/L3/ar9/D", exist_ok=True)
    json.dump(out, open("results/L3/ar9/D/trackD.json", "w"), indent=1, default=str)
    print(json.dumps(out["summary"]))


if __name__ == "__main__":
    main()
