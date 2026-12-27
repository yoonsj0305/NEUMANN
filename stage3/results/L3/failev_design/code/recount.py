"""FAILEV: recount written apart from judge.py (no shared code, numpy resampling, own reading of the raw files).   python3 recount.py <P> <O> <answers>"""
import sys,json,glob,os,hashlib
import numpy as np
P,O,A=sys.argv[1:4]; names=sorted(os.path.basename(f)[5:-5] for f in glob.glob(O+'/eval_*.json')); rd=lambda p:json.load(open(p))
tab={}
for w in names:
    key=rd(f'{A}/{w}.json'); ids=[o['id'] for o in rd(f'{P}/{w}.json')['eval']]
    for arm,rows in rd(f'{O}/eval_{w}.json')['pred'].items():
        assert [r[0] for r in rows]==ids; tab[w,arm]=np.array([1 if r[1]==key[r[0]] else 0 if r[1] is None else -1 for r in rows])
rate=lambda w,a:100*np.mean(tab[w,a]==1); L=[w for w in names if (w,'Q') in tab]
def show(name,x,y,ws):
    d=np.array([rate(w,x(w))-rate(w,y) for w in ws]); r=np.random.default_rng(20261223); b=np.sort(d[r.integers(0,len(d),(20000,len(d)))].mean(1)); lo,hi=np.percentile(b,[2.5,97.5]); print(f'{name:10s} mean {d.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] positive {(d>0).sum()}/{len(d)}',dict(zip(ws,d.round(1).tolist()))); return d.mean(),lo,(d>0).sum()
f=lambda w:'F'; cut=lambda w:'F cut' if (w,'F cut') in tab else 'F'
a=show('F-S',f,'S',names); al=show('F-S on L',f,'S',L); b=show('F-X',cut,'X',names); c=show('F-Q',f,'Q',L); d=show('F-P',f,'P',L)
print('K1',a[0]>=4 and a[1]>0 and a[2]>=.8*len(names) and al[0]>0 and al[2]>=4,'K2',b[1]>0,'K3',min(c[1],d[1])>0 and min(c[2],d[2])>=4)
for arm in dict.fromkeys(k[1] for k in tab): ws=[w for w in names if (w,arm) in tab]; print(f'{arm:8s} right',{w:int((tab[w,arm]==1).sum()) for w in ws},'sum',sum(int((tab[w,arm]==1).sum()) for w in ws),'wrong',sum(int((tab[w,arm]==-1).sum()) for w in ws))
# recovered solutions: value of the term on its observations, own evaluator, against the shown terms or their differences
OP={'inc':lambda a:a+1,'dec':lambda a:max(a-1,0),'dbl':lambda a:2*a,'half':lambda a:a//2,'sq':lambda a:a*a,'add':lambda a,b:a+b,'sub':lambda a,b:max(a-b,0),'mul':lambda a,b:a*b,'div':lambda a,b:a//b,'mod':lambda a,b:a%b,'max':max,'min':min}
ev=lambda t,e:e[t] if isinstance(t,str) else OP[t[0]](*[ev(q,e) for q in t[1:]])
for kind,fld in (('retry','R'),('other','R'),('success','Q'),('success','R')):
    tot=fit=right=0
    for w in names:
        if not os.path.exists(f'{O}/{kind}_{w}.json'): continue
        for r in rd(f'{O}/{kind}_{w}.json')[fld]:
            src=r.get('world',w); o={q['id']:q for q in rd(f'{P}/{src}.json')['learn']}[r['id']]; t,e=r['sol']; n=len(e['x']); v=[ev(t,{k:int(e[k][i]) for k in e}) for i in range(n)]; y=o['fit']; good=False
            for _ in range(3): good|=v==y[-n:]; y=[q-p for p,q in zip(y,y[1:])]
            tot+=1; fit+=good; right+=r['p']==rd(f'{A}/{src}.json')[r['id']]
    print(f'{kind} {fld}: solutions {tot}, reproduce the shown terms {fit}, continuation right {right}')
