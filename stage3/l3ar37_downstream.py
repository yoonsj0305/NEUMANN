"""AR37 downstream (contract results/L3/L3_AR37_CONTRACT.md). As AR36, plus requirements that are intervals of an
acquired order: a requirement per observation is a list of atoms - a value, or an interval [lo, hi] of an order - and an
upward class matches when each observation's value lies in one of its atoms (membership by the order's join; interval
members are never enumerated). Descent continues from value atoms only; an interval atom can only be met at the leaf.
Arms: ENUM (<= 4), B0 (upward <= 2), BLS (set-form laws of the AR37 acquisition only = representation ablation),
BL2 (set + interval laws). Usage: python3 l3ar37_downstream.py <laws.json> <rows.jsonl>"""
import json, sys, time, ast, resource
resource.setrlimit(resource.RLIMIT_AS, (2500 * 2 ** 20, 2500 * 2 ** 20))
import loop2, loop3
import l3s5_axiom as X, l3invgen as G, l3invgen2 as G2, l3ar25_domain as D
from l3ar36_downstream import enum_forward, hidden_ok, SETS, K_UP, D_DOWN

K_ENUM = 4


def bidir2(xs, ys, laws, use_interval=True):
    cls = {}
    for t, s, v in X.enum_terms([("x", tuple(xs))], lambda t, i: X.ev_x(t, xs[i]), K_UP, cap=150000):
        if any(a is None for a in v):
            continue
        cls.setdefault(v, t)
    vecs = list(cls.items())
    memo = {}

    def contains(atoms, val):
        for at in atoms:
            if at[0] == "v":
                if at[1] == val:
                    return True
            elif G2.leq(at[1], at[2], val) and G2.leq(at[1], val, at[3]):
                return True
        return False

    def match(req):
        for v, t in vecs:
            if all(contains(req[i], v[i]) for i in range(len(req))):
                return t
        return None

    def pre(law, op, side, a, y):
        """atoms for the unknown argument given one target value y"""
        if law["form"] == "set":
            return [("v", c) for c in G.candidates(law["gens"], op, side, a, y)]
        if not use_interval:
            return []
        iv = G2.interval_of(law, y if side == "u" else a, y)
        if iv is None or G._apply(op, side, a, iv[0]) != y or G._apply(op, side, a, iv[1]) != y:
            return []                         # the law describes a preimage only when y is reached: both ends checked forward
        return [("iv", law["order"], iv[0], iv[1])]

    def step(req, op, side, a_vec, law):
        nreq = []
        for i, atoms in enumerate(req):
            out = []
            for at in atoms:
                if at[0] != "v":
                    return None                       # no descent from an interval atom
                out += pre(law, op, side, None if a_vec is None else a_vec[i], at[1])
            if not out:
                return None
            nreq.append(tuple(sorted(set(out), key=repr)))
        return tuple(nreq)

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
            nreq = step(req, f, "u", None, law)
            if nreq:
                sub = down(nreq, d - 1)
                if sub is not None:
                    res = (f, sub); break
        if res is None:
            for g in loop2.BINARY:
                for side in ("right", "left"):
                    law = laws.get((g, side))
                    if law is None:
                        continue
                    for v, st in vecs:
                        nreq = step(req, g, side, v, law)
                        if nreq:
                            sub = down(nreq, d - 1)
                            if sub is not None:
                                res = (g, st, sub) if side == "right" else (g, sub, st); break
                    if res is not None:
                        break
                if res is not None:
                    break
        memo[key] = res
        return res

    return down(tuple((("v", y),) for y in ys), D_DOWN)


def load(p):
    d = json.load(open(p)); out = {}
    for dom, rec in d.items():
        L = {}
        for k, v in rec["laws"].items():
            law = ast.literal_eval(v)
            L[tuple(k.split("/"))] = law
        out[dom] = L
    return out


def main(lawp, outp):
    laws = load(lawp)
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
            L = laws.get(t.domain, {})
            Ls = {k: v for k, v in L.items() if v["form"] == "set"}
            row = {"set": s, "task": t.name, "gen": t.generation, "dom": t.domain}
            for arm, fn in (("ENUM", lambda: enum_forward(xs, ys, K_ENUM)), ("B0", lambda: enum_forward(xs, ys, K_UP)),
                            ("BLS", lambda: bidir2(xs, ys, Ls)), ("BL2", lambda: bidir2(xs, ys, L))):
                try:
                    t0 = time.process_time(); law = fn(); c = time.process_time() - t0
                    ok = hidden_ok(t, law, seen) if law is not None else None
                    row[arm] = {"found": law is not None, "ok": ok, "cpu": round(c, 4), "law": repr(law)[:120]}
                except MemoryError:
                    row[arm] = {"found": False, "ok": None, "cpu": None, "error": "MEMORY"}
                except Exception as e:
                    row[arm] = {"found": False, "ok": None, "cpu": None, "error": repr(e)[:160]}
            fo.write(json.dumps(row) + "\n"); fo.flush()
    fo.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
