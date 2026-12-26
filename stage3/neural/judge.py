"""the frozen verdict of PROTO1.md, section 4. python3 judge.py <truth dir> <runs> <pure runs> <base training cpu> <pure training cpu>"""
import sys,json,random
t,d,dp,base,ptr=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),float(sys.argv[5]); W=[f'T{i}' for i in range(1,11)]; J=lambda f:json.load(open(f)); R={w:J(f'{d}/{w}.json') for w in W}; T={w:J(f'{t}/{w}_truth.json')['problems'] for w in W}
for w in W: R[w]['arms']['pure']=J(f'{dp}/{w}.json')['arms']['pure']
arms=list(R[W[0]]['arms']); ok={s:[100*sum(r['p'] is not None and r['p']==T[w][r['id']]['judged'] for r in R[w]['arms'][s]['eval'])/len(R[w]['arms'][s]['eval']) for w in W] for s in arms}; right={s:sum(sum(r['p'] is not None and r['p']==T[w][r['id']]['judged'] for r in R[w]['arms'][s]['eval']) for w in W) for s in arms}; bad={s:sum(r['p'] is not None and r['p']!=T[w][r['id']]['judged'] for w in W for r in R[w]['arms'][s]['eval']) for s in arms}
su=lambda s,k:sum(R[w]['arms'][s].get(k,0) for w in W); use={s:su(s,'eval cpu') for s in arms}; start=sum(R[w]['start cpu'] for w in W)
tot={s:(0 if s=='pure' else start)+su(s,'grow cpu')+su(s,'tune cpu')+use[s]+(base if s.split(':')[1:2] in(['net'],['tuned']) else 0)+(ptr if s=='pure' else 0) for s in arms}
def cmp(a,b):
    v=[x-y for x,y in zip(ok[a],ok[b])]; r=random.Random('PROTO1'); m=sorted(sum(r.choices(v,k=10))/10 for _ in range(10000)); lo,hi=m[250],m[9749]; up=sum(x>0 for x in v); return {'against':b,'mean %p':round(sum(v)/10,2),'95%':[round(lo,2),round(hi,2)],'worlds up':up,'yes':lo>0 and up>=7}
N='grown:tuned:100'; pick=lambda pre,cost:min((s for s in arms if s.startswith(pre) and cost[s]>=cost[N]),key=lambda s:cost[s],default=max((s for s in arms if s.startswith(pre)),key=lambda s:cost[s]))
out={'table':{s:{'right':right[s],'wrong':bad[s],'use cpu':round(use[s],1),'total cpu':round(tot[s],1),'concepts':sum(len(R[w]['arms'][s]['library']) for w in W)} for s in arms},
 'P1 equal total, training included':cmp(N,pick('grown:none',tot)),'P2 equal use, training excluded':cmp(N,pick('grown:none',use)),'P3 frozen engine, equal total':cmp(N,pick('own:engine',tot)),'P4 pure network':cmp(N,'pure'),'P5a engine -> net':cmp(N,'grown:net:100'),'P5b net -> library':cmp('grown:net:100','own:net:100'),'record: Stitch library':cmp(N,'stitch:none:300')}
b=out['P1 equal total, training included']['against']; out['P1 budget covered']=tot[b]>=tot[N]
def depth(t): return 0 if isinstance(t,str) else 1+sum(depth(c) for c in t[1:])
D={}
for w in W:
    for s in (N,'grown:none:100','grown:none:700','own:engine:1','pure'):
        for r in R[w]['arms'][s]['eval']: k=min(9,depth(T[w][r['id']]['term'])); q=D.setdefault(k,{}).setdefault(s,[0,0]); q[1]+=1; q[0]+=r['p'] is not None and r['p']==T[w][r['id']]['judged']
out['by operations in the hidden law (9 = 9 or more)']={k:D[k] for k in sorted(D)}
json.dump(out,open(f'{d}/verdict.json','w'),indent=1)
for a,x in out.items(): print(a,'\n   '+'\n   '.join(f'{i} {j}' for i,j in x.items()) if a in('table','by operations in the hidden law (9 = 9 or more)') else x)
