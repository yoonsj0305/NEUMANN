"""AR48 sets (contract results/L3/L3_AR48_CONTRACT.md), built once before any run of the AR48 arms.
  S14  (evaluation, list): 16 H + 16 D tasks f(()) = c, f(x) = h(x, f(g(x))) with g one of the list domain's own
       decreasing measures (L2, size <= 2). H: contraction a in {0.5, 0.25}; D: a = 1 (signature of l3transfer).
       No L2 term (<= 4) reproduces f on the check sample; >= 8 distinct outputs; outputs of length <= 200.
       Fit: (), one list of length 1, one of length 2, 13 random lists of length 3..9 (16). Query cap 16.
  S14D (development, list): 4 H + 4 D, its own seed.
  S14N (dropped before any run: a nat decrement-class source cannot be built - the frozen nat REC predictor stops at
       depth 64, so a dec-recursion has no value on the judge's inputs; see the contract).
The generator knows each task's class by construction; no engine is run while building.
Usage: python3 l3ar48_lineages.py S14|S14D|S14N"""
import json, os, random, sys
import loop3
import l3s5_axiom as X, l3s7_axiom as S7
import l3ar_families as FAM, l3invent as INV, l3transfer as TR

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar48")
CFG = {"S14": ("AR48-S14", 16, 16), "S14D": ("AR48-S14D", 4, 4), "S14N": ("AR48-S14N", 12, 0)}
NAT_G = ["('dec', 'x')", "('dec', ('dec', 'x'))"]
_L2 = {}


def check_lists():
    r = random.Random("AR48-check")
    return [()] + [tuple(r.randrange(4) for _ in range(n)) for n in (1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 10, 12)]


def hidden_lists(r):
    return TR._universe(3) + [tuple(r.randrange(4) for _ in range(r.randint(4, 20))) for _ in range(64)]


def fit_lists(r):
    out = [(), (r.randrange(4),), (r.randrange(4), r.randrange(4))]
    while len(out) < 16:
        x = tuple(r.randrange(4) for _ in range(r.randint(3, 9)))
        if x not in out:
            out.append(x)
    return out


def l2_list():
    if "list" not in _L2:
        P = check_lists()
        _L2["list"] = {v for t, s, v in X.enum_terms([("x", tuple(P))], lambda t, i: X.ev_x(t, P[i]), 4, cap=400000)}
    return _L2["list"]


def classes():
    H, D = [], []
    for t, s in TR.measures("list"):
        a = TR.signature(t, "list")[0]
        (H if a in (0.5, 0.25) else D if a == 1.0 else []).append(X._r(t))
    return H, D


def list_task(r, gpool, hidden):
    P = check_lists()
    for _ in range(600):
        g = r.choice(gpool)
        h = FAM.rand_term(r, ["u", "r"], r.choice((1, 2, 3)), need="r")
        if h is None or "'r'" not in repr(X._r(h)):
            continue
        spec = {"form": "REC", "dom": "list", "g": g, "h": X._r(h), "c": list(r.choice(((), (0,), (1,)))), "size": 0}
        f = TR.predictor(spec)
        try:
            vs = [f(x) for x in hidden]
        except Exception:
            continue
        if not all(isinstance(v, tuple) and len(v) <= 200 for v in vs):
            continue
        v = tuple(f(x) for x in P)
        if len(set(v)) < 8 or v in l2_list():
            continue
        return spec
    return None


def build(name):
    seed, n1, n2 = CFG[name]
    r = random.Random(seed)
    out = []
    if name == "S14N":
        import l3ar47_lineages as L47
        loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
        hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
        while len(out) < n1:
            g = r.choice(NAT_G)
            h = FAM.rand_term(r, ["u", "r"], r.choice((1, 2, 3)), need="r")
            if h is None or "'r'" not in repr(X._r(h)):
                continue
            spec = {"form": "REC", "g": g, "h": X._r(h), "c": r.choice((0, 1)), "size": 0}
            f = INV.predictor(spec)
            if not L47.ok_values(f, hidden) or not L47.not_l2(f):
                continue
            if any(json.dumps(o["rec"]) == json.dumps(spec) for o in out):
                continue
            out.append({"name": f"{name}-N{len(out)}", "cls": "N", "rec": spec, "fit": FAM.inputs("nat", "fit23", r)})
            print(out[-1]["name"], json.dumps(spec), flush=True)
    else:
        loop3.set_dom("list"); X.STREAMS = X.LISTS = None
        hidden = hidden_lists(random.Random(seed + "-hidden"))
        H, D = classes()
        for cls, n, pool in (("H", n1, H), ("D", n2, D)):
            k = 0
            while sum(1 for o in out if o["cls"] == cls) < n and k < 400:
                k += 1
                spec = list_task(r, pool, hidden)
                if spec is None or any(json.dumps(o["rec"]) == json.dumps(spec) for o in out):
                    continue
                i = sum(1 for o in out if o["cls"] == cls)
                out.append({"name": f"{name}-{cls}{i}", "cls": cls, "rec": spec, "fit": [list(x) for x in fit_lists(r)]})
                print(out[-1]["name"], json.dumps(spec), flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": seed, "tasks": out}, open(os.path.join(OUT, f"families_{name}.json"), "w"), indent=1)


def _in_list(f):
    """the truth is evaluated with the list domain's operations whatever domain the host process has set"""
    import loop2

    def g(x):
        if (loop2.DOM or {}).get("name") != "list":
            loop3.set_dom("list")
        return f(x)
    return g


def tasks(T, name):
    data = json.load(open(os.path.join(OUT, f"families_{name}.json")))
    out = []
    if name == "S14N":
        loop3.set_dom("nat")
        hidden = FAM.inputs("nat", "hidden", random.Random(data["seed"] + "-hidden"))
        for o in data["tasks"]:
            f = INV.predictor(o["rec"])
            fit = [(x, f(x)) for x in o["fit"]]
            out.append(T(o["name"], "nat", 1, f, fit=lambda fit=fit: fit, hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": o["name"], "type": "N", "cap": 16, "macro": []}))
        return out
    loop3.set_dom("list")
    hidden = hidden_lists(random.Random(data["seed"] + "-hidden"))
    for o in data["tasks"]:
        f = _in_list(TR.predictor(o["rec"]))
        fit = [(tuple(x), f(tuple(x))) for x in o["fit"]]
        out.append(T(o["name"], "list", 1, f, fit=lambda fit=fit: fit, hidden=lambda ex: [x for x in hidden if x not in ex],
                     meta={"lineage": o["name"], "type": o["cls"], "cap": 16, "macro": []}))
    return out


if __name__ == "__main__":
    build(sys.argv[1])
