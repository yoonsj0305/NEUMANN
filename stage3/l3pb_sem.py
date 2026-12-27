"""Phase B HB3 worker: evaluate one shared set of random nat terms with every evaluator of one engine directory.
Run with the engine directory first on sys.path (its own module copies). Prints JSON {evaluator: [[value|None|"EXC:T"]...]}.
Usage: python3 l3pb_sem.py <engine_dir> <terms.json> <out.json>"""
import json, sys
d, terms_p, out_p = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, d)
import os
os.chdir(d)
import loop2, loop3
loop3.set_dom("nat")
spec = json.load(open(terms_p))
T = [json.loads(t, object_hook=None) for t in spec["terms"]]


def tup(t):
    return t if isinstance(t, str) else tuple(tup(c) for c in t)


T = [tup(t) for t in T]
X = spec["inputs"]


def ren(t, a, b):
    return b if t == a else (t if isinstance(t, str) else (t[0],) + tuple(ren(c, a, b) for c in t[1:]))


E = {}
if "deploy" in d:
    import l3s4_axiom, l3_learn, l3s5_axiom, l3s7_axiom
    l3s5_axiom.MEMO = None
    E["C29R.l3s4.ev"] = lambda t, x: l3s4_axiom.ev(t, x, None)
    E["C29R.l3_learn.ev2"] = lambda t, x: l3_learn.ev2(ren(t, "x", "u"), x, None)
    E["C29R.l3s5.ev_x(loop2.safe)"] = lambda t, x: l3s5_axiom.ev_x(t, x)
    E["C29R.l3s7.lc_eval"] = lambda t, x: l3s7_axiom.lc_eval(t, x, {})
    E["C29R.loop2.run"] = lambda t, x: loop2.run(t, x, [])
else:
    import l3f55, l3lst
    loop3.set_dom("nat")
    E["AR.l3f55.ev"] = lambda t, x: l3f55.ev(t, {"x": x})
    E["AR.l3lst.ev"] = lambda t, x: l3lst.ev(t, {"x": x}, {})
    E["AR.loop2.safe"] = lambda t, x: loop2.safe(t, x, [])
res = {}
for name, f in E.items():
    col = []
    for t in T:
        row = []
        for x in X:
            try:
                v = f(t, x)
                row.append(v if (v is None or isinstance(v, int)) else f"VAL:{type(v).__name__}")
            except Exception as e:
                row.append(f"EXC:{type(e).__name__}")
        col.append(row)
    res[name] = col
json.dump({"ops": sorted(loop2.UNARY) + sorted(loop2.BINARY), "results": res}, open(out_p, "w"))
print("ok", len(T), list(E))
