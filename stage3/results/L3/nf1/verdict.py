"""NF-1 verdict, fixed before the sealed worlds existed. usage: verdict.py <work folder>. An answer counts only if the law it uses costs fewer bits to
choose than the observations hold beyond simple prediction (margin -10, fixed on used data); the rule is the same for every arm"""
import sys, os, math
from ns_score import *
MARGIN = -10
o = lambda t: 0 if isinstance(t, str) else 1 + sum(o(c) for c in t[1:])
lf = lambda t: 1 if isinstance(t, str) else sum(lf(c) for c in t[1:])


def code(res):
    s = set(); b = 0
    for x in res:
        b += 1 if x in s else 2 * math.log2(1 + abs(x)) + 1 + (x != 0); s.add(x)
    return b


def evidence(v):
    r = range(3, 16)
    return min(code([v[i] - q[i - 3] for i in r]) for q in (
        [0] * 13, [v[i-1] for i in r], [2*v[i-1] - v[i-2] for i in r], [3*v[i-1] - 3*v[i-2] + v[i-3] for i in r],
        [v[i-2] for i in r], [v[i-3] for i in r], [2*v[i-1] for i in r], [v[i-1]*v[i-1] // max(1, v[i-2]) for i in r]))


def rule(R, P):
    out = {}
    for i, r in R.items():
        if r[0]:
            t = parse(r[5]); r = r if evidence(P[i]["v"]) - o(t)*3.585 - lf(t)*2 >= MARGIN else (0,) + r[1:]
        out[i] = r
    return out


f = lambda x: "%+.1f%%p [%+.1f, %+.1f]" % x
if __name__ == "__main__":
    d = sys.argv[1] + "/"
    P = truth(d + "sealed.txt"); names = [a for a in "N0 N0L I I2 IJ I20 X Lin S S0 P O".split() if os.path.exists(d + a + ".txt")]
    raw = {a: load(d + a + ".txt", P) for a in names}; A = {a: rule(raw[a], P) for a in names}
    SH = [i for i in P if P[i]["g"][0] != "U"]; H = [i for i in SH if P[i]["hard"]]; U = [i for i in P if P[i]["g"][0] == "U"]
    G = [.002, .005, .01, .02, .05, .1, .2, .5]
    for nm, ids, X in (("shared worlds, hard", H, A), ("shared worlds, all", SH, A), ("nothing shared (U)", U, A), ("shared worlds, hard, without the evidence rule", H, raw)):
        print(f"== {nm} n={len(ids)}: % solved (ms) | wrong | CPU s")
        for a in names:
            print(a.ljust(4), " ".join(f"{1e3*b:g}:{100*solved(X[a], ids, b)/len(ids):.1f}" for b in G + ([2.1] if a == "N0L" else [])),
                  "|", sum(X[a][i][0] < 0 for i in ids), f"| {sum(X[a][i][1] for i in ids):.0f}")
    D = lambda a, b, ids, t, t2=None: diff(A[a], A[b], P, ids, t, t2)
    k1, k1b = D("I", "N0", H, .5), D("I", "N0L", H, .5, 2.1); k2, k2b = D("I", "IJ", H, .5), D("I", "IJ", H, .01)
    k3, k4, k5, k5p, u = D("I", "X", H, .5), D("I", "S", H, .5), D("I", "Lin", H, .5), D("I", "P", H, .55), D("I", "N0", U, .5)
    g = [100*solved(A[a], H, .5)/len(H) for a in ("N0", "I20", "I")]; k7 = D("I", "I20", H, .5)
    K1 = k1[0] >= 4 and k1[1] > 0 and k1b[1] > 0; K2 = k2[1] > 0 or k2b[1] > 0; K3 = k3[0] >= 3 and k3[1] > 0; K4 = k4[1] > 0
    K7 = g[0] < g[1] < g[2] and k7[1] > 0
    print("K1 new concepts, new ability: I - NS-0", f(k1), "(>= +4, lower end > 0); I at 500 ms - NS-0 at 2,000 ms", f(k1b), "(lower end > 0) =>", K1)
    print("K2 the network's share in forming them: I - compression rule, 500 ms", f(k2), "10 ms", f(k2b), "(either lower end > 0) =>", K2)
    print("K3 it is the concepts: I - concepts of another world", f(k3), "(>= +3, lower end > 0) =>", K3)
    print("K4 I - symbolic engine", f(k4), "(lower end > 0) =>", K4)
    print("K5 I - linear learner", f(k5), "=>", k5[1] > 0, "; I - pure network", f(k5p), "=>", k5p[1] > 0)
    E = truth(d + "ext.txt"); X = {a: load(d + "ext_" + a + ".txt", E) for a in ("N0", "I", "IJ", "S")}; Y = {a: rule(X[a], E) for a in X}
    c = lambda R: [sum(r[0] == k for r in R.values()) for k in (1, -1, 0)]
    for a in X: print("external", a.ljust(3), "right/wrong/none", c(Y[a]), "without the rule", c(X[a]))
    n = len(E); K6 = u[0] >= -1 and c(Y["I"])[0] >= c(Y["N0"])[0] - .01*n and c(Y["I"])[1] <= c(Y["N0"])[1] + .01*n
    print("K6 no harm: worlds that share nothing", f(u), "(>= -1); external right not lower and wrong not higher than NS-0 by more than 1% of the problems =>", K6)
    print("K7 growth: hard solved after 0, 20, 80 problems", " ".join("%.1f" % x for x in g), "last step", f(k7), "(rising, lower end > 0) =>", K7)
    print("second judge seed, I2 - NS-0", f(D("I2", "N0", H, .5)), "(record)")
    y = lambda b: "YES" if b else "NO"
    print("VERDICT forms new executable concepts that give an ability it did not have (K1, K3, K6):", y(K1 and K3 and K6), "| the network rather than the rule forms them (K2):", y(K2),
          "| the whole beats the symbolic engine (K4):", y(K4), "| grows with experience (K7):", y(K7))
