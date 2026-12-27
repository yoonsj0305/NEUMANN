"""Independent verification of an invented execution unit (2026-12-04): the binary->decimal converter of L9
   conv2to10 = fold(λacc,e. add(acc, dec_sqplus(e, acc)), const "0", bits most significant first)
separately from the OOD accuracy of the tasks that use it.

Proof (by induction over the bit list b_1..b_n, most significant first), assuming the two module lemmas
   L1  add(u, w) = u + w            for all numerals u, w
   L2  dec_sqplus(e, a) = e*e + a   for all numerals e, a
acc_0 = 0;  acc_{i+1} = acc_i + (b_i^2 + acc_i) = 2 acc_i + b_i   (b_i in {0,1} so b_i^2 = b_i)
=> acc_n = sum_i b_i 2^(n-i) = value of the binary numeral (Horner).  So the converter is correct for every input
whenever L1 and L2 hold; L1 and L2 are learned modules, so they are checked here (exhaustively on a bounded domain and
on random large values): status of the converter = PROVEN conditional on L1, L2 (bounded-verified).
Also measured: the cost of using the invented converter vs the system's own rep/parse (direct baseline)."""
import json, random, sys, time
sys.argv = ["x"]
sys.path.insert(0, ".")
exec(open("audit_dup.py").read().split("itasks, idesc")[0].replace('sys.argv = ["x"]', ''))
import fold_decomp as F
from ext1 import eval_expr
import plan2 as P

R = {}
body = ("call", "add", ("acc",), ("call", "dec_sqplus", ("e",), ("acc",)))
conv = ("fold", body, ("const", "0"), F.list_expr(0, "suf"))


def env_of(bits):
    return C.envp(["<bos>"] + list(bits) + ["="], C.KIND, 1)


def run_conv(vals):
    envs = [env_of(P.rep(v, 2)) for v in vals]
    return eval_expr(conv, envs, LIB_CTX)


# converter: exhaustive below 2^14, random large
t = time.process_time()
vals = list(range(1 << 14))
outs = run_conv(vals)
bad = [v for v, o in zip(vals, outs) if o is None or tuple(o) != tuple(P.rep(v, 10))]
R["converter_exhaustive_lt_2^14"] = {"n": len(vals), "errors": len(bad), "first_errors": bad[:5], "cpu": round(time.process_time() - t, 2)}
r = random.Random(7)
big = [r.randrange(1 << (n - 1), 1 << n) for n in [r.randint(20, 400) for _ in range(300)]]
t = time.process_time()
outs = run_conv(big)
bad = [v for v, o in zip(big, outs) if o is None or tuple(o) != tuple(P.rep(v, 10))]
R["converter_random_20_400_bits"] = {"n": len(big), "errors": len(bad), "cpu": round(time.process_time() - t, 2)}

# lemma L1: add
add = lib["add"]
pairs = [(u, w) for u in range(300) for w in range(300)]
t = time.process_time()
o = add.call_many([(tuple(P.rep(u, 10)), tuple(P.rep(w, 10))) for u, w in pairs])
e1 = sum(1 for (u, w), x in zip(pairs, o) if x is None or P.parse(x, 10) != u + w)
pairs2 = [(r.randrange(10 ** 30), r.randrange(10 ** 30)) for _ in range(2000)]
o = add.call_many([(tuple(P.rep(u, 10)), tuple(P.rep(w, 10))) for u, w in pairs2])
e1b = sum(1 for (u, w), x in zip(pairs2, o) if x is None or P.parse(x, 10) != u + w)
R["L1_add"] = {"exhaustive_lt_300^2": len(pairs), "errors": e1, "random_lt_1e30": len(pairs2), "errors_random": e1b,
               "cpu": round(time.process_time() - t, 2)}
# lemma L2: dec_sqplus(e, a) for e in {0,1}
sq = lib["dec_sqplus"]
pairs = [(e, a) for e in (0, 1) for a in range(20000)]
t = time.process_time()
o = sq.call_many([(tuple(P.rep(e, 10)), tuple(P.rep(a, 10))) for e, a in pairs])
e2 = sum(1 for (e, a), x in zip(pairs, o) if x is None or P.parse(x, 10) != e * e + a)
pairs2 = [(r.randrange(2), r.randrange(10 ** 40)) for _ in range(2000)]
o = sq.call_many([(tuple(P.rep(e, 10)), tuple(P.rep(a, 10))) for e, a in pairs2])
e2b = sum(1 for (e, a), x in zip(pairs2, o) if x is None or P.parse(x, 10) != e * e + a)
R["L2_dec_sqplus_e01"] = {"exhaustive": len(pairs), "errors": e2, "random_a_lt_1e40": len(pairs2), "errors_random": e2b,
                          "cpu": round(time.process_time() - t, 2)}

# cost: invented converter vs direct rep/parse, on 2000 random 64-bit and 256-bit numbers
for nb in (64, 256):
    vs = [r.randrange(1 << (nb - 1), 1 << nb) for _ in range(2000)]
    t = time.process_time(); run_conv(vs); tc = time.process_time() - t
    t = time.process_time(); [P.rep(P.parse(P.rep(v, 2), 2), 10) for v in vs]; td_ = time.process_time() - t
    R[f"cost_{nb}bit_x2000"] = {"invented_s": round(tc, 3), "direct_rep_parse_s": round(td_, 4), "ratio": round(tc / max(td_, 1e-9), 1)}
R["status"] = ("PROVEN conditional on L1, L2 (induction above); L1, L2 bounded-verified with 0 errors"
               if R["L1_add"]["errors"] == 0 and R["L2_dec_sqplus_e01"]["errors"] == 0
               and R["converter_exhaustive_lt_2^14"]["errors"] == 0 else "REFUTED (see errors)")
json.dump(R, open("results/CHAIN/verify_conv2to10.json", "w"), indent=1)
print(json.dumps(R, indent=1))
