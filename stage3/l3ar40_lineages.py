"""AR40 new multi-generation revision lineages (contract results/L3/L3_AR40_CONTRACT.md).

S3N: the AR11 S3 rule (l3ar11_lineages.lineage_S3: g1 stores a wrong shortest law, g2 builds on it, g3 carries the
revision trigger, g4 depends on the revised g2), new seed "AR40-S3N", new hidden seed, 8 lineages x 4 generations.
Built once, before any run of the AR40 arms; the file is frozen with the contract.
Usage: python3 l3ar40_lineages.py  -> results/L3/ar40/families_S3N.json"""
import json, os, random
import loop3
import l3s5_axiom as X
import l3ar_families as FAM, l3ar4_lineages as L4, l3ar11_lineages as L11

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar40")
SEED, N = "AR40-S3N", 8


def build():
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    r = random.Random(SEED)
    hidden = FAM.inputs("nat", "hidden", random.Random(SEED + "-hidden"))
    got, tries = [], 0
    while len(got) < N and tries < 6000:
        tries += 1
        Ln = L11.lineage_S3(r, hidden)
        if Ln is not None and all(Ln["T1"] != g["T1"] for g in got):
            got.append(Ln)
            print("S3N", len(got), tries, Ln["T1"], "H1", Ln["H1"], flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"seed": SEED, "tries": tries, "lineages": got}, open(os.path.join(OUT, "families_S3N.json"), "w"), indent=1)


def tasks_S3N(T):
    data = json.load(open(os.path.join(OUT, "families_S3N.json")))
    loop3.set_dom("nat")
    hidden = FAM.inputs("nat", "hidden", random.Random(SEED + "-hidden"))
    out = []
    for i, Ln in enumerate(data["lineages"]):
        T1 = X._lit(Ln["T1"]); fT = L4.fn(T1)
        F2 = L11.lc_fn(X._lit(Ln["c2"]), {"P": fT})
        F4 = L11.lc_fn(X._lit(Ln["c4"]), {"P": F2})
        F3 = L4.comp(X._lit(Ln["t3"]), T1)
        for g, f in ((1, fT), (2, F2), (3, F3), (4, F4)):
            fit = [(x, f(x)) for x in Ln["fit"][str(g)]]
            out.append(T(f"S3N-{i}-g{g}", "nat", g, f, fit=lambda fit=fit: fit,
                         hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": i, "T1": Ln["T1"], "H1": Ln["H1"], "macro": []}))
    return out


if __name__ == "__main__":
    build()
