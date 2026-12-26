"""The two-way loop of the prototype. Reads shown terms only. The engine is the frozen one (its copy with wider concept numbers); nothing in it is changed.
 net -> engine   parts written from the observations of all problems, solved or not, ranked by how much more likely they are here than on self-made problems
 engine -> net   a part becomes a concept only if the engine, given it, newly fits >= NEW unanswered problems and answers more of the learning problems in all; the concepts it keeps become words
                 of the net and building blocks of the self-made problems it learns from next"""
import sys,os,json,time
S3=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path[:0]=[S3,S3+'/results/L3/failev']
import fe_run as F, abs_lang as L
from write import *
raw=lambda b:L.PROBE.raw(b); NEW=2
def post(t):
    if isinstance(t,str): return [12+LV.index(t)] if t in LV else [16+HL.index(t)]
    return [x for c in t[1:] for x in post(c)]+[OPN.index(t[0])]
def lib_tokens(B): return [(c['arity'],post(c['body'])) for c in B]
class Net:
    """weights plus what has been spent on them"""
    def __init__(s,f): m=pickle.load(open(f,'rb')); s.p=m['p']; s.cpu=0.0
    def study(s,B,cpu,seed):
        if cpu<=0: return
        set_lib(lib_tokens(B)); s.p,c,_,_=train(s.p,cpu,seed,0,2,6,7,lr=6e-4); s.cpu+=c
def written(net,P,B,W,K,known,contrast=True,seed=5):
    """the K parts the net sees most evidence for over the problems P, as concept bodies in base operations"""
    set_lib(lib_tokens(B)); lang=L.Lang(B); lib=lang.c; own=[];R=[]
    for i,o in enumerate(P):
        for r in rows_of(o): own.append(i); R.append(r)
    R=np.array(R); C={}; seen={}
    for i,b in zip(own,beam(net.p,R,7,W,lib)):
        for s,t in b[:W]:
            if t in seen: k=seen[t]
            else: q=L.PROBE.look(lang.expand(toterm(t,lib))); k=seen[t]=q[0] if q and q[0] not in known else None
            if k is not None:
                c=C.setdefault(k,[t,set()]); c[1].add(i)
                if (len(t),t)<(len(c[0]),c[0]): c[0]=t
    keys=[k for k in C if len(C[k][1])>=2]
    if not keys: return []
    bg,_=make(990+seed,300,2 if B else 3,6 if B else 7,0,7); T=[C[k][0] for k in keys]; lp=np.exp(codelen(net.p,R,T,7)); pr=np.exp(codelen(net.p,bg,T,7)).mean(0); q=np.zeros((len(P),len(keys)))
    for r,i in zip(lp,own): q[i]=np.maximum(q[i],r)
    sc=np.log1p(q/(10*pr+1e-5)).sum(0) if contrast else q.sum(0); out=[]
    for j in np.argsort(-sc)[:K]: b=lang.expand(toterm(T[j],lib)); out.append({'arity':L.PROBE.look(b)[1],'body':b})
    return out
def test(B,cands,U,f=1.0):
    """engine: which unanswered problems does each candidate newly fit, with what least work"""
    out=[]
    for c in cands:
        lg=L.Lang(B+[c]); got={}
        for o in U:
            r,s=F.attempt(o,lg,f)
            if s: got[o['id']]=(r['a'],s)
        out.append(got)
    return out
def answered(B,P): lg=L.Lang(B); return {o['id'] for o in P if F.attempt(o,lg)[1]}
def adopt(B,cands,res,P,log):
    """greedy: the candidate that explains most still unanswered problems, if >= NEW, and if the library then answers more learning problems than before"""
    now=answered(B,P); left=[i for i in range(len(cands)) if len(res[i])>=NEW]; add=[]
    while left:
        i=max(left,key=lambda i:(len(set(res[i])-now),-sum(a for a,_ in res[i].values()),-i)); left.remove(i)
        if len(set(res[i])-now)<NEW or len(B)>=20: break
        n=answered(B+[cands[i]],P)
        if len(n)>len(now): B=B+[cands[i]]; add.append(cands[i]); log.append((len(now),len(n),cands[i]['body'])); now=n
    return B,add,now
def start(d,w):
    st=F.rd(f'{d}/{w}_start.json'); D=F.rd(f'{d}/{w}_fit.json'); return F.con(st['library']),F.con(st['pool']),D['learn'],st['unanswered'],D['eval'],st
