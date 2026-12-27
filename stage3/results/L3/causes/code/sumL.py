import json,glob,random
X=[json.load(open(f)) for f in sorted(glob.glob('out/L*.json'))]; N=len(X[0]['meta'])
f=lambda x,a,j,top=None:sum(v[j]=='V' for v,m in zip(x['arms'][a]['v'],x['meta']) if top is None or (m[1]>=2)==top)
print('worlds',[x['g'] for x in X],'problems',N*len(X),'upper-layer problems',sum(m[1]>=2 for x in X for m in x['meta']))
for a in X[0]['arms']: print(f"{a:12s} solved 20/3/1 s",[sum(f(x,a,j) for x in X) for j in (0,2,3)],'upper layers @20',sum(f(x,a,0,True) for x in X),'wrong@20',sum(v[0]=='W' for x in X for v in x['arms'][a]['v']),'work@20 vs RESET',round(sum(x['arms'][a]['a'][0] for x in X)/sum(x['arms']['RESET|0']['a'][0] for x in X),2),'concepts',[x['arms'][a]['nc'] for x in X])
def boot(d):
    r=random.Random(1); z=sorted(sum(r.choice(d) for _ in d)/len(d) for _ in range(4000)); return round(z[100],1),round(z[3899],1)
for n in (80,160,320):
    for a,b in ((f'ABS|{n}',f'GEN1|{n}'),(f'ABS|{n}',f'STITCH|{n}')):
        for j in (0,2): d=[(f(x,a,j)-f(x,b,j))/N*100 for x in X]; print(a,'-',b,(20,10,3,1)[j],'s',round(sum(d)/len(d),1),boot(d),'up',sum(y>0 for y in d),'of',len(d))
for j in (0,2):
    d=[(f(x,'ORACLE|0',j)-f(x,'ORACLE1|0',j))/N*100 for x in X]; print('ORACLE - layer 1 only',(20,10,3,1)[j],round(sum(d)/len(d),1),boot(d))
print('learning solved by n (20,40,80,160,320)',{a:[sum(x[f'learn {a}'][i] for x in X) for i in range(5)] for a in ('RESET','ABS','STITCH')})
print('cpu per world',[x['cpu'] for x in X]); print({k:round(sum(x['cost'].get(k,0) for x in X)/len(X),1) for k in X[0]['cost']})
