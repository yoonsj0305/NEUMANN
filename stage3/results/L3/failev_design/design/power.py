"""Chance that all criteria of the draft contract pass, by true effect and by the spread between worlds (normal, ten worlds). python3 power.py"""
import json,random,statistics as st,os
D=os.path.dirname(os.path.abspath(__file__)); R=[json.load(open(f'{D}/out/ceil_H{g}.json'))['res'] for g in range(1,6)]; N=list(R[0])
print('spread between worlds in the four diagnoses, %p:',[round(st.stdev([(r[n]['v'].count('V')-r[N[0]]['v'].count('V'))/1.2 for r in R]),1) for n in N[1:]])
X=[json.load(open(f'{D}/out/pool_{s}.json')) for s in ('H1','H2','H3','H4','H5','L1','L2','L4','L5','L6')]; nx=lambda i:(i+1)%5+5*(i//5)
print('trials at most: F',sum(x['pool']*x['unsolved'] for x in X),'X',sum(x['pool']*X[nx(i)]['unsolved'] for i,x in enumerate(X)),'| missing hidden concepts',sum(not h['kept'] for x in X for h in x['hidden']),'of these in the candidate list',sum(not h['kept'] and h['in pool'] for x in X for h in x['hidden']))
random.seed(3)
def lo(d,B=400):
    m=sorted(sum(random.choices(d,k=len(d)))/len(d) for _ in range(B)); return m[int(.025*B)]
for sd in (3,4,5):
    out=[]
    for mu in (0,3,5,6,8,10):
        n=0
        for _ in range(500):
            g=lambda k:[random.gauss(mu,sd) for _ in range(k)]; d,x,s=g(10),g(10),g(5); l=d[5:]
            n+=sum(d)/10>=4 and sum(q>0 for q in d)>=8 and sum(l)>0 and sum(q>0 for q in l)>=4 and lo(d)>0 and lo(x)>0 and sum(q>0 for q in s)>=4 and lo(s)>0
        out.append((mu,n/500))
    print('spread',sd,'(true effect %p, chance to pass)',out)
