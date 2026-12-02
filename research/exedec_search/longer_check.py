import json, random, sys, time
sys.argv=['x']
exec(open('heldout_any.py').read().split('res={}')[0])
import bidir
rows={json.loads(l)["index"]:json.loads(l) for l in open("/home/claude/ext/exedec/data/test_data/deepcoder/LENGTH_GENERALIZATION.jsonl")}
out=json.load(open('uni_LENGTH_GENERALIZATION_50.json'))
nst=lambda p: sum(1 for s in p.split("|") if "INPUT" not in s)
def strict(prog, d, seed):
    base=parse_inputs(d["inputs"][0]); r=random.Random(seed); g=D.Program.from_str(d["program"]); p=D.Program.from_str(prog); n=0
    while n<50:
        env={k:rand_like(v,r) for k,v in base.items()}; args=[env[f"x{j}"] for j in range(len(env))]
        gs=g.run(args)
        if gs is None: continue
        n+=1; ps=p.run(args)
        if ps is None or ps.get_output()!=gs.get_output(): return False
    return True
fixed=0; tot=0
for o in out:
    if not o["solved"] or nst(o["program"])<=5: continue
    d=rows[o["index"]]; tot+=1; t=time.process_time()
    e=bidir.synthesize(d["inputs"], d["outputs"], time_limit=120.0)
    prog=bidir.to_program(e, list(parse_inputs(d["inputs"][0]).keys())) if e else None
    ok=False
    try: ok = prog is not None and bidir.check(prog,d["inputs"],d["outputs"]) and strict(prog,d,o["index"])
    except Exception: pass
    fixed+=ok; print(o["index"], "len", nst(prog) if prog else None, "strict", ok, "cpu", round(time.process_time()-t,1), flush=True)
print("longer cases", tot, "strict-correct with 120s", fixed)
