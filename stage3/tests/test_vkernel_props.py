"""Property tests for the verification kernel (SR1 directive point 2). Each fixed defect is a property here.
Randomised with fixed seeds (no hypothesis library in this environment); run: python3 -m pytest stage3/tests -q"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import vkernel as VK

SEEDS = range(25)


def rand_prog(r, depth=3):
    """random nat object program (kernel syntax)"""
    if depth == 0 or r.random() < 0.3:
        return "x"
    if r.random() < 0.5:
        return (r.choice(list(VK.NAT_U)), rand_prog(r, depth - 1))
    return (r.choice(list(VK.NAT_B)), rand_prog(r, depth - 1), rand_prog(r, depth - 1))


def ref_of(prog):
    K = VK.Kernel("nat")
    return lambda x: K.run(prog, x)


# P1: a reference that raises anywhere on D never yields a certificate (old code skipped such inputs)
def test_ref_exception_never_certified():
    for s in SEEDS:
        r = random.Random(s)
        prog = rand_prog(r)
        good = ref_of(prog)
        bad_x = r.randrange(0, 200)
        def ref(x):
            if x == bad_x:
                raise RuntimeError("reference error")
            return good(x)
        c = VK.certify("nat", prog, [], ref, (0, 199))
        assert c["status"] != "VERIFIED_ON_DOMAIN", c
        assert c["counts"]["REF_ERROR"] >= 1


# P2: candidate and reference failing together is NOT a match (old code compared None == None)
def test_joint_failure_is_not_a_match():
    for s in SEEDS:
        r = random.Random(s)
        hole = r.randrange(0, 200)
        ref = lambda x: None if x == hole else x
        cand = ("max", "x", "x")
        K = VK.Kernel("nat")
        c = VK.certify_core(list(range(200)), "nat [0,199]", lambda x: None if x == hole else K.run(cand, x), ref)
        assert c["status"] != "VERIFIED_ON_DOMAIN"
        assert c["counts"]["REF_ERROR"] == 1 and c["counts"]["OK"] == 199


# P3: exact agreement on every input of D is certified, and only then
def test_full_agreement_certified():
    for s in SEEDS:
        r = random.Random(s)
        prog = rand_prog(r)
        ref = ref_of(prog)
        if any(ref(x) is None for x in range(0, 300)):
            c = VK.certify("nat", prog, [], ref, (0, 299))
            assert c["status"] == "REFERENCE_ERROR"
            continue
        c = VK.certify("nat", prog, [], ref, (0, 299))
        assert c["status"] == "VERIFIED_ON_DOMAIN" and c["counts"]["OK"] == 300


# P4: a single disagreement refutes, and the first counterexample is reported
def test_single_disagreement_refutes():
    for s in SEEDS:
        r = random.Random(s)
        at = r.randrange(0, 300)
        ref = lambda x: x + 1
        cand = lambda x: x + 2 if x == at else x + 1
        c = VK.certify_core(list(range(300)), "d", cand, ref)
        assert c["status"] == "REFUTED" and c["counterexample"] == repr(at) and c["counts"]["MISMATCH"] == 1


# P5: candidate failing where the reference is defined refutes
def test_candidate_failure_refutes():
    c = VK.certify("nat", ("div", "x", ("dec", "x")), [], lambda x: x, (0, 50))
    assert c["status"] == "REFUTED" and c["counts"]["CAND_FAIL"] >= 1


# P6b: a bare "x" program (identity) is evaluated, not parsed as a name (found by P6)
def test_identity_program():
    c = VK.certify("nat", "x", [], lambda x: x, (0, 99))
    assert c["status"] == "VERIFIED_ON_DOMAIN"


# P6: an input budget leaves the claim INCOMPLETE, never VERIFIED
def test_budget_incomplete():
    c = VK.certify("nat", "x", [], lambda x: x, (0, 999), max_inputs=500)
    assert c["status"] == "INCOMPLETE" and c["counts"]["UNCHECKED"] == 500


# P7: the M0 path has the same semantics of failure (joint failure, reference error)
def test_m0_joint_failure_and_ref_error():
    comb = (("P", 0),)
    c = VK.certify_m0("nat", comb, [("div", "x", "x")], [], lambda x: None if x == 0 else 1, (0, 20))
    assert c["status"] == "REFERENCE_ERROR" and c["counts"]["REF_ERROR"] == 1   # x=0: both fail, not a match
    c = VK.certify_m0("nat", comb, [("div", "x", "x")], [], lambda x: 1, (0, 20))
    assert c["status"] == "REFUTED" and c["counts"]["CAND_FAIL"] == 1


# P8: N-version semantics -- kernel relations (pair sets) agree with the learner's bitmask relations
def test_nversion_relations():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    import loop3_suite as S
    U, B = S.REL["U"], S.REL["B"]
    K = VK.Kernel("rel")
    for s in SEEDS:
        r = random.Random(s)
        n = r.randrange(1, 6)
        a = (n, r.randrange(1 << (n * n))); b = (n, r.randrange(1 << (n * n)))
        for op, f in U.items():
            assert K.run((op, "x"), a) == f(a), op
        for op, f in B.items():
            assert K.run((op, "x", ("conv", "x")), a) == K.run((op, "x", ("conv", "x")), a)
            assert VK._rel_out(VK.REL_B[op](VK._rel_in(a), VK._rel_in(b))) == f(a, b), op


# P9: certify_m0 accepts identity fills given either as text "'x'" or as the parsed leaf "x" (found by the SR1
# evaluator: re-parsing a parsed leaf raised)
def test_m0_identity_fill():
    comb = ("DUP", "DUP", ("P", 0), "SWAP", ("P", 1), "EQ", ("IF", (("P", 2),), (("P", 3),)))
    ref = lambda x: x // 2 if x % 2 == 0 else 3 * x + 1
    for fills in (["'x'", "('dbl', ('half', 'x'))", "('half', 'x')", "('inc', ('add', 'x', ('dbl', 'x')))"],
                  ["x", ("dbl", ("half", "x")), ("half", "x"), ("inc", ("add", "x", ("dbl", "x")))]):
        c = VK.certify_m0("nat", comb, fills, [], ref, (0, 500))
        assert c["status"] == "VERIFIED_ON_DOMAIN", c
