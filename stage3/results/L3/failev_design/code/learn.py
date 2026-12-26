"""FAILEV learner side (FAILEV_CONTRACT.md, sections 3-6). No answers, no evaluation problems.
  state  <P> <O> <w>        80 problems as ABS: solutions S, concepts B, list C, unsolved U
  retry  <P> <O> <w>        arm F: every unsolved problem with every candidate, one at a time
  other  <P> <O> <w>        arm X: unsolved problems of other worlds, same list, as many recovered ones as F
  success <P> <O> <w>       arms Q and P (worlds with learning problems left)
  longer <P> <O> <w>        reference: the unsolved problems with 16 times the budget
  form   <P> <O> <w>        all concept sets of the world, before any evaluation problem is opened
Work is counted in applications (r['a']) for every attempt, successful or not; 'cpu' is process time."""
import sys,os,json,time
from common import *
CMD,PD,OD,W=sys.argv[1:5]; N=int(os.environ.get('FAILEV_N','80')); T0=time.process_time()
WORLDS=os.environ.get('FAILEV_WORLDS','H1 H2 H3 H4 H5 L1 L2 L4 L5 L6').split()
prob=lambda w:json.load(open(f'{PD}/{w}.json'))['learn']
get=lambda k,w=W:json.load(open(f'{OD}/{k}_{w}.json'))
def put(k,x): x['cpu']=time.process_time()-T0; dump(x,f'{OD}/{k}_{W}.json'); print(CMD,W,'done',round(x['cpu'],1),flush=True)
def tries(o,langs,first=None):
    """the same problem once per candidate; the solution found with the least work (then fewest base operations, then spelling)"""
    best=first; a=0; hit=0
    for j,lg in langs:
        E.MEMO.clear(); r,s=E.attempt(o,lg,1.0); a+=r['a']
        if r['p'] is None: continue
        hit+=1; k=[r['a'],L.ops(s[0]),repr(s[0])]
        if best is None or k<best['key']: best={'id':o['id'],'key':k,'cand':j,'sol':pack(s),'p':r['p']}
    return best,a,hit
def with_each(B,C):
    known={L.PROBE.raw(c['body']) for c in B.c}
    return [(j,L.Lang(B.c+[con(c)])) for j,c in enumerate(C) if L.PROBE.raw(tup(c['body'])) not in known]
if CMD=='state':
    lg,S,w,U=L.Lang(),[],0,[]
    for i,o in enumerate(prob(W)[:N]):
        E.MEMO.clear(); r,s=E.attempt(o,lg,1.0); w+=r['a']
        if s: S.append(s)
        if r['p'] is None: U.append(o['id'])
        if i+1 in (10,20,40,80,N): lg=L.form([L.Solution(*s) for s in S])
    Z=[L.Solution(*s) for s in S]; C=pool(Z); assert select(Z,C).key==lg.key
    put('state',{'S':[pack(s) for s in S],'B':bare(lg.c),'C':bare(C),'U':U,'work':w})
elif CMD=='retry':
    st=get('state'); B=lang(st['B']); D={o['id']:o for o in prob(W)}; G=with_each(B,st['C']); R,w,n,hits=[],0,0,{}
    for u in st['U']:
        b,a,h=tries(D[u],G); w+=a; n+=len(G); hits[u]=h
        if b: R.append(b)
    put(os.environ.get('FAILEV_AS','retry'),{'R':R,'m':len(R),'U':len(st['U']),'attempts':n,'hits':hits,'work':w})
elif CMD=='other':
    st=get('state'); m=get('retry')['m']; B=lang(st['B']); G=with_each(B,st['C']); i=WORLDS.index(W); same=[x for x in WORLDS if x[0]==W[0]]; k=same.index(W)
    order=same[k+1:]+same[:k]+[x for x in WORLDS if x[0]!=W[0]]; Q=[]
    for x in order:
        D={o['id']:o for o in prob(x)}; Q+=[(x,D[u]) for u in get('state',x)['U']]
    R,w,n,seen,easy=[],0,0,0,0; nu=len(st['U'])
    for x,o in Q:
        if seen>=3*nu or (seen>=nu and len(R)>=m): break
        E.MEMO.clear(); r,_=E.attempt(o,B,1.0); w+=r['a']; n+=1
        if r['p'] is not None: easy+=1; continue
        seen+=1; b,a,h=tries(o,G); w+=a; n+=len(G)
        if b: b['world']=x; R.append(b)
    put('other',{'R':R[:m],'found':len(R),'m':m,'examined':seen,'solved by B':easy,'attempts':n,'work':w})
elif CMD=='success':
    st=get('state'); B=lang(st['B']); G=with_each(B,st['C']); nu=len(st['U']); Q,R,wq,wp,n,ex=[],[],0,0,0,0
    for o in prob(W)[N:]:
        if len(Q)>=nu: break
        E.MEMO.clear(); r,s=E.attempt(o,B,1.0); ex+=1; wq+=r['a']
        if s is None: continue
        q={'id':o['id'],'key':[r['a'],L.ops(s[0]),repr(s[0])],'cand':None,'sol':pack(s),'p':r['p']}; Q.append(q); b,a,h=tries(o,G,q); wp+=a; n+=len(G); R.append(b)
    put('success',{'Q':Q,'R':R,'examined':ex,'attempts':n,'work solve':wq,'work':wq+wp})
elif CMD=='longer':
    import resource; resource.setrlimit(resource.RLIMIT_AS,(5*2**30,5*2**30))
    st=get('state'); B=lang(st['B']); D={o['id']:o for o in prob(W)}; R,w,mem=[],0,0
    for u in st['U']:
        E.MEMO.clear(); r,s=E.attempt(D[u],B,16.0); w+=r['a']; mem+='unk' in r
        if s: R.append({'id':u,'sol':pack(s),'p':r['p']})
    put('longer',{'R':R,'memory':mem,'work':w})
elif CMD=='form':
    st=get('state'); S=[sol(p) for p in st['S']]; F=[sol(r['sol']) for r in get('retry')['R']]; X=[sol(r['sol']) for r in get('other')['R']]; m=len(F); C=[con(c) for c in st['C']]
    M={'S':S,'F':S+F,'X':S+X}
    if len(X)<m: M['F cut']=S+F[:len(X)]
    if os.path.exists(f'{OD}/success_{W}.json'):
        s=get('success'); M['Q']=S+[sol(r['sol']) for r in s['Q'][:m]]; M['P']=S+[sol(r['sol']) for r in s['R']]
    if os.path.exists(f'{OD}/longer_{W}.json'): M['longer']=S+[sol(r['sol']) for r in get('longer')['R']]
    out,t={},{}
    for a,z in M.items(): c=time.process_time(); out[a]=bare(L.form(z).c); t[a]=time.process_time()-c
    c=time.process_time(); out['F list']=bare(select(S+F,C).c); t['F list']=time.process_time()-c
    assert lang(out['S']).key==lang(st['B']).key
    put('form',{'libs':out,'added':{a:len(z)-len(S) for a,z in M.items()},'cpu each':t})
