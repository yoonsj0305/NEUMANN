"""SR1 point 3: general structural counterexample generation and proof-scope check for relational candidates.

First principle (bounded horizon): an object program built from compose / union / inter / conv / ident has a finite
syntactic horizon h(P): entry (i, j) of P(R) depends only on walks of length <= h(P) in R
(h(x) = 1, h(compose(a, b)) = h(a) + h(b), h(union/inter(a, b)) = max, h(conv a) = h(a), h(ident a) = 0; comp is
non-monotone and makes h undefined). A reference that needs unbounded walks (closures) can therefore only be separated
from P on inputs with a shortest walk longer than h(P), i.e. n >= h(P) + 2 nodes. Exhaustive certification on n <= N
is uninformative against such P when h(P) >= N - 1. This module (i) computes h for M0 candidates, (ii) compares
generic input generators for finding counterexamples, none tailored to a candidate:
  G_small    exhaustive n = 1..4 (66,066 relations)
  G_uniform  uniform random relations, n = 5..12 (density 1/2)
  G_density  random relations, n = 5..12, density swept over {1/n, 2/n, 1/4, 1/2}
  G_extreme  maximal-diameter structures (chains, cycles) n = 5..16 [Assumption: diameter is the scale parameter for
             walk-bounded programs; this family is a human prior about relational structure, recorded as such]
Only the reference decides refutation, so every generator is sound; they differ in cost to the first counterexample."""
import ast, json, random, time
import vkernel as VK, loop3_suite as S


def horizon(t):
    if t in ("x", "u", "r"):
        return 1 if t == "x" else None
    op = t[0]
    if op == "compose":
        a, b = horizon(t[1]), horizon(t[2])
        return None if a is None or b is None else a + b
    if op in ("union", "inter"):
        a, b = horizon(t[1]), horizon(t[2])
        return None if a is None or b is None else max(a, b)
    if op == "conv":
        return horizon(t[1])
    if op == "ident":
        return 0
    return None          # comp: not walk-local


def substitute_horizon(prog_tokens, fp, fq):
    """horizon of a straight-line M0 program whose holes are walk-local terms: walk lengths multiply through sequential
    application (applying P to a relation of horizon a gives horizon h(P) * a) and add through compose inside Q"""
    st = [1]
    for t in prog_tokens:
        if t == "DUP":
            st.append(st[-1])
        elif t == "SWAP":
            st[-1], st[-2] = st[-2], st[-1]
        elif t == "DROP":
            st.pop()
        elif type(t) is tuple and t[0] == "P":
            a = st.pop()
            h = horizon(fp[t[1]])
            st.append(None if a is None or h is None else a * h)
        elif type(t) is tuple and t[0] == "Q":
            r, u = st.pop(), st.pop()
            h = q_horizon(fq[t[1]], u, r)
            st.append(h)
        else:
            return None
    return st[-1] if len(st) == 1 else None


def q_horizon(t, hu, hr):
    if t == "u":
        return hu
    if t == "r":
        return hr
    op = t[0]
    if op == "compose":
        a, b = q_horizon(t[1], hu, hr), q_horizon(t[2], hu, hr)
        return None if a is None or b is None else a + b
    if op in ("union", "inter"):
        a, b = q_horizon(t[1], hu, hr), q_horizon(t[2], hu, hr)
        return None if a is None or b is None else max(a, b)
    if op == "conv":
        return q_horizon(t[1], hu, hr)
    if op == "ident":
        return 0
    return None


def rel(n, edges):
    return (n, sum(1 << (i * n + j) for i, j in edges))


def gen_small():
    for n in range(1, 5):
        for m in range(1 << (n * n)):
            yield (n, m)


def gen_uniform(seed, count):
    r = random.Random(seed)
    for _ in range(count):
        n = r.randrange(5, 13)
        yield (n, r.getrandbits(n * n))


def gen_density(seed, count):
    r = random.Random(seed)
    for k in range(count):
        n = r.randrange(5, 13)
        p = [1 / n, 2 / n, 0.25, 0.5][k % 4]
        yield rel(n, [(i, j) for i in range(n) for j in range(n) if r.random() < p])


def gen_extreme():
    for n in range(5, 17):
        yield rel(n, [(i, i + 1) for i in range(n - 1)])
        yield rel(n, [(i, (i + 1) % n) for i in range(n)])


def first_counterexample(cand, ref, gen, limit):
    for k, x in enumerate(gen):
        if k >= limit:
            return None, k
        y = ref(x)
        if y is None:
            continue
        if cand(x) != y:
            return x, k + 1
    return None, limit


if __name__ == "__main__":
    K = VK.Kernel("rel")
    rows = []
    for f, fam in (("PC_rel_equivalence_closure_dev2", "equivalence_closure"), ("PC_rel_common_descendant_dev1", "common_descendant")):
        d = json.load(open(f"results/L3/dev/{f}.json"))
        comb = ast.literal_eval(d["comb"]); fp = [ast.literal_eval(p) for p in d["fills_P"]]; fq = [ast.literal_eval(p) for p in d["fills_Q"]]
        cand = lambda x, comb=comb, fp=fp, fq=fq: VK.run_m0(K, comb, fp, fq, x)
        ref = S.FAMILIES["rel"][fam]
        h = substitute_horizon(comb, fp, fq)
        row = {"family": fam, "comb": d["comb"], "horizon": h,
               "min_nodes_to_separate_if_closure_needs_long_walks": None if h is None else h + 2}
        for name, g, lim in (("G_small", gen_small(), 66066), ("G_uniform", gen_uniform(1, 20000), 20000),
                             ("G_density", gen_density(1, 20000), 20000), ("G_extreme", gen_extreme(), 24)):
            t0 = time.process_time()
            x, k = first_counterexample(cand, ref, g, lim)
            row[name] = {"found": x is not None, "inputs_tried": k, "cpu": round(time.process_time() - t0, 2),
                         "counterexample_nodes": None if x is None else x[0]}
        rows.append(row)
        print(json.dumps(row))
    json.dump(rows, open("results/L3/sr1_structural_counterexamples.json", "w"), indent=1)
