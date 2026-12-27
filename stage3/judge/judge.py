"""Splits the decision to answer into functions and measures each on recorded answers (PLAN.md). python3 judge.py > judge.txt   needs the raw archives unpacked in /tmp/raw/{nf1,ns0}"""
import sys,math,json,glob,tarfile,gzip,ast,time,collections,random,re
sys.path[:0]=['../results/L3/nf1','../recount','..']; import laws as RL
src=open('../results/L3/nf1/verdict.py').read(); G={'math':math}; exec('def code'+src.split('def code',1)[1].split('def rule',1)[0],G); evidence,code=G['evidence'],G['code']
from ns_score import parse
UN=['inc','dec','dbl','half','sq']; BI=['add','sub','mul','div','mod','max','min']; CAP=10**15
def op(o,a,b=0,cap=CAP):
    if o=='inc': v=a+1
    elif o=='dec': v=max(a-1,0)
    elif o=='dbl': v=2*a
    elif o=='half': v=a//2
    elif o=='sq': v=a*a
    elif o=='add': v=a+b
    elif o=='sub': v=a-b if a>b else 0
    elif o=='mul': v=a*b
    elif o in('div','mod'):
        if not b: return None
        v=a//b if o=='div' else a%b
    elif o=='max': v=max(a,b)
    else: v=min(a,b)
    return v if v<=cap else None
def side(o,a,b): return (a>b)-(a<b) if o in('max','min') else a<b if o in('sub','div','mod') else a==0 if o=='dec' else None
nops=lambda t:0 if isinstance(t,(str,int)) else 1+sum(nops(c) for c in t[1:]); nl=lambda t:1 if isinstance(t,(str,int)) else sum(nl(c) for c in t[1:])
# ---------------- sequences: a term over x r1 r2 r3 on the values or on their first (second) differences
def ev(t,e,tr=None,path=()):
    if isinstance(t,str): return e[t] if t in e else int(t)
    if isinstance(t,int): return t
    a=ev(t[1],e,tr,path+(1,))
    if a is None: return None
    b=0
    if len(t)>2:
        b=ev(t[2],e,tr,path+(2,))
        if b is None: return None
    if tr is not None:
        s=side(t[0],a,b)
        if s is not None: tr.add((path,s))
    return op(t[0],a,b)
def rows(v,layer,off):
    h=[list(v[:16])]
    for k in range(layer): h.append([0]*(k+1)+[h[k][i]-h[k][i-1] for i in range(k+1,16)])
    return h
def fits(t,layer,off,v,h=None,tr=None):
    h=h or rows(v,layer,off); g=h[layer]
    for i in range(3+layer,16):
        if ev(t,{'x':off+i,'r1':g[i-1],'r2':g[i-2],'r3':g[i-3]},tr)!=g[i]: return False
    return True
def predict(t,layer,off,v,n=30,tr=None):
    h=rows(v,layer,off)
    for i in range(16,n):
        w=ev(t,{'x':off+i,'r1':h[layer][i-1],'r2':h[layer][i-2],'r3':h[layer][i-3]},tr)
        if w is None: return None
        h[layer].append(w)
        for k in range(layer-1,-1,-1): h[k].append(h[k][i-1]+h[k+1][i])
    return h[0][16:]
def near(t,leaves):
    """all terms one edit away and not longer"""
    if isinstance(t,(str,int)): return [l for l in leaves if l!=t]
    o=list(leaves)+[c for c in t[1:]]
    if len(t)==2: o+=[(q,t[1]) for q in UN if q!=t[0]]
    else:
        o+=[(q,t[1],t[2]) for q in BI if q!=t[0]]+[(q,t[2],t[1]) for q in('sub','div','mod')]
        for q in UN: o+=[(q,t[1]),(q,t[2])]
    for k in range(1,len(t)): o+=[t[:k]+(z,)+t[k+1:] for z in near(t[k],leaves)]
    return o
def seqcase(v,off,layer,t):
    """V, N, B of one answer; CPU of N"""
    t0=time.process_time(); h=rows(v,layer,off); p=predict(t,layer,off,v); a,b=set(),set(); fits(t,layer,off,v,h,a); predict(t,layer,off,v,30,b)
    V=evidence(v)-(nops(t)+layer)*3.585-nl(t)*2; N=0; seen=0; size=nops(t)
    for z in set(near(t,['x','r1','r2','r3'])):
        if nops(z)>size: continue
        seen+=1
        if fits(z,layer,off,v,h) and predict(z,layer,off,v)!=p: N+=1
    return dict(V=V,N=N,B=bool(b-a),p=p,cpu=time.process_time()-t0,seen=seen)
def K(p,truth): return next((i+1 for i,(a,b) in enumerate(zip(p or [None]*len(truth),truth)) if a!=b),None)
def runfile(P,f):
    o=[]
    for l in open(f):
        g,i,_,t,size,goals,steps,layer,term=l.split()
        if term=='-': continue
        q=P[i]; c=seqcase(q['v'][:16],q['off'],int(layer),parse(term)); c.update(id=i,dom=q['g'],ok=c['p']==q['v'][16:30],K=K(c['p'],q['v'][16:30])); o.append(c)
    return o
def truth(fn):
    P={}
    for l in open(fn).read().split('\n')[1:]:
        if l: a=l.split(); P[a[1]]={'g':a[0],'off':int(a[2]),'v':list(map(int,a[6:]))}
    return P
DIFF=[]
def absE():
    A='../results/L3/abs/'; tf=tarfile.open(A+'runs.tar.gz'); FT=json.load(gzip.open(A+'fit.json.gz')); T=json.load(gzip.open(A+'truth.json.gz')); o=[]; TR={}
    for w in('E1','E2','E3','E4','E5'):
        P={q['id']:q for k in FT[w] if isinstance(FT[w][k],list) for q in FT[w][k]}
        for i in T[w]['problems']: TR[i]=T[w]['problems'][i]['judged']
        for r in json.load(tf.extractfile(f'runs/eval_{w}.json'))[0]['rows']:
            if r['p'][0] is None: continue                    # budgets are written from the largest (20 s) down; the kept text is the first one's law
            s=r['s']; d=0
            while s.startswith('R[r1 + '): s=s[7:-1]; d+=1
            q=P[r['id']]; c=seqcase(q['fit'],q['offset'],d,ast.literal_eval(s[2:-1])); j=TR[r['id']]
            if c['p']!=r['p'][0]: DIFF.append((r['id'],r['s'],c['p'],r['p'][0])); c['p']=r['p'][0]
            c.update(id=r['id'],dom=w,ok=c['p']==j,K=K(c['p'],j)); o.append(c)
    return o,TR
# ---------------- lists: the laws of mid1, read by the recount's interpreter
def lnull(E):
    vb=lambda a:2*math.log2(1+a)+1; raw=point=0
    for x,y in E:
        L=2*math.log2(1+len(y))+1; raw+=L+sum(vb(a) for a in y); point+=L+sum(min(1+vb(a),1+math.log2(max(1,len(set(x)))) if a in x else 1e9) for a in y)
    return min(raw,point)
def lbits(f):
    o=l=0
    def q(e):
        nonlocal o
        while e and e[0]!='xs': o+=1+(1 if e[2] else 0); e=e[1]
    for p in f:
        o+=1
        if p[0] in 'QKM': q(p[1])
    for e in RL.parts(f):
        for s in RL.subs(e):
            if s[0] in('o','s','F','L'): o+=1
            if s[0] in('F','L'): q(s[1])
            if s[0] in 'xuc': l+=1
    return o*3.585+l*2
class Rec:
    """RL.op with the branches written down"""
    def __init__(s): s.on=None; s.old=RL.op
    def __enter__(s):
        def f(o,a,b=0):
            if s.on is not None and a>=0 and b>=0:
                z=side(o,a,b)
                if z is not None: s.on.add((o,z))
            return s.old(o,a,b)
        RL.op=f; return s
    def __exit__(s,*a): RL.op=s.old
def lnear(e):
    k=e[0]; L=[('x',),('c',0),('c',1),('c',2)]
    if k=='c': return [('c',c) for c in range(10) if c!=e[1]]+[('x',)]
    if k in 'xu': return [('c',c) for c in range(10)]
    if k in 'FL': return [('L' if k=='F' else 'F',e[1],e[2])]+[(k,e[1],z) for z in lnear(e[2])]
    if k=='s': return [('s',1-e[1],e[2])]+[('s',e[1],z) for z in lnear(e[2])]
    o,a,b=e[1:]; r=[a]+([b] if b else [])+[('o',q,a,b) for q in(BI if b else UN) if q!=o]
    if b and o in('sub','div','mod'): r.append(('o',o,b,a))
    r+=[('o',o,z,b) for z in lnear(a)]+([('o',o,a,z) for z in lnear(b)] if b else []); return r
def fnear(f):
    for i,p in enumerate(f):
        sl=[] if p[0]=='Q' else [1] if p[0]=='S' else [2,3] if p[0]=='K' else [1,2] if p[0]=='A' else [2]
        for j in sl:
            if p[0]=='M':
                for m,e in enumerate(p[2]):
                    for z in lnear(e): yield f[:i]+[p[:2]+(p[2][:m]+[z]+p[2][m+1:],)]+f[i+1:]
            else:
                for z in lnear(p[j]): yield f[:i]+[p[:j]+(z,)+p[j+1:]]+f[i+1:]
def rf(f,x):
    try: return RL.run(f,x)
    except Exception: return None
def lists():
    D={}
    for l in open('../mid1/d0.txt'):
        z=l.split()
        if z[0][0]=='c': cur=D.setdefault(z[0],[]); continue
        z=list(map(int,z)); n=z[0]; cur.append((z[1:1+n],z[2+n:]))
    o=[]; seen=set()
    for fn in sorted(glob.glob('../mid1/run1/*.jsonl')):
        for l in open(fn):
            r=json.loads(l)
            if not r['law'] or 'eq(' in r['law'] or 'gt(' in r['law'] or (r['id'],r['law']) in seen: continue
            seen.add((r['id'],r['law'])); f=RL.P(r['law']).frame(); E=D[r['id']]; t0=time.process_time()
            if any(rf(f,x)!=y for x,y in E[:16]): continue
            p=[rf(f,x) for x,_ in E[16:]]
            with Rec() as R: 
                R.on=a=set(); [rf(f,x) for x,_ in E[:16]]; R.on=b=set(); [rf(f,x) for x,_ in E[16:]]
            me=lbits(f); N=0
            for z in fnear(f):
                if lbits(z)<=me+.01 and all(rf(z,x)==y for x,y in E[:16]) and [rf(z,x) for x,_ in E[16:]]!=p: N+=1
            o.append(dict(id=r['id'],arm=r['arm'],V=lnull(E[:16])-me,N=N,B=bool(b-a),ok=p==[y for _,y in E[16:]],K=K(p,[y for _,y in E[16:]]),cpu=time.process_time()-t0,v=r['v']))
    return o
def auc(R,f):
    a=[f(r) for r in R if r['ok']]; b=[f(r) for r in R if not r['ok']]
    return sum((x>y)+.5*(x==y) for x in a for y in b)/max(1,len(a)*len(b))
RULE=dict(R0=lambda r:True,R1=lambda r:r['V']>=-10,R2=lambda r:r['V']>=0,P=lambda r:r['V']>=0 and not r['N'] and not r['B'])
def report(nm,R,n):
    w=[r for r in R if not r['ok']]; g=[r for r in R if r['ok']]; print(f'\n== {nm}: problems {n}, answers with a law {len(R)}, right {len(g)}, wrong {len(w)}')
    if not w: return
    print('  separates right from wrong (1 = perfectly, .5 = not): V %.2f  N %.2f  B %.2f'%(auc(R,lambda r:r['V']),auc(R,lambda r:-min(r['N'],1)),auc(R,lambda r:-r['B'])))
    for lo,hi in((-1e9,-10),(-10,0),(0,20),(20,50),(50,1e9)):
        q=[r for r in R if lo<=r['V']<hi]; c=lambda f:'%d/%d'%(sum(r['ok'] for r in q if f(r)),sum(not r['ok'] for r in q if f(r)))
        print(f'  V in [{lo:g},{hi:g}): right/wrong {c(lambda r:1):9s} | clean {c(lambda r:not r["N"] and not r["B"]):9s} | a neighbour fits {c(lambda r:r["N"]):9s} | leaves the tested range {c(lambda r:r["B"])}')
    b=RULE['R1']
    for k,f in RULE.items():
        print(f'  {k:3s} right {sum(f(r) for r in g):4d} wrong {sum(f(r) for r in w):4d} silent {n-sum(f(r) for r in R):4d} | against R1: right lost {sum(b(r) and not f(r) for r in g)} new right {sum(f(r) and not b(r) for r in g)} new wrong {sum(f(r) and not b(r) for r in w)} wrong stopped {sum(b(r) and not f(r) for r in w)}')
    print('  wrong answers shown false by the first k new observations:',{k:'%d%%'%round(100*sum(r['K'] is not None and r['K']<=k for r in w)/len(w)) for k in(1,2,4,8)},'| CPU of the inner checks per answer %.4f s'%(sum(r['cpu'] for r in R)/len(R)))
if __name__=='__main__':
    random.seed(1); d='/tmp/raw/'; out={}
    P=truth(d+'nf1/ext.txt'); 
    for a in('S','N0'): R=runfile(P,d+f'nf1/ext_{a}.txt'); out['ext '+a]=R; report(f'external sequences, NF-1 {a}',R,len(P))
    R,TR=absE(); out['abs']=R; print('laws whose rerun differs from the record',len(DIFF),DIFF[:3]); report('external sequences, ABS RESET',R,750)
    P=truth(d+'ns0/ext_shown.txt'); [P[i].__setitem__('v',P[i]['v'][:16]+TR[i]) for i in P if i in TR]; P={i:q for i,q in P.items() if i in TR}
    import os
    open('/tmp/raw/ns0/n.txt','w').writelines(l for l in open(d+'ns0/extN.txt') if l.split()[1] in P); R=runfile(P,'/tmp/raw/ns0/n.txt'); out['ns0']=R; report('external sequences, NS-0 N',R,len(P))
    P=truth(d+'nf1/sealed.txt'); R=runfile(P,d+'nf1/S.txt'); out['made']=R; report('made sequences, NF-1 sealed S',R,len(P))
    R=lists(); out['lists']=R; report('lists, every different recorded law of mid1',R,len(R)); print('  the wrong ones',[(r['id'],r['arm'],round(r['V']),r['N'],r['B'],r['K'],r['v']) for r in R if not r['ok']])
    json.dump({k:[{x:y for x,y in r.items() if x!='p'} for r in v] for k,v in out.items()},open('judge.json','w'))
