"""Standalone NumPy grader. No solver, native kernel, memory or training imports."""
import numpy as np,json,sys
from functools import lru_cache
def calc(expr,X):
    stack=[]
    for w in expr.split():
        if w in ('+','*'):
            b,a=stack.pop(),stack.pop()
            stack.append(a+b if w=='+' else a*b)
        elif w in ('sin','cos','tanh'):stack.append(getattr(np,w)(stack.pop()))
        elif w.startswith('x'):stack.append(X[:,int(w[1:])])
        else:stack.append(float(w))
    assert len(stack)==1
    return stack.pop()
def support(e):
    out=[];word=[]
    for w in e.split():
        if not word and w in ('+','*'): continue
        if word and w[0] in '-0123456789':
            out.append(' '.join(word));word=[]
        else: word.append(w)
    return sorted(out)
@lru_cache(2500)
def truth(k,kind,span):
    g=np.random.default_rng(k)
    if kind in ('new','repeat','stream'):
        a,c,d=g.uniform(.25,1.6,3);i,j,l=g.permutation(3)
        for _ in range(4):
            g.uniform(-1,1,(36,3));g.standard_normal(36)
        X=g.uniform(-1.6,1.6,(250,3));x,y,z=X[:,i],X[:,j],X[:,l]
        return X,[a*x*y-c*z**3+d*(np.cos(y) if k%2 else np.tanh(x)) if kind in ('new','stream') else a*x-c*x*y+d*(np.sin(z) if k%2 else z*z)],[]
    W=g.uniform(.35,.8,(3,3));p=g.permutation(3)
    X=np.random.default_rng(k+119).uniform(-span,span,(256,3))
    T=[];S=[]
    for i in range(3):
        a,c,d=W[:,i];u,v,w=p[i],p[i-1],p[(i+1)%3]
        x,y,z=X[:,u],X[:,v],X[:,w]
        T.append(c*x*y-a*x+d*(np.sin(z) if k%2 else z*z))
        S.append(sorted([f'x{u}',f'x{min(u,v)} x{max(u,v)} *',f'x{w} sin' if k%2 else f'x{w} x{w} *']))
    return X,T,S
def verify(kind):
    checked=0;skipped=0;stats=[]
    for q in map(json.loads,open('run/w10/'+kind+'.jsonl')):
        counts=np.zeros(4,int)
        for r in q['rows']:
            if 'error' in r:
                skipped+=1;assert r['off']>=.03;continue
            E=r['e'];checked+=1
            for span in ([1] if kind in ('new','repeat','stream') or q['mode'] not in ('full','cold','oracle3','sindy') else [1,2,3]):
                X,T,S=truth(int(r['id']),kind,span)
                assert len(T)==len(E)
                err=max(np.linalg.norm(y-calc(e,X))/np.linalg.norm(y) for y,e in zip(T,E))
                if span==1:
                    assert np.isclose(err,r['off'],rtol=1e-8,atol=1e-8) and (err<.03)==(r['off']<.03)
                    counts[3]+=S==list(map(support,E))
                counts[span-1]+=err<.03
        if q['mode'] in ('full','cold','oracle3','sindy') and q['k'] in (0,96):
            stats.append([q['mode'],q['seed'],*counts.tolist()])
    print(json.dumps(dict(task=kind,checked=checked,skipped=skipped,counts=stats)),flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:verify(name)
