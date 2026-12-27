import json, time, sys, loop3, l3ar_harness as H, l3bidir2, l3laws_data, l3ar25_domain as D
cnt=[0]
orig=l3bidir2.bidir2
import types
src=open("l3bidir2.py").read().replace("    def step(req, op, side, a_vec, law):\n        nreq = []","    def step(req, op, side, a_vec, law):\n        CNT[0] += 1\n        nreq = []")
ns={"CNT":cnt}; exec(compile(src,"b2","exec"),ns)
out=[]
for s in sys.argv[1:]:
    for t in D.tasks_of(s):
        if t.domain!="nat": continue
        loop3.set_dom("nat")
        laws={tuple(k.split("/")): v for k, v in l3laws_data.LAWS["nat"].items()}
        fit=[(x,y) for x,y in t._fit() if y is not None]
        if len(fit)<2: continue
        cnt[0]=0; t0=time.process_time()
        try: r=ns["bidir2"]([x for x,_ in fit],[y for _,y in fit],laws,True,2,3)
        except Exception: r=None
        out.append((s,t.name,cnt[0],round(time.process_time()-t0,3),r is not None))
json.dump(out,open("results/L3/ar46/diag/bidir_steps_%s.json"%"_".join(sys.argv[1:]),"w"))
ok=[o for o in out if o[4]]
print(len(out), "found", len(ok), "max steps among found", max([o[2] for o in ok] or [0]), "steps>20000", sum(o[2]>20000 for o in out), "cpu total", round(sum(o[3] for o in out),1), "cpu of >20000", round(sum(o[3] for o in out if o[2]>20000),1))
print(sorted(o[2] for o in ok)[-10:])
