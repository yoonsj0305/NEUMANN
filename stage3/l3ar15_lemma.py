"""AR15 P0-B lemma check (offline, rel): (L1) random compositions of observed-monotone operations are monotone;
(L2) least models of positive laws over monotone operations are monotone in x; autonomous vs human polarity table.
Usage: python3 l3ar15_lemma.py"""
import json, random, time
import loop2, loop3, l3s5_axiom as X, l3ar_axiom as AR

t0 = time.process_time()
loop3.set_dom("rel")
V = loop2.DOM["universe"]
P = AR.acquire_props("rel", V)
leq, mono = P["leq"], set(P["mono"])
r = random.Random("AR15-B-lemma")
pairs = []
while len(pairs) < 300:
    a, b = r.choice(V), r.choice(V)
    j = AR._ap(loop2.BINARY["union"], a, b)
    if j is not None and j != a:
        pairs.append((a, j))
U = [u for u in loop2.UNARY if u in mono]; B = [b for b in loop2.BINARY if b in mono]


def rterm(k):
    if k == 0:
        return "x"
    if r.random() < 0.4:
        return (r.choice(U), rterm(k - 1))
    s = r.randrange(0, k)
    return (r.choice(B), rterm(s), rterm(k - 1 - s))


viol1 = n1 = 0
for _ in range(200):
    t = rterm(r.randrange(1, 5))
    for a, b in pairs:
        fa, fb = loop2.safe(t, a, []), loop2.safe(t, b, [])
        if fa is None or fb is None:
            continue
        n1 += 1; viol1 += not leq(fa, fb)
# L2: positive laws of the C2 language whose operations are all monotone
T = [(t, s) for t, s in X.A.terms(2) if -1 not in X.A.polarity(t)]
Tm = [t for t, _ in T if AR.term_ops(t) <= mono]
viol2 = n2 = 0
for _ in range(200):
    laws = [r.choice(Tm)] + ([r.choice(Tm)] if r.random() < 0.5 else [])
    if all("y" in repr(l) for l in laws):
        continue
    for a, b in pairs[:100]:
        ma, mb = X.A.least_model(list(laws), a), X.A.least_model(list(laws), b)
        if ma is None or mb is None:
            continue
        n2 += 1; viol2 += not leq(ma, mb)
# control: the refuted operation does break monotonicity in compositions
viol0 = sum(not leq(loop2.safe(("comp", "x"), a, []), loop2.safe(("comp", "x"), b, [])) for a, b in pairs)
human = {"comp": "antitone (flips polarity)", "ident": "constant (discards argument)"}
out = {"order": P["order"], "mono_observed": sorted(mono), "refuted_observed": P["refuted"], "human_polarity": human,
       "agreement": sorted(set(loop2.UNARY) | set(loop2.BINARY)) == sorted(mono | set(P["refuted"])) and set(P["refuted"]) == {"comp"},
       "L1": {"terms": 200, "checks": n1, "violations": viol1}, "L2": {"law_sets": 200, "checks": n2, "violations": viol2},
       "control_comp_violations": viol0, "cpu": round(time.process_time() - t0, 2)}
json.dump(out, open("results/L3/ar15/B/lemma.json", "w"), indent=1)
print(json.dumps(out, indent=1))
