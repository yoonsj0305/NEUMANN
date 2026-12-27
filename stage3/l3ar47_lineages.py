"""AR47 sets (contract results/L3/L3_AR47_CONTRACT.md), built once before any run of the AR47 arms.
  INV (expressivity): g1 = a self-related function f(0) = c, f(x) = h(x, f(g(x))) with a log-depth measure g; no L2 term
      (<= 4) reproduces it on 0..63. g2 = relation t(x, f(x)); g3 = f(s(x)) for an L2 s; g4 = another relation.
      Every generation: 16 fit points (fit23 inputs: 0, 1, 2 and 13 random < 200), its own query cap 16.
  CMP (compression): g1 = an L2 term T (size 3-4); g2, g3 = relations t(x, T(x)) whose full L2 term is longer than the
      L2 bound (no L2 term <= 4 fits) - expressible in the base grammar, only longer.
  S13  evaluation: seed "AR47-S13", INV 12 + CMP 6 lineages.   S13D  development: seed "AR47-S13D", INV 6 + CMP 2.
The generator knows each task's class by construction; no engine is run while building.
Usage: python3 l3ar47_lineages.py S13|S13D"""
import json, os, random, sys
import loop3
import l3s5_axiom as X, l3s7_axiom as S7
import l3ar_families as FAM, l3invent as INV

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar47")
CFG = {"S13": ("AR47-S13", 12, 6), "S13D": ("AR47-S13D", 6, 2)}
TRUE_G = ["('half', 'x')", "('dec', ('half', 'x'))", "('half', ('dec', 'x'))", "('half', ('half', 'x'))"]
P = list(range(0, 64))
_L2 = None


def l2_classes():
    global _L2
    if _L2 is None:
        _L2 = {v for t, s, v in X.enum_terms([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), 4, cap=400000)}
    return _L2


def ok_values(f, hidden):
    try:
        vs = [f(x) for x in hidden]
    except Exception:
        return False
    return all(isinstance(v, int) and 0 <= v <= 10 ** 12 for v in vs)


def not_l2(f):
    v = tuple(f(x) for x in P)
    return v not in l2_classes() and len(set(v)) >= 8


def inv_lineage(r, hidden):
    for _ in range(400):
        g = r.choice(TRUE_G)
        h = FAM.rand_term(r, ["u", "r"], r.choice((1, 2, 3)), need="r")
        if "'r'" not in repr(X._r(h)):
            continue
        spec = {"form": "REC", "g": g, "h": X._r(h), "c": r.choice((0, 1)), "size": 0}
        f = INV.predictor(spec)
        if not ok_values(f, hidden) or not not_l2(f):
            continue
        gens = {"1": {"kind": "rec", "spec": spec}}
        good = True
        for gname, kind in (("2", "rel"), ("3", "comp"), ("4", "rel")):
            for _ in range(200):
                if kind == "rel":
                    t = FAM.rand_term(r, ["u", "r"], r.choice((1, 2)) if gname == "2" else r.choice((2, 3)), need="r")
                    if "'r'" not in repr(X._r(t)):
                        continue
                    fn = (lambda t: lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(f(x)))(t)
                    d = {"kind": "rel", "t": X._r(t)}
                else:
                    s_ = FAM.rand_term(r, ["x"], r.choice((1, 2)), need="x")
                    if s_ == "x":
                        continue
                    fn = (lambda s_: lambda x: (lambda a: None if a is None or not isinstance(a, int) or a < 0 else f(a))(X.ev_x(s_, x)))(s_)
                    d = {"kind": "comp", "s": X._r(s_)}
                if ok_values(fn, hidden) and not_l2(fn):
                    gens[gname] = d
                    break
            else:
                good = False
        if good:
            return {"type": "INV", "rec": spec, "gens": gens}
    return None


def cmp_lineage(r, hidden):
    for _ in range(400):
        T = FAM.rand_term(r, ["x"], r.choice((3, 4)), need="x")
        fT = lambda x, T=T: X.ev_x(T, x)
        if not ok_values(fT, hidden) or len({fT(x) for x in P}) < 8:
            continue
        gens = {"1": {"kind": "l2", "t": X._r(T)}}
        good = True
        for gname in ("2", "3"):
            for _ in range(200):
                t = FAM.rand_term(r, ["u", "r"], r.choice((2, 3)), need="r")
                if "'r'" not in repr(X._r(t)):
                    continue
                fn = (lambda t: lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(fT(x)))(t)
                if ok_values(fn, hidden) and not_l2(fn):
                    gens[gname] = {"kind": "rel", "t": X._r(t)}
                    break
            else:
                good = False
        if good:
            return {"type": "CMP", "T": X._r(T), "gens": gens}
    return None


def functions(Ln):
    out = {}
    if Ln["type"] == "INV":
        f = INV.predictor(Ln["rec"])
    else:
        T = X._lit(Ln["T"]); f = lambda x, T=T: X.ev_x(T, x)
    for g, d in sorted(Ln["gens"].items(), key=lambda kv: int(kv[0])):
        if d["kind"] in ("rec", "l2"):
            out[g] = f
        elif d["kind"] == "rel":
            t = X._lit(d["t"]); out[g] = (lambda t: lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(f(x)))(t)
        else:
            s_ = X._lit(d["s"]); out[g] = (lambda s_: lambda x: (lambda a: None if a is None or not isinstance(a, int) or a < 0 else f(a))(X.ev_x(s_, x)))(s_)
    return out


def build(name):
    seed, n_inv, n_cmp = CFG[name]
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    r = random.Random(seed)
    lineages = []
    for typ, n, fn in (("INV", n_inv, inv_lineage), ("CMP", n_cmp, cmp_lineage)):
        k = 0
        while sum(1 for L in lineages if L["type"] == typ) < n and k < 2000:
            k += 1
            Ln = fn(r, hidden)
            if Ln is None:
                continue
            sig = json.dumps(Ln.get("rec") or Ln.get("T"))
            if any(json.dumps(L.get("rec") or L.get("T")) == sig for L in lineages):
                continue
            i = sum(1 for L in lineages if L["type"] == typ)
            Ln["name"] = f"{name}-{typ}{i}"
            for g in Ln["gens"]:
                Ln["gens"][g]["fit"] = FAM.inputs("nat", "fit23", r)
            lineages.append(Ln)
            print(name, Ln["name"], json.dumps(Ln.get("rec") or Ln.get("T")), flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": seed, "lineages": lineages}, open(os.path.join(OUT, f"families_{name}.json"), "w"), indent=1)


def tasks(T, name):
    data = json.load(open(os.path.join(OUT, f"families_{name}.json")))
    loop3.set_dom("nat")
    hidden = FAM.inputs("nat", "hidden", random.Random(data["seed"] + "-hidden"))
    out = []
    for Ln in data["lineages"]:
        F = functions(Ln)
        for g, f in F.items():
            fit = [(x, f(x)) for x in Ln["gens"][g]["fit"]]
            out.append(T(f"{Ln['name']}-g{g}", "nat", int(g), f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": Ln["name"], "type": Ln["type"], "cap": 16, "macro": []}))
    return out


if __name__ == "__main__":
    build(sys.argv[1])
