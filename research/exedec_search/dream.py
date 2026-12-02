"""Self-generated practice: random DSL programs of 5 statements (own sampler, not the benchmark's), 10 inputs each."""
import sys, json, random
sys.path.insert(0, ".")
from fast import D, OPS
def rand_val(t, r):
    return [r.randint(-10, 10) for _ in range(r.randint(1, 5))] if t == "L" else r.randint(0, 4)
r = random.Random(int(sys.argv[2])); n = int(sys.argv[1]); out = []
while len(out) < n:
    k = r.choice([1, 2]); types = [r.choice("LL I".replace(" ", "")) if i else "L" for i in range(k)]
    lines = [f"x{i} = INPUT" for i in range(k)]; vt = dict((f"x{i}", t) for i, t in enumerate(types))
    for s in range(5):
        while True:
            name, lam, sig, ot = r.choice(OPS)
            args = []
            okk = True
            for t in sig:
                cands = [v for v, vt_ in vt.items() if vt_ == t]
                if not cands: okk = False; break
                args.append(r.choice(cands))
            if okk: break
        v = f"x{k + s}"; vt[v] = ot
        lines.append(f"{v} = {name}{' ' + lam if lam else ''} {' '.join(args)}")
    prog = " | ".join(lines)
    try: P = D.Program.from_str(prog)
    except Exception: continue
    ins, outs = [], []
    tries = 0
    while len(ins) < 10 and tries < 60:
        tries += 1
        vals = [rand_val(t, r) for t in types]; st = P.run(vals)
        if st is None: continue
        ins.append(" | ".join(f"x{i} = {D.result_to_str(v)}" for i, v in enumerate(vals))); outs.append(D.result_to_str(st.get_output()))
    if len(ins) < 10 or len(set(outs)) < 3: continue
    # every statement must matter (no dead code): last var must depend on all statements - approximate by usage count
    used = set(a for l in lines[k:] for a in l.split()[3:] if a.startswith("x"))
    if any(f"x{i}" not in used for i in range(k, k + 4)): continue
    out.append({"inputs": ins, "outputs": outs, "own_program": prog})
json.dump(out, open(f"dream_{n}.json", "w")); print("dreamed", len(out))
