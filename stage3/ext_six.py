"""One size further: complete horizon of 6 operations for a random sample of the class "range" (ABS evaluation problems missed without
knowledge). Asks how much of that class is only a longer structure. Resumable; one process (several GB of memory).
  python3 ext_six.py <sample size>        -> results/L3/ext/six.jsonl"""
import json, os, random, sys, time
import ext_audit as X
R = X.load("ABS"); I = {a: (off, v, j) for a, off, v, j in X.items("ABS")}; F = json.load(open(os.path.join(X.L3, "abs/fit.json"))); ev = {o["id"] for g in F if g[0] == "E" for o in F[g]["eval"]}
S = random.Random("EXT-6").sample(sorted(a for a in ev if R[a]["class"] == "range"), int(sys.argv[1])); f = os.path.join(X.OUT, "six.jsonl"); done = {json.loads(l)["id"] for l in open(f)} if os.path.exists(f) else set()
with open(f, "a") as h:
    for a in S:
        if a in done: continue
        t = time.process_time(); r = X.structures(*I[a], 6); h.write(json.dumps({"id": a, "cpu": round(time.process_time() - t, 1), "layers": r}) + "\n"); h.flush()
L = [json.loads(l) for l in open(f)]; print(len(L), "complete", sum(all(l["complete"] for l in d["layers"]) for d in L), "right structure at 6", sum(any(l["good"] for l in d["layers"]) for d in L), "only wrong", sum(any(l["bad"] for l in d["layers"]) and not any(l["good"] for l in d["layers"]) for d in L), "cpu", round(sum(d["cpu"] for d in L)))
