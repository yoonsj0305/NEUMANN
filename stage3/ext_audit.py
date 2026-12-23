"""Why do external sequences stay unsolved? Failure audit (evaluator side, analysis only: no engine reads this file or its results).
It extends the AR56 audit (same rule, same horizon) to the two residual layers the solver has, and completes every level.

For a sequence with 16 shown terms:
  A  every structure of at most 5 operations over (x, r1, r2, r3) and the nat operations, on the table itself and on its first and
     second differences, that reproduces the shown terms (complete by size, ext_horizon.c), and what it predicts for the judged terms
  B  the same with at most 4 operations when the constants 1..12 are free (a wider net that only the evaluator uses)
  C  on all terms listed in OEIS: a linear recurrence with at most three lags and a polynomial of degree <= 3 in n, on the table or its
     first or second differences ("lag3"); any recurrence with constant coefficients of order <= 12 or a short polynomial one ("rec")
Classes, first match:
  budget       A holds a right structure: it is in the language and short; only the search did not reach it
  longer       B or lag3 holds: it is in the language, but the evaluator's structure has more than 5 operations
  information  A holds only wrong structures: the shown terms do not single out the right law among short ones
  lags         rec holds: the law needs quantities the language lacks (more than three lags)
  range        nothing of the above: no structure within the horizon. Beyond it nothing is claimed
Usage: python3 ext_audit.py <set> <part> <parts>      sets: ABS SEP AR55 AR56 AR58 AR59   -> results/L3/ext/<set>_<part>.jsonl"""
import ctypes, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); L3 = os.path.join(HERE, "results/L3"); OUT = os.path.join(L3, "ext")
from abs_enum import OPS, ev
from abs_lang import ops
SO, SEQ, P = "/tmp/ext_horizon.so", "/tmp/oeischk/oeisdata/seq", (1 << 61) - 1
if not os.path.exists(SO):
    subprocess.run(["gcc", "-O3", "-march=native", "-fno-math-errno", "-ffp-contract=off", "-shared", "-fPIC", "-o", SO, os.path.join(HERE, "ext_horizon.c"), "-lm"], check=True)
_L = ctypes.CDLL(SO); D, I64, I32, Q = ctypes.c_double, ctypes.c_int64, ctypes.c_int32, ctypes.POINTER
_L.enum_lang.argtypes = [ctypes.c_int] * 3 + [Q(D), Q(D), ctypes.c_int, Q(I32), ctypes.c_int, Q(I32), ctypes.c_int, I64, D, D, Q(I64), Q(I32), ctypes.c_int, Q(I64), Q(I64), Q(ctypes.c_int), Q(I64), Q(ctypes.c_int)]
_L.hit_total.restype = I64
LV, CONST = ("x", "r1", "r2", "r3"), tuple(range(1, 13)); CENV = {str(c): c for c in CONST}


def horizon(tab, M, consts=()):
    """(terms that reproduce the table, at most 64, smallest first; their number; completed?; vectors per level)"""
    xs = [n for n in sorted(tab) if n - 3 in tab]; m = len(xs); ys = [tab[n] for n in xs]; names = LV + tuple(map(str, consts))
    cols = [xs] + [[tab[n - k] for n in xs] for k in (1, 2, 3)] + [[c] * m for c in consts]; flat = [float(v) for c in cols for v in c]
    if max(max(flat), max(ys)) > 1e15 or min(ys) < 0: return [], 0, False, []
    a, st, ck, cut, sz, nl, out, no = I64(0), I64(0), I64(0), ctypes.c_int(0), (I64 * 64)(), ctypes.c_int(0), (I32 * 64)(), (I32 * 1)()
    r = _L.enum_lang(len(cols), 4, m, (D * len(flat))(*flat), (D * m)(*map(float, ys)), 0, no, 0, no, M, 0, 1e-30, 1e30, ctypes.byref(a), out, 64, ctypes.byref(st), ctypes.byref(ck), ctypes.byref(cut), sz, ctypes.byref(nl)); T = []
    for i in range(_L.hit_count()):
        _L.hit_get(i, out); p = [0]

        def rd():
            o = out[p[0]]; p[0] += 1
            return names[o - 100] if o >= 100 else (OPS[o], rd()) if o < 5 else (OPS[o], rd(), rd())
        T.append(rd())
    return T, _L.hit_total(), r == 0, list(sz[:nl.value])


def predict(t, tabs, last):
    """values up to index last from a term that explains tabs[-1], the k-th difference of tabs[0]"""
    e = dict(tabs[-1])
    for n in range(max(e) + 1, last + 1):
        v = ev(t, {"x": n, "r1": e[n - 1], "r2": e[n - 2], "r3": e[n - 3], **CENV})
        if v is None: return None
        e[n] = v
    for low in reversed(tabs[:-1]):
        f = dict(low)
        for n in range(max(f) + 1, last + 1): f[n] = f[n - 1] + e[n]
        e = f
    return e


def layers(offset, shown, k=3):
    tabs = [{offset + i: v for i, v in enumerate(shown)}]
    while len(tabs) < k:
        q = tabs[-1]; d = {n: q[n] - q[n - 1] for n in q if n - 1 in q}
        if min(d.values()) < 0: break
        tabs.append(d)
    return tabs


def structures(offset, terms, judged, M, consts=()):
    """per layer: what reproduces the shown terms, split by whether it is right on the judged ones"""
    tabs, out, last, want = layers(offset, terms[:16]), [], offset + 15 + judged, terms[16:16 + judged]
    for k in range(len(tabs)):
        T, tot, done, sizes = horizon(tabs[k], M, consts); good, bad, fut = [], [], set()
        for t in T:
            e = predict(t, tabs[:k + 1], last); w = None if e is None else [e[n] for n in range(offset + 16, last + 1)]
            (good if w == want else bad).append(t); fut.add(None if w is None else tuple(w))
        out.append({"layer": k, "complete": done, "total": tot, "good": len(good), "bad": len(bad), "futures": len(fut), "good_min": min(map(ops, good), default=None), "bad_min": min(map(ops, bad), default=None),
                    "good_term": min(good, key=ops) if good else None, "bad_term": min(bad, key=ops) if bad else None, "sizes": sizes})
    return out


# ---------------------------------------------------------------- recurrences on all listed terms (modulo a 61-bit prime)
def listed(a):
    s = "".join(l[11:].strip() + "," for l in open(f"{SEQ}/{a[:4]}/{a}.seq", encoding="utf-8", errors="replace") if l[0] == "%" and l[1] in "STU")
    return [int(x) for x in s.split(",") if x.strip()][:60]


def null(M, nc):
    """a non-zero vector with M x = 0, or None"""
    M = [r[:] for r in M]; piv = []; r = 0
    for c in range(nc):
        k = next((i for i in range(r, len(M)) if M[i][c] % P), None)
        if k is None:
            x = [0] * nc; x[c] = 1
            for i, pc in enumerate(piv): x[pc] = -M[i][c] % P
            return x
        M[r], M[k] = M[k], M[r]; inv = pow(M[r][c], P - 2, P); M[r] = [v * inv % P for v in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c]:
                f = M[i][c]; M[i] = [(a - f * b) % P for a, b in zip(M[i], M[r])]
        piv.append(c); r += 1
    return None


def recur(t, order, deg, poly, skip, margin=6):
    """sum_i p_i(n) a(n-i) = q(n), deg p_i <= deg, deg q <= poly (-1: none), on every term after skip, with margin spare equations"""
    nu = (order + 1) * (deg + 1) + poly + 1; rows = [[t[n - i] * n ** d % P for i in range(order + 1) for d in range(deg + 1)] + [n ** d % P for d in range(poly + 1)] for n in range(order + skip, len(t))]
    if len(rows) < nu + margin: return False
    x = null(rows, nu); return x is not None and any(x[d] for d in range(deg + 1))


def lag3(t):
    for _ in range(3):
        if any(recur(t, o, 0, q, s) for s in range(4) for o in range(4) for q in (-1, 0, 1, 2, 3)): return True
        t = [b - a for a, b in zip(t, t[1:])]
    return False


def rec(t):
    return any(recur(t, o, 0, -1, s) for s in range(4) for o in range(13)) or any(recur(t, o, d, 1, s) for s in (0, 2) for o, d in ((1, 1), (1, 2), (2, 1), (1, 3), (2, 2), (3, 1), (3, 2), (2, 3)))


def classify(a, offset, terms, judged):
    A = structures(offset, terms, judged, 5); r = {"A": A}
    if any(l["good"] for l in A): c = "budget"
    else:
        r["B"] = B = structures(offset, terms, judged, 4, CONST); t = listed(a); r["lag3"] = lag3(t)
        c = "longer" if r["lag3"] or any(l["good"] for l in B) else "information" if any(l["bad"] for l in A) else "lags" if rec(t) else "range"
    return {"class": c, **r}


def items(name):
    j = lambda f: json.load(open(os.path.join(L3, f)))
    if name == "ABS":
        F, T = j("abs/fit.json"), j("abs/truth.json"); return [(o["id"], o["offset"], o["fit"] + T[g]["problems"][o["id"]]["judged"], 14) for g in ("E1", "E2", "E3", "E4", "E5") for k in ("eval", "learn") for o in F[g][k]]
    if name == "SEP":
        F, T = j("sep/sep_fit.json"), j("sep/sep_truth.json"); return [(o["id"], o["offset"], o["fit"] + t["judged"], 14) for s in F for o, t in zip(F[s], T[s])]
    if name == "AR56":
        import l3f4_audit; return [(i, o["offset"], o["terms"][:40], 24) for _, i, _, _, _, o in l3f4_audit.unsolved()]
    S = j("ar55/f55r_tasks.json")["tasks"] if name == "AR55" else [o for k in ("REL", "UNREL") for o in j("ar58/streams.json")[k]] if name == "AR58" else [o for k in ("REL59", "HID59", "UNREL59") for o in j("ar59/streams59.json")[k]]
    return [(o["id"], o["offset"], o["terms"][:30], 14) for o in S]


def load(name):
    """all classified sequences of a set"""
    r = {}
    for f in sorted(os.listdir(OUT)):
        if f.startswith(name + "_") and f.endswith(".jsonl"): r.update((d["id"], d) for d in map(json.loads, open(os.path.join(OUT, f))))
    return r


if __name__ == "__main__":
    name, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(OUT, exist_ok=True); t0 = time.time(); f = os.path.join(OUT, f"{name}_{part}.jsonl")
    done = {json.loads(l)["id"] for l in open(f)} if os.path.exists(f) else set()          # a stopped run continues where it was
    with open(f, "a") as h:
        for a, off, v, j in items(name)[part::parts]:
            if a not in done: h.write(json.dumps({"id": a, **classify(a, off, v, j)}) + "\n"); h.flush(); done.add(a)
    print(name, part, len(done), round(time.time() - t0), "s", flush=True)
