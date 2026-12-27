"""AR49 sets (contract results/L3/L3_AR49_CONTRACT.md), built once before any run of the AR49 arms.
  R1 (nat): f(0) = c, f(x) = h(x, f(g(x))), g in {half, dec.half, half.dec, half.half}, h of size 1..3 - the AR47
      class on a fresh seed (independent test). Not L2 (<= 4) on 0..63, >= 8 values, values <= 1e12 on the judge range.
  R2 (nat): two self-references f(0) = c, f(x) = h(x, f(g1(x)), f(g2(x))), g1 != g2 from the same four, h of size 1..3
      using both. Additionally NOT reproducible on 0..63 by any single self-reference of the AR47 grammar
      (I47b's measures x relations <= 3), i.e. outside the given form.
  L1 (list): the AR48 list class (any of the list domain's decreasing measures), fresh seed.
  S15 (evaluation): R1 12, R2 12, L1 8.  S15D (development): R1 3, R2 3, L1 2.
Fit: nat fit23 (16), list as AR48 (16). Query cap 16. No engine is run while building.
Usage: python3 l3ar49_lineages.py S15|S15D"""
import json, os, random, sys
import loop3, loop2
import l3s5_axiom as X
import l3ar_families as FAM, l3invent as INV, l3substrate as Q

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar49")
CFG = {"S15": ("AR49-S15", 12, 12, 8), "S15D": ("AR49-S15D", 3, 3, 2)}
TRUE_G = ["('half', 'x')", "('dec', ('half', 'x'))", "('half', ('dec', 'x'))", "('half', ('half', 'x'))"]
P = list(range(0, 64))


def ok_values(f, hidden):
    try:
        vs = [f(x) for x in hidden]
    except Exception:
        return False
    return all(isinstance(v, int) and 0 <= v <= 10 ** 12 for v in vs)


def rec_expressible(f):
    """some single self-reference of the AR47 grammar reproduces f on 0..63"""
    ys = {x: f(x) for x in P}
    for g, gs in INV.measures():
        xs = [x for x in P if x > 0]
        us = tuple(xs); rs = tuple(ys[X.ev_x(g, x)] for x in xs); yv = tuple(ys[x] for x in xs)
        for t, s, v in X.matches([("u", us), ("r", rs)], lambda t, i: X.ev_xr(t, us[i], rs[i]), 3, yv):
            return True
    return False


def nat_task(r, hidden, refs):
    import l3ar47_lineages as L47
    for _ in range(800):
        gs = r.sample(TRUE_G, refs)
        names = [f"r{i + 1}" for i in range(refs)]
        h = FAM.rand_term(r, ["u"] + names, r.choice((1, 2, 3)), need=names[-1])
        if h is None or any(f"'{n}'" not in repr(X._r(h)) and h != n for n in names):
            continue
        c = r.choice((0, 1))
        spec = {"form": "SELF", "s": gs, "h": X._r(h), "base": [[0, c]], "size": 0}
        f = Q.predictor(spec)
        if not ok_values(f, hidden) or not L47.not_l2(f):
            continue
        if refs == 2 and rec_expressible(f):
            continue
        return spec
    return None


def _in(dom, f):
    def g(x):
        if (loop2.DOM or {}).get("name") != dom:
            loop3.set_dom(dom)
        return f(x)
    return g


def build(name):
    seed, n1, n2, nl = CFG[name]
    r = random.Random(seed)
    out = []
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    for cls, n, refs in (("R1", n1, 1), ("R2", n2, 2)):
        k = 0
        while sum(1 for o in out if o["cls"] == cls) < n and k < 3000:
            k += 1
            spec = nat_task(r, hidden, refs)
            if spec is None or any(json.dumps(o["rec"]) == json.dumps(spec) for o in out):
                continue
            i = sum(1 for o in out if o["cls"] == cls)
            out.append({"name": f"{name}-{cls}-{i}", "cls": cls, "dom": "nat", "rec": spec, "fit": FAM.inputs("nat", "fit23", r)})
            print(out[-1]["name"], json.dumps(spec), flush=True)
    import l3ar48_lineages as L48
    loop3.set_dom("list"); X.STREAMS = X.LISTS = None
    lh = L48.hidden_lists(random.Random(seed + "-lhidden"))
    H, D = L48.classes()
    while sum(1 for o in out if o["cls"] == "L1") < nl:
        spec = L48.list_task(r, H + D, lh)
        if spec is None or any(json.dumps(o["rec"]) == json.dumps(spec) for o in out):
            continue
        i = sum(1 for o in out if o["cls"] == "L1")
        out.append({"name": f"{name}-L1-{i}", "cls": "L1", "dom": "list", "rec": spec, "fit": [list(x) for x in L48.fit_lists(r)]})
        print(out[-1]["name"], json.dumps(spec), flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": seed, "tasks": out}, open(os.path.join(OUT, f"families_{name}.json"), "w"), indent=1)


def tasks(T, name):
    import l3ar48_lineages as L48, l3transfer as TR
    data = json.load(open(os.path.join(OUT, f"families_{name}.json")))
    loop3.set_dom("nat")
    nh = FAM.inputs("nat", "hidden", random.Random(data["seed"] + "-hidden"))
    loop3.set_dom("list")
    lh = L48.hidden_lists(random.Random(data["seed"] + "-lhidden"))
    out = []
    for o in data["tasks"]:
        if o["dom"] == "nat":
            loop3.set_dom("nat")
            f = _in("nat", Q.predictor(o["rec"]) if o["rec"]["form"] == "SELF" else INV.predictor(o["rec"]))
            fit = [(x, f(x)) for x in o["fit"]]
            hid = nh
        else:
            loop3.set_dom("list")
            f = _in("list", TR.predictor(o["rec"]))
            fit = [(tuple(x), f(tuple(x))) for x in o["fit"]]
            hid = lh
        out.append(T(o["name"], o["dom"], 1, f, fit=lambda fit=fit: fit, hidden=lambda ex, hid=hid: [x for x in hid if x not in ex],
                     meta={"lineage": o["name"], "type": o["cls"], "cap": 16, "macro": []}))
    return out


if __name__ == "__main__":
    build(sys.argv[1])
