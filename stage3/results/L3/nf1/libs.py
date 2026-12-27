"""reference arms, evaluator's side: the true hidden concepts of each world (orc) and the concepts the system formed in another world (other)"""
import json, os
L = json.load(open("sealed_lib.json")); sx = lambda t: t if isinstance(t, str) else t[0] + "(" + ",".join(sx(c) for c in t[1:]) + ")"
for d in ("orc", "other"): os.makedirs(d, exist_ok=True)
G = sorted(os.listdir("fI/r2")); S = [g for g in G if g[0] != "U"]
for g in G:
    h = L.get(g[:-4]); open("orc/" + g, "w").write("".join(sx(c["body"]) + "\n" for c in h) if h else "")
    o = S[(S.index(g) + len(S)//2 + 1) % len(S)] if g in S else S[0]; open("other/" + g, "w").write(open("fI/r2/" + o).read())
