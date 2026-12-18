"""AR50 stream (contract results/L3/L3_AR50_CONTRACT.md), built once before any run of the AR50 arms.
A stream of generations; every generation brings structures not seen before:
  NEW-nat  independent self-reference tasks (AR49 classes R1 and R2, fresh specs, never repeated)
  NEW-list independent list self-reference tasks (AR48 class, fresh)
  DEP      a relation t(x, F(x)) over an earlier generation's NEW-nat task F (t of size 2..3; not L2 <= 4)
S16 (evaluation, seed AR50-S16): 4 generations. g1: 2 R1 + 2 R2 + 2 list. g2..g4: the same 6 NEW + 3 DEP.
S16D (development, seed AR50-S16D): 3 generations. g1: 1 R1 + 1 R2 + 1 list. g2, g3: the same 3 NEW + 1 DEP.
Fit: nat fit23 / list as AR48 (16); query cap 16 in every generation. No engine is run while building.
Usage: python3 l3ar50_lineages.py S16|S16D"""
import json, os, random, sys
import loop3
import l3s5_axiom as X
import l3ar_families as FAM, l3substrate as Q, l3transfer as TR
import l3ar49_lineages as L49, l3ar48_lineages as L48

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar50")
OUT51 = os.path.join(HERE, "results/L3/ar51")
_out = lambda name: OUT51 if name.startswith("S17") else os.path.join(HERE, "results/L3/ar52") if name.startswith("S18") else OUT
CFG = {"S16": ("AR50-S16", 4, (2, 2, 2), 3), "S16D": ("AR50-S16D", 3, (1, 1, 1), 1),
       "S17": ("AR51-S17", 4, (2, 2, 2), 3), "S17D": ("AR51-S17D", 3, (1, 1, 1), 1),
       "S18": ("AR52-S18", 6, (2, 2, 2), 3), "S18D": ("AR52-S18D", 3, (1, 1, 1), 1)}      # AR52: 6 generations      # AR51: same generator, new seeds


def dep_task(r, F, hidden):
    import l3ar47_lineages as L47
    for _ in range(300):
        t = FAM.rand_term(r, ["u", "r"], r.choice((2, 3)), need="r")
        if t is None or "'r'" not in repr(X._r(t)):
            continue
        fn = (lambda t: lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(F(x)))(t)
        if L47.ok_values(fn, hidden) and L47.not_l2(fn):
            return X._r(t)
    return None


def build(name):
    seed, G, (n1, n2, nl), nd = CFG[name]
    r = random.Random(seed)
    out, sigs = [], set()
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    nh = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    loop3.set_dom("list")
    lh = L48.hidden_lists(random.Random(seed + "-lhidden"))
    H, D = L48.classes()
    for g in range(1, G + 1):
        loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
        for cls, n, refs in (("R1", n1, 1), ("R2", n2, 2)):
            k = 0
            while k < n:
                spec = L49.nat_task(r, nh, refs)
                if spec is None or json.dumps(spec) in sigs:
                    continue
                sigs.add(json.dumps(spec)); k += 1
                out.append({"name": f"{name}-g{g}-{cls}-{k - 1}", "gen": g, "cls": cls, "dom": "nat", "rec": spec,
                            "fit": FAM.inputs("nat", "fit23", r)})
                print(out[-1]["name"], json.dumps(spec), flush=True)
        if g > 1:
            prev = [o for o in out if o["dom"] == "nat" and o["cls"] in ("R1", "R2") and o["gen"] < g]
            k = 0
            while k < nd:
                src = r.choice(prev)
                t = dep_task(r, Q.predictor(src["rec"]), nh)
                if t is None or json.dumps([src["name"], t]) in sigs:
                    continue
                sigs.add(json.dumps([src["name"], t])); k += 1
                out.append({"name": f"{name}-g{g}-DEP-{k - 1}", "gen": g, "cls": "DEP", "dom": "nat", "src": src["name"],
                            "t": t, "fit": FAM.inputs("nat", "fit23", r)})
                print(out[-1]["name"], src["name"], t, flush=True)
        loop3.set_dom("list"); X.STREAMS = X.LISTS = None
        k = 0
        while k < nl:
            spec = L48.list_task(r, H + D, lh)
            if spec is None or json.dumps(spec) in sigs:
                continue
            sigs.add(json.dumps(spec)); k += 1
            out.append({"name": f"{name}-g{g}-L1-{k - 1}", "gen": g, "cls": "L1", "dom": "list", "rec": spec,
                        "fit": [list(x) for x in L48.fit_lists(r)]})
            print(out[-1]["name"], json.dumps(spec), flush=True)
    os.makedirs(_out(name), exist_ok=True)
    json.dump({"seed": seed, "tasks": out}, open(os.path.join(_out(name), f"families_{name}.json"), "w"), indent=1)


def tasks(T, name):
    data = json.load(open(os.path.join(_out(name), f"families_{name}.json")))
    loop3.set_dom("nat")
    nh = FAM.inputs("nat", "hidden", random.Random(data["seed"] + "-hidden"))
    loop3.set_dom("list")
    lh = L48.hidden_lists(random.Random(data["seed"] + "-lhidden"))
    byname = {o["name"]: o for o in data["tasks"]}
    out = []
    for o in data["tasks"]:
        if o["dom"] == "nat":
            loop3.set_dom("nat")
            if o["cls"] == "DEP":
                F = Q.predictor(byname[o["src"]]["rec"]); t = X._lit(o["t"])
                f0 = (lambda F, t: lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(F(x)))(F, t)
            else:
                f0 = Q.predictor(o["rec"])
            f = L49._in("nat", f0)
            fit = [(x, f(x)) for x in o["fit"]]
            hid = nh
        else:
            loop3.set_dom("list")
            f = L49._in("list", TR.predictor(o["rec"]))
            fit = [(tuple(x), f(tuple(x))) for x in o["fit"]]
            hid = lh
        out.append(T(o["name"], o["dom"], o["gen"], f, fit=lambda fit=fit: fit, hidden=lambda ex, hid=hid: [x for x in hid if x not in ex],
                     meta={"lineage": o["name"], "type": o["cls"], "cap": 16, "macro": []}))
    return out


if __name__ == "__main__":
    build(sys.argv[1])
