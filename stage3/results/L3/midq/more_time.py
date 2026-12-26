"""The frozen list engine (l3lst.py, arm RES, untouched) with 4 times its time (120 CPU s) on the 84 tasks. python3 more_time.py <part 0|1>
Order fixed by hash, so a partial run is a random sample. Development data; the engine is only given more time."""
import sys,json,re,hashlib,time; sys.path.insert(0,'../../..'); import l3lst as L
src=open('../listneed/need.py').read(); F=re.search(r"F='''(.*?)'''",src,re.S).group(1); need=dict(x.split() for x in F.replace('\n','').split(',') if x)
ids=sorted((i for i in need if any(c in need[i] for c in 'cwb')),key=lambda i:hashlib.sha256(('midq'+i).encode()).hexdigest()); assert len(ids)==84
if __name__=='__main__':
    p=int(sys.argv[1]); out=open(f'more_time.{p}.jsonl','a')
    for i in ids[p::2]:
        d=json.load(open(f'../ar59/listfn/{i}.json')); E=[(L.parse(e['input']),L.parse(e['target'])) for e in d['examples']]; t=time.process_time(); s=L.solve(E[:16],{},'RES',0,t+120.0)
        r=None if s is None else all(L.run_st(s,x,{})==y for x,y in E[16:32]); out.write(json.dumps(dict(id=i,ok=r,cpu=round(time.process_time()-t,1),st=s and L.show(s)))+'\n'); out.flush()
