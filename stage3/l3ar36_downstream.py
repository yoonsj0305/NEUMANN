"""AR36 step 2 (contract results/L3/L3_AR36_CONTRACT.md): does acquired preimage knowledge change problem solving?
Task: an L2 law y = t(x) (terms of x, the engine's exact fragment) from a task's fit; checked on hidden inputs.
ENUM: forward enumeration of terms up to size K = 4, first term whose value vector equals the targets.
BIDIR-0 (knowledge removed): upward classes up to size 2 only (= ENUM restricted to size 2).
BIDIR-L: upward classes up to size 2 + downward requirements through operations that have an acquired preimage law
(l3invgen generators, forward-filtered), downward depth <= 2 (total size <= 4); an operation without a law is not
traversed (undecided, never taken as absence).
Usage: python3 l3ar36_downstream.py <laws.json> <rows.jsonl>"""
import json, sys, time, ast, resource
resource.setrlimit(resource.RLIMIT_AS, (2500 * 2 ** 20, 2500 * 2 ** 20))
import loop2, loop3
import l3s5_axiom as X, l3invgen as G, l3ar25_domain as D

SETS = ["X21", "X22", "R24", "L26", "eval1", "probe", "attention", "memory", "E1", "E2", "R1", "R2", "TC", "S1", "S2", "S3"]
K_ENUM, K_UP, D_DOWN = 4, 2, 2


def enum_forward(xs, ys, k, cap=150000):
    ys = tuple(ys)
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), k, cap=cap):
        if v == ys:
            return t
    return None


def bidir(xs, ys, laws, dom):
    cls = {}
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), K_UP, cap=150000):
        if any(a is None for a in v):
            continue
        cls.setdefault(v, t)
    vecs = list(cls.items())
    memo = {}

    def match(req):
        for v, t in vecs:
            if all(v[i] in req[i] for i in range(len(req))):
                return t
        return None

    def down(req, d):
        key = (req, d)
        if key in memo:
            return memo[key]
        hit = match(req)
        if hit is not None or d == 0:
            memo[key] = hit; return hit
        res = None
        for f in loop2.UNARY:
            law = laws.get((f, "u"))
            if law is None:
                continue
            nreq = []
            for y in (req[i] for i in range(len(req))):
                c = set()
                for yy in y:
                    c.update(G.candidates(law, f, "u", None, yy))
                if not c:
                    nreq = None; break
                nreq.append(frozenset(c))
            if nreq:
                sub = down(tuple(nreq), d - 1)
                if sub is not None:
                    res = (f, sub); break
        if res is None and d >= 1:
            for g in loop2.BINARY:
                for side in ("right", "left"):
                    law = laws.get((g, side))
                    if law is None:
                        continue
                    for v, st in vecs:                  # the known argument comes from an upward class
                        nreq = []
                        for i in range(len(req)):
                            c = set()
                            for yy in req[i]:
                                c.update(G.candidates(law, g, side, v[i], yy))
                            if not c:
                                nreq = None; break
                            nreq.append(frozenset(c))
                        if nreq:
                            sub = down(tuple(nreq), d - 1)
                            if sub is not None:
                                res = (g, st, sub) if side == "right" else (g, sub, st); break
                    if res is not None:
                        break
                if res is not None:
                    break
        memo[key] = res
        return res

    return down(tuple(frozenset([y]) for y in ys), D_DOWN)


def hidden_ok(task, t, seen):
    hs = [x for x in task._hidden(seen)][:60]
    if not hs:
        return None
    try:
        return all(X.ev_x(t, x) == task.function(x) for x in hs)
    except Exception:
        return False


def load(p):
    d = json.load(open(p)); out = {}
    for dom, rec in d.items():
        out[dom] = {tuple(k.split("/")): ast.literal_eval(v) for k, v in rec["laws"].items()}
    return out, {dom: rec["cpu"] for dom, rec in d.items()}


def main(lawp, outp):
    laws, acq = load(lawp)
    fo = open(outp, "w")
    for s in SETS:
        for t in D.tasks_of(s):
            if t.domain not in ("rel", "list", "nat"):
                continue
            loop3.set_dom(t.domain)
            fit = [(x, y) for x, y in t._fit() if y is not None]
            if len(fit) < 2:
                continue
            xs, ys = [x for x, _ in fit], [y for _, y in fit]
            seen = {x for x, _ in t._fit()}
            row = {"set": s, "task": t.name, "gen": t.generation, "dom": t.domain}
            try:
                for arm, fn in (("ENUM", lambda: enum_forward(xs, ys, K_ENUM)), ("B0", lambda: enum_forward(xs, ys, K_UP)),
                                ("BL", lambda: bidir(xs, ys, laws.get(t.domain, {}), t.domain))):
                    t0 = time.process_time(); law = fn(); c = time.process_time() - t0
                    row[arm] = {"found": law is not None, "ok": hidden_ok(t, law, seen) if law is not None else None,
                                "cpu": round(c, 4), "law": repr(law)[:120]}
            except MemoryError:
                row["MEMORY"] = True
            except Exception as e:                       # run 2: record evaluation errors per task (run 1 stopped)
                row["ERROR"] = repr(e)[:200]
            fo.write(json.dumps(row) + "\n"); fo.flush()
    fo.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
