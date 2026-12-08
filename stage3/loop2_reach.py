"""Counterfactual reach (dev data). For every posed non-base task, peel the TRUE expanded program from the output side
under a relational semantics and measure the residual forward part the forward pool would still have to find.
R0 = B as run (unary, fibre<=16 at the task's own values, depth<=3); R1 = R0 + a binary op whose other argument is a
known small program (size<=1), the relation kept jointly; R2 = R1 + one lossy unary op as the last backward step
(membership f(v)=y checked on pool values, never enumerated). Report-only."""
import json, collections, ast, loop2
H = "990bf54e799d66b619a5fbb506e2d64705784eb0"


def subst(body, a, hid, hidden):
    if body == "x":
        return a
    if body[0] == "I":
        inner = subst(body[2], a, hid, hidden)
        return subst(hid[body[1]], inner, hid, hidden) if body[1] in hidden else ("I", body[1], inner)
    return (body[0],) + tuple(subst(c, a, hid, hidden) for c in body[1:])


def expand(p, hid, hidden):
    return subst(p, "x", hid, hidden)


def fibre(op, v, tabs, U):
    if op not in tabs:
        t = {}
        for u in U:
            try:
                w = loop2.UNARY[op](u) if isinstance(op, str) else loop2.safe((op[0], op[1], "x"), u, loop2.HIDDEN)
            except Exception:
                continue
            t[w] = t.get(w, 0) + 1
        tabs[op] = t
    return tabs[op].get(v, 0)


def residual(e, xs, mode, tabs, U, inv_hid):
    """peel from the root; returns residual forward program size"""
    p, depth, used_lossy = e, 0, False
    while p != "x" and depth < 3:
        vals = [loop2.run(p, x, inv_hid) for x in xs]
        if len(p) == 2 or p[0] == "I":            # unary step
            op = p[0] if len(p) == 2 else ("I", p[1])
            fs = [fibre(op if isinstance(op, str) else op, v, tabs, U) for v in vals]
            child = p[1] if len(p) == 2 else p[2]
            if all(0 < f <= 16 for f in fs):
                p, depth = child, depth + 1; continue
            if mode >= 2 and not used_lossy:
                return loop2.size(child), "lossy-key"
            break
        # binary step
        if mode >= 1:
            l, r = p[1], p[2]
            if loop2.size(l) <= 1:
                p, depth = r, depth + 1; continue
            if loop2.size(r) <= 1:
                p, depth = l, depth + 1; continue
        break
    return loop2.size(p), "stop"


out = {}
for dom in ("list", "int"):
    loop2.set_domain(dom); U = loop2.DOM["universe"]
    rows = []
    fwd_B = []
    for k in range(1, 6):
        seed = f"{H}:{k}"
        c, hid = loop2.make_world(seed, "latent"); loop2.HIDDEN = hid
        hidden = {i for i, (_, ps, _) in enumerate(c) if not ps}
        B = json.load(open(f"results/LOOP2/B_{dom}_latent_w{k}.json"))
        O = {int(i) for i in json.load(open(f"results/LOOP2/O_{dom}_latent_w{k}.json"))["solved"]}
        for v in B["solved"].values():
            if v["via"] == "bidir":
                fwd_B.append(loop2.size(ast.literal_eval(v["forward_part"])))
        bs = {int(i) for i in B["solved"]}
        tabs = {}
        for i, (lv, ps, p) in enumerate(c):
            if not ps or lv == 1:
                continue
            e = expand(p, hid, hidden)                 # posed calls stay as ("I", k) into hid: evaluate with hid
            t = loop2.make_task(p, hid, f"{seed}:{i}")
            xs = [x for x, _ in t["train"]]
            row = {"w": k, "task": i, "level": lv, "full": loop2.size(e),
                   "group": "O_only" if (i in O and i not in bs) else ("B" if i in bs else "neither")}
            for m in (0, 1, 2):
                row[f"R{m}"] = residual(e, xs, m, tabs, U, hid)[0]
            rows.append(row)
    reach = max(fwd_B) if fwd_B else 0
    out[dom] = {"rows": rows, "B_forward_part_sizes": collections.Counter(fwd_B), "B_max_forward_part": reach}
    print("==", dom, "B forward parts reached:", dict(sorted(collections.Counter(fwd_B).items())), "max", reach)
    for g in ("B", "O_only", "neither"):
        rs = [r for r in rows if r["group"] == g]
        if not rs:
            continue
        line = f"  {g:8s} n={len(rs):2d} full {sum(r['full'] for r in rs)/len(rs):.1f}"
        for m in (0, 1, 2):
            line += f" | R{m} resid mean {sum(r[f'R{m}'] for r in rs)/len(rs):.1f}, <=reach {sum(1 for r in rs if r[f'R{m}'] <= reach)}"
        print(line)
json.dump(out, open("results/LOOP2/diag/reach.json", "w"), indent=1, default=str)
