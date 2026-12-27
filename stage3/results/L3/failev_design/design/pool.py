"""Design facts for the contract, from the used layered worlds. The treatment (trying candidates on unsolved problems) is NOT run here.
Counts the unchanged rule's own candidate pool at 80 experiences, whether the missing hidden concepts are in it, and the unsolved learning problems.
pool(): the first half of abs_lang.form, copied; select(): its second half, copied, with the pool given. Gate: select(S,pool(S)) == form(S).
python3 pool.py <H|L> <group> <out>"""
import sys,json,time
SRC,G,OUT=sys.argv[1:4] if __name__=='__main__' else ('H','1',''); _a=sys.argv; sys.argv=['x']
exec(open('/home/claude/abs2/more320.py').read().split('def main(')[0]); sys.argv=_a
import inspect,numpy as np
src=inspect.getsource(L.form); a,b=src.split("    E = [[s.edges(c) for s in S] for c in C]\n"); assert a.count("\n")>10
ns=dict(vars(L)); exec(a.replace("def form(sols, kmax=6, detail=None):","def pool(sols, kmax=6):")+"    return C, {q: len(v) for q, v in seen_in.items()}, cand\n",ns)
exec("def select(sols, C, detail=None):\n    S = [s for s in sols if ops(s.t) > 0]; cand = C\n    E = [[s.edges(c) for s in S] for c in C]\n"+b,ns)
pool,select=ns['pool'],ns['select']
def world(SRC,G):
    if SRC=='H': return layered(f'ABSVAL-DEV|H{G}','H',80,120)
    H,P,V,T=layered(f'ABSVAL-DEV-320|H{G}','H',320,120); return H,P[:80],V,T
if __name__=='__main__':
    H,P,V,T=world(SRC,G); lv=[1,1,1,2,2,2,3,3]; t0=time.process_time(); sn,row=stream(P,L.form); tl=time.process_time()-t0; S=sn[80]['sols']; lib=sn[80]['lang']
    U=[r['id'] for r in row if r['p'] is None]; W_=[r['id'] for r in row if r['p'] is not None and r['p']!=T[r['id']]['judged']]
    t0=time.process_time(); C,seen,cand=pool(S); tp=time.process_time()-t0; t0=time.process_time(); again=select(S,C); ts=time.process_time()-t0; assert again.key==lib.key,'gate: the split rule must give the judged library'
    raw=lambda b:L.PROBE.raw(b); inC={raw(c['body']) for c in C}; inA={raw(c['body']) for c in cand.values()}; known={raw(c['body']) for c in lib.c}; rows=[]
    for i,h in enumerate(H):
        k=raw(h['body']); rows.append({'layer':lv[i],'kept':k in known,'by value in own solutions':sum(bool(s.edges(h)) for s in S),'in pool':k in inC,'in one solution only':k in inA and k not in inC})
    ap=[r['a'] for r in row if r['p'] is None]
    json.dump({'src':SRC,'group':G,'solutions':len(S),'unsolved':len(U),'wrong':len(W_),'pool':len(C),'pool by holes':[sum(c['arity']==a for c in C) for a in (0,1,2)],'all candidates':len(cand),'lib':len(lib.c),'hidden':rows,'learn work':sn[80]['work'],'work unsolved':sum(ap),'cpu':{'learn':tl,'pool':tp,'select':ts}},open(OUT,'w'))
    print(SRC,G,'solutions',len(S),'unsolved',len(U),'wrong',len(W_),'pool',len(C),'of',len(cand),'lib',len(lib.c),'missing',sum(not r['kept'] for r in rows),'missing visible>=2',sum(not r['kept'] and r['by value in own solutions']>=2 for r in rows),'missing in pool',sum(not r['kept'] and r['in pool'] for r in rows),'cpu learn/pool/select',round(tl,1),round(tp,1),round(ts,1),flush=True)
