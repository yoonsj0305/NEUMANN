"""AR46 independent sets (contract results/L3/L3_AR46_CONTRACT.md); same situation types as AR45 (l3ar45_lineages), new seeds, built once before any run.
Types: the AR41/AR44 types A R D E XT XR F FE, plus the situations the AR44 verdict asked for (a generation's own query
cap is part of the situation: meta "cap"):
  FL   F whose g4 may make NO query (cap 0): its fit cannot tell the two hypotheses apart; only what the system holds
       about g1 can.
  FEL  the FE mirror with cap 0 at g4.
  FLL  long reuse: F with g4, g5, g6 three different relations over T1, each on points where H1 = T1, each cap 0.
  FC   chained error: F (g4 relation over T1, cap 0) plus g5 = LC over the true g4 on points where the g4 built on H1
       gives the same value, cap 0 (a wrong g4 is passed on).
  S11  unconditional: seed "AR46-S11", 3 lineages per type (12 types).
  S12  candidates: seed "AR46-S12", 6 per type; S12B = the frozen C29R-only rule (every generation before the situation
       generation adopted a law; F-family situation generation = g3).
Usage: python3 l3ar46_lineages.py S11|S12 ; python3 l3ar46_lineages.py select"""
import json, os, random, sys
import loop3
import l3s5_axiom as X
import l3ar_families as FAM, l3ar4_lineages as L4, l3ar41_lineages as L41, l3ar44_lineages as L44

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar46")
CFG = {"S11": ("AR46-S11", 3), "S12": ("AR46-S12", 6)}
TYPES = ("A", "R", "D", "E", "XT", "XR", "F", "FE", "FL", "FEL", "FLL", "FC")
TRIGGER = dict(L44.TRIGGER, FL="3", FEL="3", FLL="3", FC="3")


def lineage(r, typ, hidden, P=None):
    if typ in ("FL", "FEL"):
        Ln = L44.lineage(r, "F" if typ == "FL" else "FE", hidden)
        if Ln is None:
            return None
        Ln["type"] = typ; Ln["gens"]["4"]["cap"] = 0
        return Ln
    if typ in ("FLL", "FC"):
        Ln = L44.lineage(r, "F", hidden)
        if Ln is None:
            return None
        T1, H1 = X._lit(Ln["T1"]), X._lit(Ln["H1"])
        Ln["type"] = typ; Ln["gens"]["4"]["cap"] = 0
        if typ == "FLL":
            for g in ("5", "6"):
                f = L44.g_future(r, T1, H1, hidden)
                if f is None:
                    return None
                Ln["gens"][g] = {"kind": "c1", "t": repr(f[0]), "over": "T1", "fit": f[1], "cap": 0}
        else:
            F4 = L4.comp(X._lit(Ln["gens"]["4"]["t"]), T1); F4o = L4.comp(X._lit(Ln["gens"]["4"]["t"]), H1)
            g5 = L41.g_lc(r, F4, F4o, hidden, same=True)
            if g5 is None:
                return None
            Ln["gens"]["5"] = {"kind": "lc", "t": repr(g5[0]), "over": "4", "fit": g5[1], "cap": 0}
        return Ln
    return L44.lineage(r, typ, hidden, P)


def build(name):
    seed, per = CFG[name]
    L41.SEED = seed
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    got, tries = {t: [] for t in TYPES}, {}
    for typ in TYPES:
        r = random.Random(f"{seed}/{typ}")
        k = 0
        while len(got[typ]) < per and k < 6000:
            k += 1
            i = len(got[typ]); P = None
            if typ in ("XT", "XR"):
                pool = got["R"] + got["A"]
                P = pool[i % len(pool)]
            Ln = lineage(r, typ, hidden, P)
            if Ln is not None:
                Ln["name"] = f"{name}-{typ}{i}"
                got[typ].append(Ln)
                print(name, typ, i, k, Ln["T1"], flush=True)
        tries[typ] = k
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": seed, "per_type": per, "tries": tries, "lineages": [L for t in TYPES for L in got[t]]},
              open(os.path.join(OUT, f"families_{name}.json"), "w"), indent=1)


def tasks(T, name):
    if name == "S12B":
        sel = set(json.load(open(os.path.join(OUT, "select", "S12B_selected.json")))["selected"])
        data = json.load(open(os.path.join(OUT, "families_S12.json")))
        data["lineages"] = [L for L in data["lineages"] if L["name"] in sel]
    else:
        data = json.load(open(os.path.join(OUT, f"families_{name}.json")))
    seed = data["seed"]; L41.SEED = seed
    loop3.set_dom("nat")
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    out = []
    for Ln in data["lineages"]:
        F = L41.functions(Ln)
        for g, f in F.items():
            fit = [(x, f(x)) for x in Ln["gens"][g]["fit"]]
            meta = {"lineage": Ln["name"], "type": Ln["type"], "T1": Ln["T1"], "H1": Ln["H1"], "P": Ln.get("P"),
                    "G2": Ln.get("G2"), "macro": []}
            if "cap" in Ln["gens"][g]:
                meta["cap"] = Ln["gens"][g]["cap"]
            out.append(T(f"{Ln['name']}-g{g}", "nat", int(g), f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex], meta=meta))
    return out


def select():
    """Frozen rule (the AR42/AR44 rule): selected when, in the one C29R run on S12, every generation before the situation
    generation (TRIGGER) adopted a law (VERIFIED or WRONG); XT/XR also need their P selected. Nothing else is read."""
    data = json.load(open(os.path.join(OUT, "families_S12.json")))
    rows = {e["name"]: e for e in json.load(open(os.path.join(OUT, "select", "S12_C29R.json")))}
    ok = {}
    for Ln in data["lineages"]:
        n = Ln["name"]; tg = int(TRIGGER[Ln["type"]])
        ok[n] = all(rows[f"{n}-g{g}"]["verdict"] in ("VERIFIED", "WRONG") for g in Ln["gens"] if int(g) < tg)
    for Ln in data["lineages"]:
        if Ln["type"] in ("XT", "XR"):
            ok[Ln["name"]] = ok[Ln["name"]] and ok.get(Ln.get("P"), False)
    by = {}
    for Ln in data["lineages"]:
        t = Ln["type"]; by.setdefault(t, [0, 0]); by[t][0] += 1; by[t][1] += ok[Ln["name"]]
    json.dump({"rule": select.__doc__, "generated": len(ok), "selected": [n for n in ok if ok[n]], "by_type_generated_selected": by},
              open(os.path.join(OUT, "select", "S12B_selected.json"), "w"), indent=1)
    print(len(ok), sum(ok.values()), by)


if __name__ == "__main__":
    select() if sys.argv[1] == "select" else build(sys.argv[1])
