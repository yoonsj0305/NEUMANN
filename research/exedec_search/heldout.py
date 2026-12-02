import sys, json, random, glob
sys.path.insert(0,'.')
from deepcoder_synth import D, parse_inputs
def rand_like(v, r):
    if type(v)==list: return [r.randint(-10,10) for _ in range(r.randint(0,5))]
    return r.randint(0,5)
res={}
for f in sorted(glob.glob("out_*_100.json"))+["out_COMPOSE_DIFFERENT_CONCEPTS_50.json"]:
    split=f[4:].rsplit("_",1)[0]
    rows={json.loads(l)["index"]:json.loads(l) for l in open(f"/home/claude/ext/exedec/data/test_data/deepcoder/{split}.jsonl")}
    out=json.load(open(f)); sol=[o for o in out if o["solved"]]; agree=0
    for o in sol:
        d=rows[o["index"]]; base=parse_inputs(d["inputs"][0]); r=random.Random(o["index"])
        g=D.Program.from_str(d["program"]); p=D.Program.from_str(o["program"]); good=True; n=0
        while n<50:
            env={k:rand_like(v,r) for k,v in base.items()}
            args=[env[f"x{j}"] for j in range(len(env))]
            gs=g.run(args)
            if gs is None: continue
            n+=1; ps=p.run(args)
            if ps is None or ps.get_output()!=gs.get_output(): good=False; break
        agree+=good
    res[split]=(len(out),len(sol),agree)
    print(split, "n",len(out),"solved",len(sol),"heldout-exact",agree, round(agree/len(out),3))
