"""Seeded solver: the forward solver of loop2 with extra cost-0 leaves. A seed is a sub-program s whose value s(x) is
treated as a newly observed variable (an intermediate goal): its description is paid once, its uses are free (sharing),
so a program that uses the intermediate twice is shallow. Programs found are directly executable (s is inlined)."""
import loop2
from loop2 import safe, verify


def solve_seeded(task, vocab_u, inv, budget_nodes, costs, seeds):
    xs = [x for x, _ in task["train"]]
    target = tuple(y for _, y in task["train"])
    bank = {0: [("x", tuple(xs))]}
    seen = {tuple(xs)}
    for s in seeds:
        v = tuple(safe(s, x, inv) for x in xs)
        if any(t is None for t in v) or v in seen:
            continue
        seen.add(v); bank[0].append((s, v))
        if v == target and verify(s, task, inv):
            return s, 0
    nodes = 0
    big = loop2.DOM["big"]
    un = [(op, costs[op]) for op in vocab_u]
    bi = [(op, costs[op]) for op in loop2.BINARY]

    def ap1(op, v):
        out = []
        for a in v:
            b = safe((op[0], op[1], "x") if isinstance(op, tuple) else (op, "x"), a, inv)
            if b is None:
                return None
            out.append(b)
        return tuple(out)

    for C in range(1, 40):
        for op, c in un:
            if c > C:
                continue
            for prog, v in list(bank.get(C - c, ())):
                nodes += 1
                nv = ap1(op, v)
                if nv is None:
                    continue
                p = (op[0], op[1], prog) if isinstance(op, tuple) else (op, prog)
                # the target is checked BEFORE observational-equivalence pruning: a program that matches the training
                # outputs but fails verification must not block a later, different program with the same training values
                if nv == target and verify(p, task, inv):
                    return p, nodes
                if nv in seen:
                    continue
                seen.add(nv)
                bank.setdefault(C, []).append((p, nv))
                if nodes >= budget_nodes:
                    return None, nodes
        for op, c in bi:
            for c1 in range(0, C - c + 1):
                for p1, v1 in list(bank.get(c1, ())):
                    for p2, v2 in list(bank.get(C - c - c1, ())):
                        nodes += 1
                        try:
                            nv = tuple(loop2.BINARY[op](a, b) for a, b in zip(v1, v2))
                        except Exception:
                            continue
                        if any(t is None or big(t) for t in nv):
                            continue
                        p = (op, p1, p2)
                        if nv == target and verify(p, task, inv):
                            return p, nodes
                        if nv in seen:
                            continue
                        seen.add(nv)
                        bank.setdefault(C, []).append((p, nv))
                        if nodes >= budget_nodes:
                            return None, nodes
    return None, nodes
