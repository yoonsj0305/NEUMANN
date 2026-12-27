"""AR44 independent sets (contract results/L3/L3_AR44_CONTRACT.md): the AR41 situation types plus two FUTURE-USE types,
new seeds, built once before any run.
  F   g1 stores a wrong shortest law H1 (true T1); g3 = relation over T1 that refutes H1 (a contest T1 vs H1 opens);
      g4 = another relation over T1 whose fit points are all points where H1 = T1 (both hypotheses explain the fit) and
      that differs from the same relation over H1 on hidden points: what the system holds about g1 decides g4's answer.
  FE  mirror: g1's stored law IS the truth; g3 = relation over an alternative G2 that agrees with the g1 data (contest);
      g4 = relation over the true g1 law on points where it equals G2, differing on hidden points.
  S7  unconditional: seed "AR44-S7", 4 lineages per type (A R D E XT XR F FE).
  S8  candidates: seed "AR44-S8", 8 per type; S8B = selected by the frozen C29R-only rule of l3ar42_lineages.select
      (every generation before the situation generation adopted a law; F/FE situation generation = g3).
Usage: python3 l3ar44_lineages.py S7|S8 ; python3 l3ar44_lineages.py select"""
import json, os, random, sys
import loop3
import l3s5_axiom as X
import l3ar_families as FAM, l3ar4_lineages as L4, l3ar10_lineages as L10, l3ar41_lineages as L41

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar44")
CFG = {"S7": ("AR44-S7", 4), "S8": ("AR44-S8", 8)}
TYPES = ("A", "R", "D", "E", "XT", "XR", "F", "FE")
TRIGGER = {"A": "3", "R": "3", "D": "4", "E": "3", "XT": "4", "XR": "4", "F": "3", "FE": "3"}


def g_future(r, Tt, Ht, hidden):
    """relation t (size <= 2) over T; fit = 16 points where H = T; the relation over H also fits; differs on hidden"""
    fT, fH = L4.fn(Tt), L4.fn(Ht)
    same = [x for x in list(range(0, 200)) if fT(x) is not None and fT(x) == fH(x)]
    if len(same) < 16:
        return None
    for _ in range(300):
        t = FAM.rand_term(r, ["u", "r"], r.choice((1, 2)), need="r")
        f, fo = L4.comp(t, Tt), L4.comp(t, Ht)
        fit = r.sample(same, 16)
        ys = [f(x) for x in fit]
        if not L41._distinct(ys) or L10.fit_l2(fit, ys) is not None:
            continue
        if not L4.c1_fits(fit, ys, fT) or not L4.c1_fits(fit, ys, fH):
            continue
        if not any(f(x) != fo(x) for x in hidden if f(x) is not None):
            continue
        return t, fit
    return None


def lineage(r, typ, hidden, P=None):
    if typ not in ("F", "FE"):
        return L41.lineage(r, typ, hidden, P)
    b = L41.base(r, "wrong")
    if b is None:
        return None
    L, T1, H1 = b
    if typ == "F":
        truth, other, over3 = T1, H1, "T1"
        tr = L41.g_trigger(r, T1, H1, path=False)
    else:                                            # FE: the stored shortest law is the truth; T1 becomes G2
        truth, other, over3 = H1, T1, "G2"
        tr = L41.g_trigger(r, T1, H1, path=False)    # relation over G2 (= T1 of make), refuting the stored law
    if tr is None:
        return None
    g4 = g_future(r, truth, other, hidden)
    if g4 is None:
        return None
    out = {"type": typ, "T1": repr(truth), "H1": repr(truth if typ == "FE" else H1),
           "gens": {"1": {"kind": "base", "t": repr(truth), "fit": L["fit"]["1"]},
                    "3": {"kind": "c1", "t": repr(tr[0]), "over": over3, "fit": tr[1]},
                    "4": {"kind": "c1", "t": repr(g4[0]), "over": "T1", "fit": g4[1]}}}
    if typ == "FE":
        out["G2"] = repr(T1)
    return out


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
    if name == "S8B":
        sel = set(json.load(open(os.path.join(OUT, "select", "S8B_selected.json")))["selected"])
        data = json.load(open(os.path.join(OUT, "families_S8.json")))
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
            out.append(T(f"{Ln['name']}-g{g}", "nat", int(g), f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": Ln["name"], "type": Ln["type"], "T1": Ln["T1"], "H1": Ln["H1"],
                               "P": Ln.get("P"), "G2": Ln.get("G2"), "macro": []}))
    return out


def select():
    """Frozen rule (the AR42 rule): selected when, in the one C29R run on S8, every generation before the situation
    generation (TRIGGER) adopted a law (VERIFIED or WRONG); XT/XR also need their P selected. Nothing else is read."""
    data = json.load(open(os.path.join(OUT, "families_S8.json")))
    rows = {e["name"]: e for e in json.load(open(os.path.join(OUT, "select", "S8_C29R.json")))}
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
              open(os.path.join(OUT, "select", "S8B_selected.json"), "w"), indent=1)
    print(len(ok), sum(ok.values()), by)


if __name__ == "__main__":
    select() if sys.argv[1] == "select" else build(sys.argv[1])
