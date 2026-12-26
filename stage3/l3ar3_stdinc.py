"""AR3 f: STD-INC, a standard incremental synthesis baseline with memory (contract results/L3/L3_AR3_CONTRACT.md, f).
Same L2 / C1 term grammar, caps, query pool, query rule and acceptance as the Codex STD baseline
(ar1_public/standards_memory.py), but the version space is enumerated once over the observed inputs plus the query
pool (observational equivalence on all those points), and every new label only filters it (no re-enumeration).
Protocol: the same line JSON as the worker (law-session with public.probe_pool). Deployment modules from AR1_DEPLOY."""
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


def version_space(P, ys, library):
    """every term (one per value vector on P) whose values on the first len(ys) points equal ys"""
    n = len(ys)
    axiom.COMPOSE = True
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
    return sorted(out, key=lambda c: logic.LT(c[0], nl))


def main():
    pub = json.loads(sys.stdin.readline())["public"]
    loop3.set_dom(pub["domain"])
    tid = pub["tasks"][0]["id"]
    samples = [(conv(x), conv(y)) for x, y in pub["tasks"][0]["fit"]]
    known = dict(samples)
    pool = [conv(x) for x in pub["probe_pool"] if conv(x) not in known]
    P = tuple([x for x, _ in samples] + pool)
    ys = tuple(y for _, y in samples)
    library = pub["library"]
    vs = version_space(P, ys, library)
    fit_count = len(vs)
    idx = {x: i for i, x in enumerate(P)}
    queries = 0
    open_pts = list(pool)
    for _ in range(pub["query_cap"]):
        top = vs[:32]
        choice = next((x for x in open_pts if len({c[1][idx[x]] for c in top}) > 1), None)
        if choice is None:
            break
        print(json.dumps(["observe", tid, choice]), flush=True)
        y = conv(json.loads(sys.stdin.readline()))
        samples.append((choice, y)); open_pts.remove(choice); queries += 1
        i = idx[choice]
        vs = [c for c in vs if c[1][i] == y]                     # the new label only filters the version space
    nl = max(2, len(library))
    spec = vs[0][0] if vs and logic.LT(vs[0][0], nl) < sum(logic.vbits(y) for _, y in samples) else None
    row = dict(spec=spec, status=None, queries=queries, fit_candidates=fit_count)
    print(json.dumps(["result", dict(records={tid: row}, library=[dict(id=tid, spec=spec)] if spec else [])]), flush=True)


if __name__ == "__main__":
    main()
