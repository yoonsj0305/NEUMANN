"""SR1-int (contract section 3): the adopted changes only -- (a) query-relative verification and (c) structural sketch
binding -- once over the 14 dev tasks, with its OWN lifecycle memory: dev1 attempts start with an empty library; their
accepted combinators form L_int; the other 11 attempts use L_int. Same caps as all arms."""
import ast, json, os
from concurrent.futures import ThreadPoolExecutor
import l3s1_seq as Q
Q.OUT = "results/L3/sr1"
first = [t for t in Q.TASKS if t[2] == "dev1" and t[0] != "rel"]
rest = [t for t in Q.TASKS if t not in first]
with ThreadPoolExecutor(2) as ex:
    list(ex.map(lambda t: Q.run("I", *t, None, "I"), first))
lib = []
for d, f, s in first:
    p = f"{Q.OUT}/I/I_{d}_{f}_{s}.json"
    if os.path.exists(p) and json.load(open(p)).get("acquired"):
        comb, nP, nQ = ast.literal_eval(json.load(open(p))["acquired"])
        lib.append([repr(comb), nP, nQ])
json.dump(lib, open(f"{Q.OUT}/library_I.json", "w"))
with ThreadPoolExecutor(2) as ex:
    list(ex.map(lambda t: Q.run("I", *t, f"{Q.OUT}/library_I.json", "I"), rest))
print("all done", flush=True)
