"""AR54 minimal engine (contract results/L3/L3_AR54_CONTRACT.md). One principle in place of C29R's paths:

  an answer is a relation over QUANTITIES, found by bottom-up enumeration with observational equivalence,
  decided by observations that separate the remaining candidates, and accepted only if it compresses the data.

Quantities (leaves): x, and every library law read at x (z_i = Z_i(x)); library laws are also unary operations
(Z_i applied to a sub-term). This covers C29R's L2/L1/L4 (terms over x, here of any size within the budget), C1/C2
(relation over a law's value) and LC (laws inside a term). With SELF on (arm M54S) the task's own table read at a
transformed input is a quantity too (the AR49 substrate, called when nothing else is found).
Every class keeps a few members, so candidates that agree on the examples are kept and a query is spent only where
they disagree (the probe pool the harness provides). No abstention: the shortest consistent candidate is answered
when queries run out; whether it was decided is recorded. Harness protocol as ar1_public/standards_memory.py."""
import json, math, os, sys, time
from pathlib import Path
from types import ModuleType
DEPLOY = Path(os.environ.get("AR1_DEPLOY", "."))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loop2, loop3
import l3s7_axiom as S7

CPU, MEMBERS, SPLIT_CANDS = 20.0, 6, 24
T0 = time.process_time()


def conv(v):
    return tuple(map(conv, v)) if isinstance(v, list) else v


def send(m):
    print(json.dumps(m), flush=True)


def big(v):
    try:
        return loop2.DOM["big"](v)
    except Exception:
        return False


def ev(t, env, lib):
    if isinstance(t, str):
        return env[t]
    a = ev(t[1], env, lib)
    if a is None:
        return None
    try:
        if len(t) == 2:
            v = lib[int(t[0][1:])](a) if t[0][0] == "Z" else loop2.UNARY[t[0]](a)
        else:
            b = ev(t[2], env, lib)
            v = None if b is None else loop2.BINARY[t[0]](a, b)
    except Exception:
        return None
    return None if v is None or big(v) else v


def size(t):
    return 1 if isinstance(t, str) else 1 + sum(size(c) for c in t[1:])


def candidates(ex, lib, budget_end):
    """members of the class whose value vector equals the labels, smallest first"""
    xs = [x for x, _ in ex]
    ys = tuple(y for _, y in ex)
    leaves = {"x": tuple(xs)}
    for i, f in enumerate(lib):
        try:
            v = tuple(f(x) for x in xs)
        except Exception:
            continue
        if all(a is not None for a in v):
            leaves[f"z{i}"] = v
    U = [(k, (lambda op: lambda a: op(a))(op)) for k, op in loop2.UNARY.items()] + [(f"Z{i}", f) for i, f in enumerate(lib)]
    B = list(loop2.BINARY.items())
    cls, lv = {}, {1: []}
    for name, v in leaves.items():
        if v not in cls:
            cls[v] = [name]; lv[1].append(v)
        elif len(cls[v]) < MEMBERS:
            cls[v].append(name)
    s = 1
    while ys not in cls or len(cls[ys]) < 2:
        s += 1
        if s > 40 or time.process_time() > budget_end:
            break
        new = []
        def put(w, t):
            if w in cls:
                if len(cls[w]) < MEMBERS:
                    cls[w].append(t)
            else:
                cls[w] = [t]; new.append(w)
        for v in lv[s - 1]:
            if time.process_time() > budget_end:
                break
            t = cls[v][0]
            for name, op in U:
                w = []
                for a in v:
                    try:
                        b = op(a)
                    except Exception:
                        b = None
                    if b is None or big(b):
                        w = None; break
                    w.append(b)
                if w is not None:
                    put(tuple(w), (name, t))
            if time.process_time() > budget_end:
                break
        for a in range(1, s - 1):
            for v1 in lv.get(a, []):
                t1 = cls[v1][0]
                for v2 in lv.get(s - 1 - a, []):
                    if time.process_time() > budget_end:
                        break
                    t2 = cls[v2][0]
                    for name, op in B:
                        w = []
                        for p, q in zip(v1, v2):
                            try:
                                b = op(p, q)
                            except Exception:
                                b = None
                            if b is None or big(b):
                                w = None; break
                            w.append(b)
                        if w is not None:
                            put(tuple(w), (name, t1, t2))
                if time.process_time() > budget_end:
                    break
            if time.process_time() > budget_end:
                break
        lv[s] = new
        if not new and ys not in cls:
            break
    return sorted(cls.get(ys, []), key=size)


def spec_of(t, lib_specs):
    used = sorted({int(n[1:]) for n in _names(t) if n[0] in "zZ"})
    remap = {i: j for j, i in enumerate(used)}
    return {"form": "M54", "t": repr(_ren(t, remap)), "laws": [lib_specs[i] for i in used], "size": size(t)}


def _names(t):
    if isinstance(t, str):
        return {t}
    return {t[0]} | set().union(*(_names(c) for c in t[1:]))


def _ren(t, m):
    if isinstance(t, str):
        return f"z{m[int(t[1:])]}" if t[0] == "z" else t
    h = f"Z{m[int(t[0][1:])]}" if t[0][0] == "Z" else t[0]
    return (h,) + tuple(_ren(c, m) for c in t[1:])


def bits(t, nlib):
    return 3.0 + size(t) * math.log2(len(loop2.UNARY) + len(loop2.BINARY) + 2 * nlib + 2)


def main():
    req = json.loads(sys.stdin.readline())
    pub = req["public"]
    dom = pub["domain"]
    loop3.set_dom(dom)
    opts = pub.get("m54") or {}
    task = pub["tasks"][0]
    tid = task["id"]
    ex = [(conv(x), conv(y)) for x, y in task["fit"] if y is not None]
    pool = [conv(x) for x in pub.get("probe_pool", [])]
    asked = {x for x, _ in ex}
    pool = [x for x in pool if x not in asked]
    lib_specs, lib = [], []
    for e in pub.get("library", []):
        try:
            p = S7.predictor(S7._norm(e["spec"]))
        except Exception:
            continue
        lib_specs.append(e["spec"]); lib.append(p)
    cap, q, decided = pub["query_cap"], 0, True
    end = T0 + CPU
    selfq = opts.get("self") and dom in ("nat", "list")
    first = T0 + CPU / 2 if selfq else end          # with self quantities: half the budget for each quantity source first
    found = candidates(ex, lib, first) if ex else []
    while found and q < cap and time.process_time() < end:
        cs = found[:SPLIT_CANDS]
        env = lambda x: dict({"x": x}, **{f"z{i}": f(x) for i, f in enumerate(lib)})
        choice = None
        for x in pool:
            try:
                e = env(x)
                if len({repr(ev(t, e, lib)) for t in cs}) > 1:
                    choice = x; break
            except Exception:
                continue
        if choice is None:
            break
        send(["observe", tid, choice])
        y = conv(json.loads(sys.stdin.readline()))
        q += 1; pool.remove(choice)
        if y is None:
            continue
        ex.append((choice, y))
        found = candidates(ex, lib, end)
    if found and q >= cap:
        decided = False
    spec = None
    if found:
        t = found[0]
        if bits(t, len(lib)) < sum(S7.vbits(y) for _, y in ex):
            spec = spec_of(t, lib_specs)
    status = None
    if spec is None and selfq and time.process_time() < end - 3.0:
        import l3substrate as QS, l3ar4_ss as SS

        class Obs:
            def __init__(s):
                s.all = list(ex); s.known = {}; s.queries = 0
            def y(s, x):
                if x in s.known:
                    return s.known[x]
                nonlocal q
                if q >= cap:
                    return None
                send(["observe", tid, x if not isinstance(x, tuple) else list(x)])
                v = conv(json.loads(sys.stdin.readline())); q += 1; s.queries += 1
                s.known[x] = v
                return v
        QS.CONF["verify"] = 0          # fresh points are still asked where they can be observed (up to verify_max);
        try:                           # where none can be, the evidence is the observations and the description length
            o = Obs()
            sp, _ = QS.discover(o, max(0.5, end - time.process_time() - 1.0), dom, SS.larger)
        except Exception:
            sp = None
        if sp is not None:
            data = [(x, y) for x, y in list(ex) + list(o.known.items()) if y is not None]
            if S7.LT(S7._norm(sp)) < sum(S7.vbits(y) for _, y in data):
                spec = sp
    if spec is None and selfq and ex and time.process_time() < end - 1.0:    # then the rest of the budget to the first
        found = candidates(ex, lib, end)
        if found and bits(found[0], len(lib)) < sum(S7.vbits(y) for _, y in ex):
            spec = spec_of(found[0], lib_specs); decided = False
    row = {"spec": spec, "status": status, "queries": q, "decided": decided, "cpu": round(time.process_time() - T0, 3)}
    send(["result", {"records": {tid: row}, "library": [{"id": tid, "spec": spec}] if spec else []}])


if __name__ == "__main__":
    main()
