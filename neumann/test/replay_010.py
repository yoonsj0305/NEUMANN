"""Independent case replay. Shards write one JSON line per case, resumable."""
import json,sys,time,resource,os
from life import lab_,others,Neumann,spoken
if __name__=='__main__':
    mode,sec,shard,parts,out=sys.argv[1:]
    src=others.load('sealed')
    ref=json.load(open('run/w09/sealed_L_sleep__20.json'))['R']
    assert [z['id'] for z in src]==[z['id'] for z in ref]
    done={json.loads(x)['id'] for x in open(out)} if os.path.exists(out) else set()
    n=Neumann('lived' if mode=='warm' else '',0)
    for p in src[int(shard)::int(parts)]:
        if p['id'] in done: continue
        start=time.process_time()
        try:
            A,U=n.explore(lab_(p,.01),p['U'][0],[f'u{i+1}' for i in range(p['d'])],
                          sec=float(sec),frm=p['id'],keep=False)
            if not A: raise ValueError('no usable observation')
            r=dict(e=spoken(A),law=all(a.law for a in A.values()),asked=len(U))
            r['off']=others.right(p,r['e'])
        except Exception as ex: r=dict(error=repr(ex),off=9,law=False)
        with open(out,'a') as f:
            print(json.dumps(dict(id=p['id'],cpu=time.process_time()-start,rss=resource.getrusage(0).ru_maxrss,**r)),file=f)
