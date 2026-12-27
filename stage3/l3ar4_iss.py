"""AR4 A: incremental semantic space (contract results/L3/L3_AR4_CONTRACT.md, step A).
One enumeration per fragment (L2; C1 per memory item) over P = observed inputs + the first m points of the query pool,
classes = value vectors on P (observational equivalence on P). Discovery = classes that match the labels; verification =
those classes disagree on an unlabelled point of P; a query labels that point and only filters (no re-enumeration).
Grammar, caps, pool order, query rule and acceptance are those of STD-INC (l3ar3_stdinc.py); the only change is m, and
with "evidence" the termination of contract principle 3 (unresolved -> UNKNOWN, cut -> HYPOTHESIS).
Protocol: worker line JSON, public.probe_pool and public.iss = {"m": int, "evidence": bool}."""
import json, os, sys
from pathlib import Path
from types import ModuleType

DEPLOY = Path(os.environ["AR1_DEPLOY"])
sys.path.insert(0, str(DEPLOY))
sys.modules.setdefault("resource", ModuleType("resource"))
import loop3                       # noqa: E402
import l3s5_axiom as axiom         # noqa: E402
import l3s7_axiom as logic         # noqa: E402


def conv(v):
    return tuple(map(conv, v)) if isinstance(v, list) else v


def fragments(P, ys, library):
    """[(spec, vector on P)] of every class matching ys on the first len(ys) points, and whether any fragment was cut"""
    n = len(ys)
    axiom.COMPOSE = True
    caps = getattr(axiom, "CAP_HITS", None)
    c0 = caps[0] if caps else None
    out = [(dict(form="L2", t=repr(t), size=s), v) for t, s, v in
           axiom.enum_terms([("x", P)], lambda t, i: axiom.ev_x(t, P[i]), 4) if v[:n] == ys]
    for e in library:
        spec = logic._norm(e["spec"])
        pr = logic.predictor(spec)
        zs = []
        for x in P:
            try:
                zs.append(pr(x))
            except Exception:
                zs.append(None)
        if any(z is None for z in zs[:n]):
            continue
        zs = tuple(zs)
        out += [(dict(form="C1", t=repr(t), size=s, concept_family=f"lib:{e['id']}", concept=spec), v) for t, s, v in
                axiom.enum_terms([("u", P), ("r", zs)], lambda t, i: axiom.ev_xr(t, P[i], zs[i]), 3) if v[:n] == ys]
    nl = max(2, len(library))
    cut = None if caps is None else caps[0] != c0
    return sorted(out, key=lambda c: logic.LT(c[0], nl)), cut


def main():
    pub = json.loads(sys.stdin.readline())["public"]
    opt = pub.get("iss") or {}
    m, evidence = int(opt.get("m", 96)), bool(opt.get("evidence"))
    loop3.set_dom(pub["domain"])
    tid = pub["tasks"][0]["id"]
    samples = [(conv(x), conv(y)) for x, y in pub["tasks"][0]["fit"]]
    known = dict(samples)
    pool = [conv(x) for x in pub["probe_pool"] if conv(x) not in known][:m]
    P = tuple([x for x, _ in samples] + pool)
    ys = tuple(y for _, y in samples)
    library = pub["library"]
    vs, cut = fragments(P, ys, library)
    fit_count = len(vs)
    idx = {x: i for i, x in enumerate(P)}
    queries = 0
    open_pts = list(pool)
    for _ in range(pub["query_cap"]):
        top = vs if evidence else vs[:32]
        choice = next((x for x in open_pts if len({c[1][idx[x]] for c in top}) > 1), None)
        if choice is None:
            break
        print(json.dumps(["observe", tid, choice]), flush=True)
        y = conv(json.loads(sys.stdin.readline()))
        samples.append((choice, y)); open_pts.remove(choice); queries += 1
        i = idx[choice]
        vs = [c for c in vs if c[1][i] == y]                     # a label inside P only filters the space
    nl = max(2, len(library))
    ld = sum(logic.vbits(y) for _, y in samples)
    spec = vs[0][0] if vs and logic.LT(vs[0][0], nl) < ld else None
    split = [x for x in open_pts if len({c[1][idx[x]] for c in vs}) > 1]
    if not vs:
        state = "UNSOLVED"
    elif split:
        state = "UNKNOWN"                                         # classes still disagree on P after the query cap
    elif cut:
        state = "HYPOTHESIS"
    else:
        state = "VERIFIED(P)"
    status = None
    if evidence and spec is not None and state != "VERIFIED(P)":
        status = "UNKNOWN(unresolved classes)" if state == "UNKNOWN" else "UNKNOWN(hypothesis)"
    row = dict(spec=spec if status is None else None, hypothesis=spec if status else None, status=status, queries=queries,
               fit_candidates=fit_count, evidence={"state": state, "scope": f"OBS-EQ(P: {len(samples) - queries} observed + {m} pool)",
                                                   "classes_left": len(vs), "cut": cut, "split_points": len(split)})
    lib_out = [dict(id=tid, spec=spec)] if (spec and status is None) else []
    print(json.dumps(["result", dict(records={tid: row}, library=lib_out)]), flush=True)


if __name__ == "__main__":
    main()
