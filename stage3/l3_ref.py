"""EVALUATOR ONLY (L3-SR0 contract G0-b): reference combinators written by a human, used only to score M1
(identification) and to audit G0-a. The learner (l3_learn.py) must never import this file.
Semantics as M0 programs; an acquired combinator is "equivalent" to a reference if they agree on the kernel domain
for every hole binding in the evaluator's binding sample."""
FIX = (("LOOP", ("DUP", ("P", 0), "OVER", "OVER", "EQ")), ("LOOP", ("SWAP", "DROP", "BOTTOM")))
COND = ("DUP", "DUP", ("P", 0), "SWAP", ("P", 1), "EQ", ("IF", (("P", 2),), (("P", 3),)))
COND_X = ("DUP", "DUP", ("P", 0), "EQ", ("IF", (("P", 1),), (("P", 2),)))          # p(x) == x special form
REC = (("LOOP", ("DUP", ("P", 0), "OVER", "OVER", "EQ")), ("LOOP", (("Q", 0), "BOTTOM")))
REFS = {"FIX": FIX, "COND": COND, "COND_X": COND_X, "REC": REC}
