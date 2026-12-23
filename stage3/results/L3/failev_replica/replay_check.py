"""Follow-up of recount.py: its replay knew first differences only and missed 2 of 206 kept re-solutions. Here differences up to the second order, as the engine allows. python3 replay_check.py <run dir>"""
import sys,json,os
d=sys.argv[1]; src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'recount.py')).read(); ns={}; exec('CAP=10**15\n'+src[src.index('def ev('):src.index('def replay(')],ns); ev=ns['ev']
H=['H1','H2','H3','H4','H5']; L=['L1','L2','L4','L5','L6']; nx=dict(zip(H+L,H[1:]+H[:1]+L[1:]+L[:1])); J=lambda f:json.load(open(f)); n=ok=same=right=0; order=[0,0,0]
for w in H+L:
    for s in (w,nx[w]):
        P={o['id']:o for o in J(f'{d}/eval/{s}_fit.json')['learn']}; T=J(f'{d}/eval/{s}_truth.json')['problems']
        for l in open(f'{d}/learn/{w}_resolve_{s}.jsonl'):
            r=json.loads(l)
            if not r['best']: continue
            n+=1; t=r['best']['solution']['term']; o=P[r['id']]; hit=None
            for k in range(3):
                c=[list(o['fit'])]
                for _ in range(k): c.append([b-a for a,b in zip(c[-1],c[-1][1:])])
                y=c[-1]; e=lambda i:{'x':o['offset']+k+i,'r1':y[i-1],'r2':y[i-2],'r3':y[i-3]}
                if min(y)<0 or not all(ev(t,e(i))==y[i] for i in range(3,len(y))): continue
                out=[]
                for _ in range(14):
                    v=ev(t,e(len(y)))
                    if v is None: break
                    y.append(v)
                    for q in reversed(range(k)): c[q].append(c[q][-1]+c[q+1][-1])
                    out.append(c[0][-1])
                hit=(k,out); break
            if hit: ok+=1; order[hit[0]]+=1; same+=hit[1]==r['best']['p']
            right+=r['best']['p']==T[r['id']]['judged']
print('kept re-solutions F and X',n,'give the 16 shown terms',ok,'next 14 equal to the stored prediction',same,'right',right,'by order of differences',order)
