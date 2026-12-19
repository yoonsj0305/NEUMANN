"""AR42 lineage sets (contract results/L3/L3_AR42_CONTRACT.md), the AR41 S4 situation rules (l3ar41_lineages) with new seeds.
  S5  unconditional generalization test: seed "AR42-S5", 4 lineages per type (A R D E XT XR), every lineage evaluated.
  S6  candidate pool for the conditional test: seed "AR42-S6", 8 lineages per type.
  S6B the conditional test set: the S6 lineages selected by the frozen rule in select() from ONE C29R run on S6
      (results/L3/ar42/select/S6_C29R.json); no other arm's result is read. Total generated / selected are recorded.
Usage: python3 l3ar42_lineages.py S5|S6 ;  python3 l3ar42_lineages.py select"""
import json, os, random, sys
import loop3
import l3s5_axiom as X
import l3ar_families as FAM, l3ar41_lineages as L41

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar42")
CFG = {"S5": ("AR42-S5", 4), "S6": ("AR42-S6", 8)}


def build(name):
    seed, per = CFG[name]
    L41.SEED = seed                                       # g_trigger reads the hidden seed from the module
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    got, tries = {t: [] for t in L41.TYPES}, {}
    for typ in L41.TYPES:
        r = random.Random(f"{seed}/{typ}")
        k = 0
        while len(got[typ]) < per and k < 6000:
            k += 1
            i = len(got[typ])
            P = None
            if typ in ("XT", "XR"):
                pool = got["R"] + got["A"]
                if not pool:
                    break
                P = pool[i % len(pool)]
            Ln = L41.lineage(r, typ, hidden, P)
            if Ln is not None:
                Ln["name"] = f"{name}-{typ}{i}"
                got[typ].append(Ln)
                print(name, typ, i, k, Ln["T1"], "H1", Ln["H1"], flush=True)
        tries[typ] = k
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": seed, "per_type": per, "tries": tries, "lineages": [L for t in L41.TYPES for L in got[t]]},
              open(os.path.join(OUT, f"families_{name}.json"), "w"), indent=1)


def tasks(T, name):
    if name == "S6B":
        sel = set(json.load(open(os.path.join(OUT, "select", "S6B_selected.json")))["selected"])
        data = json.load(open(os.path.join(OUT, "families_S6.json"))); seed = data["seed"]
        data["lineages"] = [L for L in data["lineages"] if L["name"] in sel]
    else:
        data = json.load(open(os.path.join(OUT, f"families_{name}.json"))); seed = data["seed"]
    L41.SEED = seed
    loop3.set_dom("nat")
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    out = []
    for Ln in data["lineages"]:
        F = L41.functions(Ln)
        for g, f in F.items():
            fit = [(x, f(x)) for x in Ln["gens"][g]["fit"]]
            out.append(T(f"{Ln['name']}-g{g}", "nat", int(g), f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": Ln["name"], "type": Ln["type"], "T1": Ln["T1"], "H1": Ln["H1"],
                               "P": Ln.get("P"), "G2": Ln.get("G2"), "macro": []}))
    return out


TRIGGER = {"A": "3", "R": "3", "D": "4", "E": "3", "XT": "4", "XR": "4"}


def select():
    """Frozen rule: a lineage is selected when, in the one C29R run on S6, every generation BEFORE its situation
    generation (TRIGGER: A/R/E g3, D g4, XT/XR g4) adopted a law (verdict VERIFIED or WRONG, i.e. not UNSOLVED and not
    an error). XT/XR lineages also need their P lineage selected. Nothing else is read."""
    data = json.load(open(os.path.join(OUT, "families_S6.json")))
    rows = {e["name"]: e for e in json.load(open(os.path.join(OUT, "select", "S6_C29R.json")))}
    ok = {}
    for Ln in data["lineages"]:
        n = Ln["name"]; tg = int(TRIGGER[Ln["type"]])
        pre = [g for g in Ln["gens"] if int(g) < tg]
        ok[n] = all(rows[f"{n}-g{g}"]["verdict"] in ("VERIFIED", "WRONG") for g in pre)
    for Ln in data["lineages"]:
        if Ln["type"] in ("XT", "XR"):
            Pn = Ln.get("P")
            ok[Ln["name"]] = ok[Ln["name"]] and bool(Pn) and ok.get(Pn, False)
    sel = [n for n in ok if ok[n]]
    by = {}
    for Ln in data["lineages"]:
        t = Ln["type"]; by.setdefault(t, [0, 0]); by[t][0] += 1; by[t][1] += ok[Ln["name"]]
    json.dump({"rule": select.__doc__, "generated": len(ok), "selected": sel, "by_type_generated_selected": by},
              open(os.path.join(OUT, "select", "S6B_selected.json"), "w"), indent=1)
    print(len(ok), len(sel), by)


if __name__ == "__main__":
    select() if sys.argv[1] == "select" else build(sys.argv[1])
