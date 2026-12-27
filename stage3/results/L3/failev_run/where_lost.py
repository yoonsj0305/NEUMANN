# where the evidence is lost: contents of the re-solutions (scorer's side, after the verdict; not part of it)
import json,sys,collections
sys.path.insert(0,"../../.."); import abs_lang as L
d="learn/"; tt=lambda t:t if isinstance(t,str) else tuple(tt(x) for x in t); W="H1 H2 H3 H4 H5 L1 L2 L4 L5 L6".split(); T=collections.Counter()
for w in W:
    tr=json.load(open(d+f"{w}_truth.json")); st=json.load(open(d+f"{w}_start.json")); hid=tr["hidden"]; have={L.PROBE.raw(tt(c["body"])) for c in st["library"]}; lack=[h for h in hid if L.PROBE.raw(tt(h["body"])) not in have]
    R=[json.loads(l) for l in open(d+f"{w}_resolve_{w}.jsonl")]
    S=[(r["id"],L.Solution(tt(r["best"]["solution"]["term"]),{k:tuple(v) for k,v in r["best"]["solution"]["obs"].items()})) for r in R if r["best"]]; uses={h:0 for h in range(len(lack))}
    for i,s in S:
        p=tr["problems"][i]; T["kept re-solutions"]+=1; T["ops of the re-solution"]+=L.ops(s.t); T["ops of the true term"]+=L.ops(tt(p["term"]))
    for n,h in enumerate(lack):
        k=sum(bool(s.edges({"arity":h["arity"],"body":tt(h["body"])})) for _,s in S); T["lacked hidden concepts"]+=1; T["visible by value in >=2 re-solutions"]+=k>=2; T["visible in >=1"]+=k>=1
print(dict(T)); print("mean operations: re-solution %.1f, true term %.1f"%(T["ops of the re-solution"]/T["kept re-solutions"],T["ops of the true term"]/T["kept re-solutions"]))
