"""AR53 sets (contract results/L3/L3_AR53_CONTRACT.md), built once before any run of the AR53 arms.
S19 (evaluation, seed AR53-S19): depth lineages in nat. T1 = a term over x (size 2..3); T_k(x) = t_k(x, T_{k-1}(x)) with
     t_k a term over (u, r) using r (size 2..3), k = 2..5. Generation g holds every lineage's T_g (depth g).
     Filters: values in 0..1e12 on the judge range; >= 8 distinct values on 0..63; T_k differs from T_{k-1} on 0..63;
     for k >= 2 no L2 term (<= 4) reproduces T_k on 0..63. 10 lineages x 5 depths = 50 tasks; fit23; query cap 16.
S19D (development, seed AR53-S19D): 3 lineages x 4 depths.
OEIS54 (AR54, new independent block A001000..A001999, same rule, seed AR54-OEIS; results/L3/ar54/oeis54_tasks.json).
OEIS53 (independent external set, not built by us): OEIS sequences A000001..A000999 (oeisdata, GitHub) with keywords
     nonn and easy and none of fini/dead/dumb/word/cons, >= 40 terms from the offset, all <= 1e12; 60 drawn with
     random.Random("AR53-OEIS"). Task: x = n; fit = the first 16 terms; judged on the next 24 terms; a query is answered
     only inside the fit range (pure extrapolation from 16 terms). Data: results/L3/ar53/oeis_tasks.json (CC BY-SA, OEIS).
Usage: python3 l3ar53_lineages.py S19|S19D|OEIS53 [oeis seq dir]"""
import glob, json, os, random, re, sys
import loop3
import l3s5_axiom as X
import l3ar_families as FAM

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results/L3/ar53")
CFG = {"S19": ("AR53-S19", 10, 5), "S19D": ("AR53-S19D", 3, 4)}
P = list(range(64))


def _f1(t):
    return lambda x: X.ev_xr(t, x, 0)


def _fk(t, prev):
    return lambda x: (lambda v: None if v is None else X.ev_xr(t, x, v))(prev(x))


def lineage(r, D, hidden):
    import l3ar47_lineages as L47
    for _ in range(200):
        terms, fs = [], []
        t = FAM.rand_term(r, ["u"], r.choice((2, 3)), need="u")
        if t is None:
            continue
        f = _f1(t)
        v = [f(x) for x in P]
        if not L47.ok_values(f, hidden) or len(set(v)) < 8:
            continue
        terms.append(X._r(t)); fs.append(f)
        for k in range(2, D + 1):
            ok = False
            for _ in range(200):
                t = FAM.rand_term(r, ["u", "r"], r.choice((2, 3)), need="r")
                if t is None or "'r'" not in repr(X._r(t)):
                    continue
                g = _fk(t, fs[-1])
                vg = [g(x) for x in P]
                if vg == [fs[-1](x) for x in P] or len(set(vg)) < 8 or not L47.ok_values(g, hidden) or not L47.not_l2(g):
                    continue
                terms.append(X._r(t)); fs.append(g); ok = True
                break
            if not ok:
                break
        if len(terms) == D:
            return terms
    return None


def build(name, seqdir=None):
    os.makedirs(OUT, exist_ok=True)
    if name in ("OEIS53", "OEIS54"):
        rows = []
        for path in sorted(glob.glob(os.path.join(seqdir, "A*.seq"))):
            txt = open(path).read()
            key = re.findall(r"^%K \S+ (.*)$", txt, re.M)
            kw = set(key[0].split(",")) if key else set()
            if not {"nonn", "easy"} <= kw or kw & {"fini", "dead", "dumb", "word", "cons"}:
                continue
            terms = "".join(re.findall(r"^%[STU] \S+ (.*)$", txt, re.M)).replace(" ", "").strip(",")
            try:
                vals = [int(v) for v in terms.split(",") if v != ""]
                off = int(re.findall(r"^%O \S+ (-?\d+)", txt, re.M)[0])
            except Exception:
                continue
            if len(vals) < 40 or off < 0 or any(v < 0 or v > 10 ** 12 for v in vals[:40]):
                continue
            aid = os.path.basename(path)[:-4]
            nm = re.findall(r"^%N \S+ (.*)$", txt, re.M)
            rows.append({"id": aid, "offset": off, "terms": vals[:40], "name": nm[0][:120] if nm else ""})
        seed, fn, out_dir = ("AR53-OEIS", "oeis_tasks.json", OUT) if name == "OEIS53" else ("AR54-OEIS", "oeis54_tasks.json", os.path.join(HERE, "results/L3/ar54"))
        pick = sorted(random.Random(seed).sample(rows, min(60, len(rows))), key=lambda o: o["id"])
        os.makedirs(out_dir, exist_ok=True)
        json.dump({"source": "https://github.com/oeis/oeisdata (" + os.path.basename(seqdir.rstrip("/")) + ")", "eligible": len(rows), "tasks": pick},
                  open(os.path.join(out_dir, fn), "w"), indent=1)
        print("eligible", len(rows), "picked", len(pick))
        return
    seed, L, D = CFG[name]
    r = random.Random(seed)
    loop3.set_dom("nat"); X.STREAMS = X.LISTS = None
    hidden = FAM.inputs("nat", "hidden", random.Random(seed + "-hidden"))
    out = []
    while len(out) < L:
        terms = lineage(r, D, hidden)
        if terms is None or any(o["terms"] == terms for o in out):
            continue
        out.append({"lineage": f"{name}-L{len(out)}", "terms": terms, "fit": [FAM.inputs("nat", "fit23", r) for _ in range(D)]})
        print(out[-1]["lineage"], terms, flush=True)
    json.dump({"seed": seed, "lineages": out}, open(os.path.join(OUT, f"families_{name}.json"), "w"), indent=1)


def tasks(T, name):
    import l3ar49_lineages as L49
    loop3.set_dom("nat")
    out = []
    if name == "F55R":                                   # AR55 F1: fit 16 terms, judged on the next 14
        data = json.load(open(os.path.join(HERE, "results/L3/ar55/f55r_tasks.json")))
        for o in data["tasks"]:
            off, terms = o["offset"], o["terms"]
            seq = {off + i: v for i, v in enumerate(terms)}
            fitd = {n: seq[n] for n in range(off, off + 16)}
            hid = list(range(off + 16, off + 30))
            out.append(T(f"F55R-{o['id']}", "nat", 1, (lambda seq: lambda x: seq.get(x))(seq),
                         fit=lambda fitd=fitd: list(fitd.items()), hidden=lambda ex, hid=hid: [x for x in hid if x not in ex],
                         meta={"lineage": o["id"], "type": "F55R", "cap": 16, "macro": [], "oracle": (lambda fitd: lambda x: fitd.get(x))(fitd)}))
        return out
    if name in ("OEIS53", "OEIS54"):
        data = json.load(open(os.path.join(OUT, "oeis_tasks.json") if name == "OEIS53" else os.path.join(HERE, "results/L3/ar54/oeis54_tasks.json")))
        for o in data["tasks"]:
            off, terms = o["offset"], o["terms"]
            seq = {off + i: v for i, v in enumerate(terms)}
            fitd = {n: seq[n] for n in range(off, off + 16)}
            hid = list(range(off + 16, off + 40))
            out.append(T(f"{name}-{o['id']}", "nat", 1, (lambda seq: lambda x: seq.get(x))(seq),
                         fit=lambda fitd=fitd: list(fitd.items()), hidden=lambda ex, hid=hid: [x for x in hid if x not in ex],
                         meta={"lineage": o["id"], "type": "OEIS", "cap": 16, "macro": [],
                               "oracle": (lambda fitd: lambda x: fitd.get(x))(fitd)}))
        return out
    data = json.load(open(os.path.join(OUT, f"families_{name}.json")))
    hidden = FAM.inputs("nat", "hidden", random.Random(data["seed"] + "-hidden"))
    for o in data["lineages"]:
        f = _f1(X._lit(o["terms"][0]))
        for k, t in enumerate(o["terms"], start=1):
            if k > 1:
                f = _fk(X._lit(t), f)
            g = L49._in("nat", f)
            fit = [(x, g(x)) for x in o["fit"][k - 1]]
            out.append(T(f"{o['lineage']}-d{k}", "nat", k, g, fit=lambda fit=fit: fit, hidden=lambda ex: [x for x in hidden if x not in ex],
                         meta={"lineage": o["lineage"], "type": f"d{k}", "cap": 16, "macro": []}))
    return out


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
