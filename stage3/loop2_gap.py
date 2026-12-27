"""Cause analysis of the list oracle gap (dev data: LOOP-2 worlds). Which tasks did O solve and B not, and why?
For each such task the true posed program is decomposed at its call to a hidden concept: outer context (root -> call),
inner part (the call's argument). Report-only."""
import json, collections
import loop2
loop2.set_domain("list")
H = "990bf54e799d66b619a5fbb506e2d64705784eb0"
D = "results/LOOP2"
U = loop2.DOM["universe"]
FIB = {}
for op, f in loop2.UNARY.items():
    cnt = collections.Counter(f(u) for u in U)
    FIB[op] = cnt


def calls(p, acc):
    if p == "x":
        return
    if p[0] == "I":
        acc.add(p[1]); calls(p[2], acc); return
    for c in p[1:]:
        calls(c, acc)


def path_to(p, hidden_set, path):
    """path of nodes from root to the first call into a hidden concept; returns (path, call node) or None"""
    if p == "x":
        return None
    if p[0] == "I":
        if p[1] in hidden_set:
            return path, p
        r = path_to(p[2], hidden_set, path + [("I", p[1])])
        return r
    for j, c in enumerate(p[1:]):
        r = path_to(c, hidden_set, path + [(p[0], j, len(p) - 1)])
        if r:
            return r
    return None


rows = []
for k in range(1, 6):
    seed = f"{H}:{k}"
    c, hid = loop2.make_world(seed, "latent"); loop2.HIDDEN = hid
    hidden = {i for i, (_, ps, _) in enumerate(c) if not ps}
    O = json.load(open(f"{D}/O_list_latent_w{k}.json")); B = json.load(open(f"{D}/B_list_latent_w{k}.json"))
    bs = {int(i) for i in B["solved"]}
    for i in sorted(int(i) for i in O["solved"]):
        if i in bs:
            continue
        lv, _, p = c[i]
        task = loop2.make_task(p, hid, f"{seed}:{i}")
        r = path_to(p, hidden, [])
        if r is None:
            rows.append({"w": k, "task": i, "level": lv, "kind": "no hidden call"}); continue
        path, call = r
        hk = call[1]
        # outer-context properties
        binary = any(isinstance(n, tuple) and n[0] in loop2.BINARY for n in path)
        unary_ops = [n[0] for n in path if n[0] in loop2.UNARY]
        learned = [n for n in path if n[0] == "I"]
        # actual fibre sizes along the outer path for the train examples (top-down values)
        fibs = []
        for op in unary_ops:
            fibs.append(op)
        # sizes
        size_O = loop2.size(p)                              # hidden + posed calls as single nodes
        hb = hid[hk]
        size_B = size_O - 1 + loop2.size(hb)                # hidden concept expanded one level
        # dependencies the hidden body needs and whether B solved them (as operators)
        dep = set(); calls(hb, dep)
        dep_unsolved = sorted(d for d in dep if d not in hidden and d not in bs)
        # max fibre (over the universe) of each unary op on the outer path at the task's actual values
        maxfib = 0
        for x, y in task["train"]:
            pass
        rows.append({"w": k, "task": i, "level": lv, "outer_depth": len(path), "outer_binary": binary,
                     "outer_unary": unary_ops, "outer_learned": len(learned),
                     "lossy_outer": [o for o in unary_ops if max(FIB[o].values()) > 16],
                     "size_with_hidden_op": size_O, "size_hidden_expanded": size_B,
                     "hidden_body": repr(hb), "hidden_dep_unsolved_by_B": dep_unsolved,
                     "inner_size": loop2.size(call[2])})
json.dump(rows, open(f"{D}/diag/list_oracle_gap.json", "w"), indent=1)
n = len(rows)
print("oracle-only tasks:", n)
cat = collections.Counter()
for r in rows:
    if r.get("kind"):
        cat["no hidden call"] += 1; continue
    if r["hidden_dep_unsolved_by_B"]:
        cat["A needs a lower concept B never solved"] += 1
    elif r["outer_binary"]:
        cat["B binary operator between output and hidden call"] += 1
    elif r["lossy_outer"]:
        cat["C lossy unary operator (fibre>16) between output and hidden call"] += 1
    elif r["outer_depth"] > 3:
        cat["D outer context deeper than 3"] += 1
    else:
        cat["E backward-traversable outer context"] += 1
for kk, v in sorted(cat.items()):
    print(f"  {v:2d}  {kk}")
print("size with hidden as operator:", collections.Counter(r.get("size_with_hidden_op") for r in rows))
print("size with hidden expanded:   ", collections.Counter(r.get("size_hidden_expanded") for r in rows))
print("levels:", collections.Counter(r["level"] for r in rows))
for r in rows:
    if not r.get("kind") and not r["hidden_dep_unsolved_by_B"] and not r["outer_binary"] and not r["lossy_outer"] and r["outer_depth"] <= 3:
        print("E:", r)
