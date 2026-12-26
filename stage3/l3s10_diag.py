"""SR10 diagnosis (contract results/L3/L3_SR10_CONTRACT.md). Evaluator-side (uses reference functions): census of
relevant concepts (E), the diagnostic condition D, and the worker runs for C and A1 through the frozen deployment.
Usage: python3 l3s10_diag.py census DOM | dcond | crun DOM | report"""
import json, os, sys, time
import loop2, loop3, loop3_suite as S, vkernel as VK, splits
import l3s5_axiom as X, l3s7_axiom as S7
import l3w_host as H

OUT = "results/L3/sr10"
os.makedirs(OUT, exist_ok=True)
SPEC = {"nat": (0, 100000), "list": (0, 7), "rel": (1, 4)}
MAN = json.load(open("results/L3/FAMILY_MANIFEST.json"))
DEV = {tuple(p) for p in MAN["dev"]}
CONS = {tuple(p) for p in MAN["eval_sealed"]}
splits.guard(S7.PAIRS, S7.HASH, allow_eval=True)
DEPLOY = "/home/claude/neumann/deploy/neumann_worker"


def contains_r(t):
    return t == "r" or (isinstance(t, tuple) and any(contains_r(a) for a in t[1:]))


def census(dom):
    loop3.set_dom(dom)
    D, _ = VK.domain(dom, SPEC[dom])
    fams = [f for d, f in S7.PAIRS if d == dom]
    out = []
    for F in fams:
        refF = S.FAMILIES[dom][F]
        task = S.make_task(loop2.DOM, refF, f"dev1:{F}")
        fit = [(x, y) for p in ("train", "test", "valid") for x, y in task[p]]
        xs = [x for x, _ in fit]; ys = tuple(y for _, y in fit)
        yD = []
        for x in D:
            try:
                yD.append(refF(x))
            except Exception:
                yD.append(None)
        for G in fams:
            if G == F:
                continue
            t0 = time.process_time()
            refG = S.FAMILIES[dom][G]
            try:
                rs = tuple(refG(x) for x in xs)
            except Exception:
                continue
            if any(r is None for r in rs):
                continue
            found, tried = None, 0
            for t, s, v in X.enum_terms([("u", tuple(xs)), ("r", rs)], lambda t, i: X.ev_xr(t, xs[i], rs[i]), 3, cap=60000):
                if v != ys or not contains_r(t):
                    continue
                tried += 1
                ok = True
                for x, y in zip(D, yD):
                    if y is None:
                        continue
                    try:
                        r = refG(x)
                    except Exception:
                        r = None
                    if r is None or X.ev_xr(t, x, r) != y:
                        ok = False; break
                if ok:
                    found = (X._r(t), s); break
                if tried >= 5:
                    break
            if found:
                out.append({"F": F, "G": G, "t": found[0], "size": found[1], "F_set": "dev" if (dom, F) in DEV else "consumed",
                            "G_set": "dev" if (dom, G) in DEV else "consumed", "cpu": round(time.process_time() - t0, 2)})
                print(dom, F, "<-", G, found, flush=True)
    json.dump(out, open(f"{OUT}/census_{dom}.json", "w"), indent=1)


def learned_library(dom):
    """SR9 dev-session library, mapped back to family names"""
    lib = json.load(open(f"results/L3/sr9/runs/library_{dom}.json"))
    fams = [f for d, f in S7.PAIRS if d == dom and (d, f) in DEV]
    out = {}
    for seed, entries in lib.items():
        back = {H.opaque(dom, f, seed): f for f in fams}
        out[seed] = {back[e["id"]]: e for e in entries if e["id"] in back}
    return out


def crun(dom):
    """C: single-task session with only the relevant learned dev concepts; A1: same session without library"""
    cen = json.load(open(f"{OUT}/census_{dom}.json"))
    lib = learned_library(dom)
    H.WORKER_DIR = DEPLOY
    rel = {}
    for c in cen:
        if c["F_set"] == "consumed" and c["G_set"] == "dev":
            rel.setdefault(c["F"], []).append(c["G"])
    res = {}
    for F, Gs in sorted(rel.items()):
        for seed in X.SEEDS:
            entries = [lib[seed][G] for G in Gs if G in lib[seed]]
            for cond, library in (("C", entries), ("A1", [])):
                r, back, n_obs, rc = H.run_session("WG", dom, seed, [F], library)
                rec = list(r["records"].values())[0]
                rec["spec"] = H.rename(rec["spec"], back)
                res[f"{cond}|{F}|{seed}"] = {"spec": rec["spec"], "stage": rec["stage"], "cpu": rec["cpu"], "L_T": rec["L_T"],
                                             "L_D": rec["L_D"], "library": [e["id"] for e in library], "relevant": Gs}
                print(cond, F, seed, rec["stage"], rec["spec"] and rec["spec"]["form"], rec["cpu"], flush=True)
    json.dump(res, open(f"{OUT}/crun_{dom}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "census":
        census(sys.argv[2])
    elif cmd == "crun":
        crun(sys.argv[2])
