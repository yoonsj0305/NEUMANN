"""anatomy of the answers that use knowledge, on the 464 used tasks (analysis; pilot runs)"""
import json, collections, sys
sys.path.insert(0, "/home/claude/neumann/stage3")
import l3pc_sep_judge as J
truth, data = J.load(True)
def parse(s):
    # "T[term, z=c]" / "R[q + sub]"
    if s.startswith("T["):
        b = s[2:-1]; z = None
        if ", z=" in b: b, z = b.rsplit(", z=", 1)
        return ("T", eval(b), z)
    b = s[2:-1]; q, sub = b.split(" + ", 1)
    return ("R", None if q == "r1" else q[2:], parse(sub))
ops = lambda t: 0 if isinstance(t, str) else 1 + sum(ops(c) for c in t[1:])
nz = lambda t: (t == "z") if isinstance(t, str) else sum(nz(c) for c in t[1:])
def path(t):  # operations above z on the way from the root (single occurrence)
    if t == "z": return []
    for i, c in enumerate(t[1:]):
        if nz(c): return [(t[0], i)] + path(c)
def forms(st, pre=""):
    if st[0] == "R":
        yield ("residual by knowledge" if st[1] else "residual r1", None) if st[1] else None
        yield from forms(st[2])
    elif st[2]:
        yield ("term with knowledge", st[1])
for arm in ("C-4", "C-5S"):
    seen = {}
    for s, d in data.items():
        for r in d["runs"]:
            if r["arm"] != arm: continue
            for t in r["tasks"]:
                if t["s"] and t["u"] and J.verdict(t["p"], truth[s][t["id"]]) == J.V:
                    seen.setdefault((s, t["id"], t["s"]), []).append(r["factor"])
    print(arm, "distinct correct answers that use knowledge:", len(seen))
    c = collections.Counter(); ex = collections.defaultdict(list)
    for (s, i, st), fs in seen.items():
        p = parse(st); layers = 0; q = p; res = []
        while q[0] == "R": res.append("K" if q[1] else "r1"); q = q[2]
        t = q[1]; k = "·".join(res) + ("|" if res else "")
        if q[2] is None: k += "base"
        else: k += f"z×{nz(t)} ops{ops(t)}" 
        c[k] += 1; ex[k].append((s, i, st, fs))
    for k, v in c.most_common(): print("  ", k, v, ex[k][0][1:3])
    print("  --- answers with >=3 operations in a term with knowledge")
    for k in ex:
        if "ops" in k and int(k.split("ops")[1]) >= 3:
            for e in ex[k]: print("    ", e)
