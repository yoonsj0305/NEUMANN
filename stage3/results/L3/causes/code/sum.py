import json,glob,random
def ld(k): return [json.load(open(f)) for f in sorted(glob.glob(f'out/{k}*.json'))]
def boot(d,B=4000):
    r=random.Random(1); z=sorted(sum(r.choice(d) for _ in d)/len(d) for _ in range(B)); return round(z[int(.025*B)],1),round(z[int(.975*B)-1],1)
BS=(20,10,3,1)
W=ld('W')
if W:
    import tarfile
    T=json.load(open('/home/claude/d3/stage3/results/L3/abs/truth.json')); R={}
    for w in W:
        g=w['group']; ev=json.load(open(f'runs/runs/eval_{g}.json')); 
        for e in ev:
            if (e['arm'],e['n']) in (('RESET',0),('ABS',80),('STITCH',80)): R[g,e['arm']]={'v':[''.join('U' if p is None else 'V' if p==T[g]['problems'][r['id']]['judged'] else 'W' for p in r['p']) for r in e['rows']],'a':[sum(r['a'][j] for r in e['rows']) for j in range(4)]}
        for a in ('PIECE','GEN1'): R[g,a]=w['arms'][f'{a}|80']
    G=[w['group'] for w in W]; f=lambda g,a,j,c='V':sum(v[j]==c for v in R[g,a]['v'])
    for a in ('RESET','PIECE','GEN1','ABS','STITCH'): print('W used',len(G),a,'solved',[sum(f(g,a,j) for g in G) for j in range(4)],'wrong',[sum(f(g,a,j,'W') for g in G) for j in range(4)],'work',[round(sum(R[g,a]['a'][j] for g in G)/sum(R[g,'RESET']['a'][j] for g in G),2) for j in range(4)])
    for a,b in (('PIECE','RESET'),('ABS','PIECE'),('ABS','GEN1'),('GEN1','RESET')):
        for j in (0,2): d=[(f(g,a,j)-f(g,b,j))/2 for g in G]; print('   ',a,'-',b,BS[j],'s',round(sum(d)/len(d),1),boot(d),'groups up',sum(x>0 for x in d))
    print('learn',{a:sum(w['learn'][a]['solved'] for w in W) for a in('RESET','PIECE')},'concepts piece',[len(w['arms']['PIECE|80']['concepts']) for w in W],'gen1',[len(w['arms']['GEN1|80']['concepts']) for w in W])
for k in 'HP':
    X=ld(k)
    if not X: continue
    N=len(X[0]['meta']); f=lambda x,a,j,l=None:sum(v[j]=='V' for v,m in zip(x['arms'][a]['v'],x['meta']) if l is None or m[1]==l)
    print('==',k,'groups',len(X),'problems',N*len(X))
    for a in ('RESET|0','SHADOW|80','PIECE|10','PIECE|40','PIECE|80','GEN1|10','GEN1|40','GEN1|80','ABS|10','ABS|40','ABS|80','STITCH|80','ORACLE|80'):
        print('  ',a,'solved 20/3/1 s',[sum(f(x,a,j) for x in X) for j in (0,2,3)],'by layer @20',[f"{sum(f(x,a,0,l) for x in X)}/{sum(m[1]==l for x in X for m in x['meta'])}" for l in (1,2,3)] if k=='H' else '','concepts',[len(x['arms'][a]['concepts']) for x in X])
    for a,b in (('ABS|80','RESET|0'),('ABS|80','GEN1|80'),('ABS|80','PIECE|80'),('PIECE|80','RESET|0'),('ABS|80','STITCH|80'),('ABS|80','SHADOW|80')):
        for j in (0,2): d=[(f(x,a,j)-f(x,b,j))/N*100 for x in X]; print('   ',a,'-',b,BS[j],'s',round(sum(d)/len(d),1),boot(d),'up',sum(y>0 for y in d))
    print('   learn solved',{a:sum(x['learn'][a]['solved'] for x in X) for a in('RESET','PIECE','ABS','STITCH')})
