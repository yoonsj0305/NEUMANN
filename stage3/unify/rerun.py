"""Rewrites recorded laws into the one state (one.py), runs them, and compares with what was recorded. python3 rerun.py > rerun.txt"""
import json,tarfile,gzip,re,ast,collections,glob,lzma,sys; from one import *; sys.path.insert(0,'../recount'); import laws as RL
A='../results/L3/abs/'; tf=tarfile.open(A+'runs.tar.gz'); FT=json.load(gzip.open(A+'fit.json.gz')); need=collections.defaultdict(collections.Counter); big=collections.Counter(); tot=collections.Counter()
def note(dom,st,extra=()):
    for f in feats(st)|set(extra): need[dom][f]+=1
    tot[dom]+=1
# ---- sequences: T[term], R[r1 + ...] nested; a kept concept is a law with holes
def tupl(b): return b if isinstance(b,(str,int)) else (b[0],)+tuple(tupl(x) for x in b[1:])
def expand(t,L):
    if isinstance(t,str): return L[t]['b'] if t in L else t
    if isinstance(t,int): return t
    a=[expand(x,L) for x in t[1:]]
    if t[0] in L:
        def s(z): return a[int(z[1:])] if isinstance(z,str) and z[0]=='#' else z if isinstance(z,(str,int)) else (z[0],)+tuple(s(q) for q in z[1:])
        return s(L[t[0]]['b'])
    return (t[0],)+tuple(a)
def seq(s,fit,off,L,n=30):
    d=0
    while s.startswith('R[r1 + '): s=s[7:-1]; d+=1
    t=expand(ast.literal_eval(s[2:-1]),L); st=State(); st.rows['n']=list(range(off,off+n)); v=list(fit); names=['y']+[f'step{i+1}' for i in range(d)]; k=3+d
    for i,c in enumerate(names):
        own=lambda j:('v',c,j); start=v[:k] if i==0 else v[:k]                        # the first rows are observations; differences of observations below
        if i<d: law=('o','add',own(1),('v',names[i+1],0))
        else: law=term(t,dict(x=('x',),r1=own(1),r2=own(2),r3=own(3)))
        st.col['n',c]=(start,law); v=[0]+[v[j]-v[j-1] for j in range(1,len(v))]
    return st
def do_seq(worlds,arm,n,lib):
    ok=bad=0; miss=[]
    for w in worlds:
        ev=json.load(tf.extractfile(f'runs/eval_{w}.json')); a=[z for z in ev if z['arm']==arm and z['n']==n][0]; P={q['id']:q for k in FT[w] if isinstance(FT[w][k],list) for q in FT[w][k]}; L={}
        if lib:
            for c in json.load(tf.extractfile(f'runs/learn_{w}.json'))[arm]['snapshots'][str(n)]['concepts']: L[c['name']]=dict(b=tupl(c['body']))
        for r in a['rows']:
            if not r['s'] or not r['p'][0]: continue
            q=P[r['id']]
            try: st=seq(r['s'],q['fit'],q['offset'],L); y=st.column('n','y')
            except Exception as g: bad+=1; miss.append((r['id'],repr(g)[:60])); continue
            good=y[16:]==r['p'][0]; ok+=good; bad+=not good
            if not good: miss.append((r['id'],r['s'][:80],y[14:19],r['p'][0][:3]))
            if good and not lib: note('sequences',st,['a law about steps of a column'] if r['s'][0]=='R' else [])
            if good and lib and re.search(r"'c\d",r['s']): big['law calls a kept concept, runs in the state']+=1
    return ok,bad,miss[:4]
E5=[f'E{i}' for i in range(1,6)]; W=[f'W{i}' for i in range(1,11)]
print('sequences, no concepts, 750 external + 1500 made: same / different',do_seq(E5,'RESET',0,0),do_seq(W,'RESET',0,0)); print('sequences, laws with kept concepts (n=80)',do_seq(E5,'ABS',80,1),do_seq(W,'ABS',80,1),dict(big))
# ---- lists: laws printed by mid1
class T:
    def __init__(s,x): s.x=x; s.st=State(); s.k=0
    def table(s,q,n=None):
        t='answer%d'%n if q is None else repr(q)
        if t not in s.st.rows: s.st.rows[t]=[None]*n if q is None else RL.lst(q,s.x); s.st.col[t,'x']=((),('x',))
        return t
    def ex(s,e,t,me=None):
        k=e[0]
        if k=='x': return ('x',)
        if k=='u': return ('v',me,1)
        if k=='c': return ('c',e[1])
        if k=='o': return ('o',e[1],s.ex(e[2],t,me),s.ex(e[3],t,me) if e[3] else None)
        if k=='s': return ('v',s.put(t,e[2],('v',e[1])),0)
        t2=s.table(e[1]); return (k,t2,s.put(t2,e[2],()))
    def put(s,t,e,start):
        if e[0]=='s': return s.put(t,e[2],('v',e[1]))
        n=RL.skel(e)+repr(e)+repr(start)
        if (t,n) not in s.st.col: s.st.col[t,n]=(start,None); s.st.col[t,n]=(start,s.ex(e,t,n))
        return n
    def val(s,t,e): return s.st.column(t,s.put(t,e,()))
def play(f,x):
    s=T(x); o=[]; ex=set()
    for p in f:
        if p[0]=='Q': t=s.table(p[1]); o+=s.st.rows[t]
        elif p[0]=='S': o+=s.val(s.table(None,1),p[1])
        elif p[0]=='K': t=s.table(p[1]); o+=[a for a,b in zip(s.val(t,p[2]),s.val(t,p[3])) if b]; ex.add('the answer keeps some rows')
        elif p[0]=='M': t=s.table(p[1]); o+=[v for z in zip(*[s.val(t,e) for e in p[2]]) for v in z]
        else: n=s.val(s.table(None,1),p[1])[0]; o+=s.val(s.table(None,n),p[2]) if n else []; ex.add('rows made to a computed number')
        if p[0]!='S' and p[0]!='A' and p[1]!=('xs',): ex.add('the rows in another order')
    if len(f)>1: ex.add('the answer in several pieces')
    return o,s.st,ex
D={}; cur=None
for l in open('../mid1/d0.txt'):
    z=l.split()
    if z[0][0]=='c': cur=D.setdefault(z[0],[]); continue
    z=list(map(int,z)); n=z[0]; cur.append((z[1:1+n],z[2+n:]))
ok=bad=0; seen=set()
for f in sorted(glob.glob('../mid1/run1/*.jsonl')):
    for l in open(f):
        r=json.loads(l)
        if not r['law'] or 'eq(' in r['law'] or 'gt(' in r['law']: continue
        F=RL.P(r['law']).frame(); g=True; fe=set(); st=None
        for x,y in D[r['id']]:
            try: o,s,e=play(F,x)
            except Exception as q: o=None; e=set(); s=State()
            g&=(o==y); fe|=feats(s)|e
        if r['v']==1: ok+=g; bad+=not g
        if r['v']==1 and r['arm']=='X' and g:
            for q in fe: need['lists'][q]+=1
            tot['lists']+=1
print('lists, every right law of mid1 without a person\'s comparisons: same / different',ok,bad)
# ---- hidden states: the true law of each phenomenon, states never shown to a learner
ok=bad=0
for p in json.load(lzma.open('../neural/form1/dev/dev_v2.json.xz')):
    if not p['g'] : continue
    w=p['law']; same=0
    for y,S in zip(p['traj'],p.get('states') or [[0]*60]*80):
        st=State(); st.rows['n']=list(range(len(y))); st.col['n','state']=(S[:1],('t',w['tab'],('v','state',1),('o','mod',('v','y',1),('c',w['m']))))
        st.col['n','y']=(y[:3],term(tupl(p['g']),dict(x=('x',),s=('v','state',0),p=('v','state',1),r1=('v','y',1),r2=('v','y',2)))); same+=st.column('n','y')==y
    ok+=same==80; bad+=same!=80; note('hidden states',st)
print('hidden-state phenomena whose 80 runs all come back / not',ok,bad)
print('what the one state must offer (laws using it / laws)'); fs=sorted({f for d in need.values() for f in d},key=lambda f:-sum(f in d for d in need.values()))
for f in fs: print(f'  {f:42s}',' | '.join(f"{d} {need[d][f]}/{tot[d]}" for d in('sequences','lists','hidden states')))
