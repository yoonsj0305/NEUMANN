"""Equivalence check: bitmask relation representation vs the frozen frozenset implementation (cda318e1)."""
import random, importlib.util, sys
spec = importlib.util.spec_from_file_location("old", sys.argv[1]); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
import loop3_suite as new
def to_old(v): return (v[0], frozenset(new.edges(v)))
r1, r2 = random.Random(5), random.Random(5)
bad = 0; n_checked = 0
for t in range(3000):
    lo, hi = random.Random(t).choice([(1, 3), (3, 4), (5, 9), (11, 14)])
    a_old = old._rand_rel(r1, lo, hi); a_new = new._rand_rel(r2, lo, hi)
    if to_old(a_new) != a_old: bad += 1; continue
    b_old = old._rand_rel(r1, lo, hi) if False else a_old
    for fam in new.FAMILIES["rel"]:
        n_checked += 1
        if to_old(new.FAMILIES["rel"][fam](a_new)) != old.FAMILIES["rel"][fam](a_old):
            bad += 1
    for op in ("conv", "comp", "ident"):
        if to_old(new.REL["U"][op](a_new)) != old.REL["U"][op](a_old): bad += 1
    for op in ("union", "inter", "compose"):
        if to_old(new.REL["B"][op](a_new, a_new)) != old.REL["B"][op](a_old, a_old): bad += 1
    c_new = new._rand_rel(r2, a_new[0], a_new[0]); c_old = old._rand_rel(r1, a_old[0], a_old[0])
    for op in ("union", "inter", "compose"):
        if to_old(new.REL["B"][op](a_new, c_new)) != old.REL["B"][op](a_old, c_old): bad += 1
u_new = [to_old(v) for v in new._universe_rel(3)]; u_old = old._universe_rel(3)
print("random instances 3000, family evaluations", n_checked, "mismatches", bad, "| universe identical:", u_new == u_old)
