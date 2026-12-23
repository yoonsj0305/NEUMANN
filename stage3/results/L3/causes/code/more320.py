"""Exploratory, on USED groups (W1-W10 of the ABS study) and on new development worlds. The frozen ABS programs are imported unchanged.
PIECE  the same rule `form`, but a concept may have no hole (a fixed part only)
GEN1   the same rule on the solutions the learner finds WITHOUT any concept: what concepts add through further concepts is cut off
python3 more.py <kind W|H|P> <group> <out>"""
import sys,os,json,time,random
S3='/home/claude/d4/stage3'; sys.path.insert(0,S3)
import abs_lang as L, abs_enum as E, abs_run as A
PAT=L.patterns
def form0(sols):
    L.patterns=lambda u,env,kmax=6:{u} if L.ops(u)<=kmax else set()
    try: return L.form(sols)
    finally: L.patterns=PAT
FORM={'ABS':L.form,'PIECE':form0,'STITCH':lambda s:L.stitch(s,6,True),'RESET':None}
def stream(P,former,ns=(10,20,40,80)):
    lang,sols,snap,w,used,row=L.Lang(),[],{},0,0,[]
    for i,o in enumerate(P):
        E.MEMO.clear(); r,sol=E.attempt(o,lang,1.0); w+=r['a']; row.append(r)
        if sol: sols.append(L.Solution(*sol))
        if i+1 in ns:
            if former: lang=former(sols)
            snap[i+1]={'lang':lang,'work':w,'n':len(sols),'sols':list(sols)}
    return snap,row
def layered(seed,kind,NT=80,NV=120):
    import abs_world as W
    r=random.Random(seed)
    if kind=='P':                                   # hidden parts without holes
        H=[]
        while len(H)<8:
            k=r.choice((2,3)); nb=sum(r.random()<7/12 for _ in range(k)); t=W.tree(r,k-nb,nb,lambda:r.choice(L.LEAVES)); q=L.PROBE.look(t)
            if q is None or q[0] in [L.PROBE.look(h['body'])[0] for h in H]: continue
            if k==3 and W.PROBE._k(L.value(t,W.PROBE.e)) in SM2(): continue
            H.append({'arity':0,'body':t})
        lv=[1]*8
    else:                                           # three layers: 3 basic concepts, 3 built on them, 2 built on those
        def base():
            while True:
                c=W.concept(r)
                if c['arity']<=2: return c
        H=[base() for _ in range(3)]; lv=[1]*3
        for lay,m in ((2,3),(3,2)):
            low=[h for h,x in zip(H,lv) if x==lay-1]
            while sum(x==lay for x in lv)<m:
                b=r.choice(low); k=r.choice((1,2)); nb=sum(r.random()<7/12 for _ in range(k)); t=W.tree(r,k-nb,nb,lambda:r.choice(('@','@','#0','#1','x','r1')))
                if L.leaves(t).count('@')!=1: continue
                t=L.subst(t,{'@':b['body']}); h=sorted({l for l in L.leaves(t) if l[0]=='#'})
                if not h or len(h)>2: continue
                t=L.subst(t,{x:f'#{i}' for i,x in enumerate(h)}); q=L.PROBE.look(t)
                if q is None or q[1]!=len(h) or L.PROBE.raw(t) in [L.PROBE.raw(c['body']) for c in H]: continue
                H.append({'arity':len(h),'body':t}); lv.append(lay)
    part={z:[NT*w//100,NV*w//100] for z,w in W.STRATA.items()}; out,seen={z:[] for z in W.STRATA},set()
    while any(len(out[z])<sum(part[z]) for z in W.STRATA):
        try: p=W.problem(r,H)
        except ValueError: continue                  # a part without holes cannot take arguments: draw again
        q={tuple(p['v'][:16]),L.PROBE.raw(p['term'])}
        if q&seen: continue
        z=p['shortest']=W.shortest(p)
        if z not in out or len(out[z])>=sum(part[z]): continue
        seen|=q; p['layer']=max(lv[i] for i in p['uses']); out[z].append(p)
    a=[p for z in W.STRATA for p in out[z][:part[z][0]]]; b=[p for z in W.STRATA for p in out[z][part[z][0]:]]; r.shuffle(a); r.shuffle(b)
    pk=lambda i,p:{'id':f'{i}','offset':p['offset'],'fit':p['v'][:16],'judged_idx':[p['offset']+j for j in range(16,30)]}
    return H,[pk(i,p) for i,p in enumerate(a)],[pk(i,p) for i,p in enumerate(b,NT)],{f'{i}':{'judged':p['v'][16:30],'shortest':p['shortest'],'layer':p['layer']} for i,p in enumerate(a+b)}
_s=[]
def SM2():
    if not _s:
        import abs_world as W,numpy as np
        e,sm=W.small_functions(); A_=L.LEAVES; vals=set()
        lvl=[[np.array(L.PROBE.e[l]) for l in A_]]; seen={L.PROBE._k(v) for v in lvl[0]}
        for s in (1,2):
            cur=[]
            for a in lvl[s-1]:
                for o in L.UN:
                    v=L._un(o,a); k=L.PROBE._k(v)
                    if k not in seen: seen.add(k); cur.append(v)
            for i in range(s):
                for a in lvl[i]:
                    for b in lvl[s-1-i]:
                        for o in L.BN:
                            v=L._bi(o,a,b); k=L.PROBE._k(v)
                            if k not in seen: seen.add(k); cur.append(v)
            lvl.append(cur)
        _s.append(seen)
    return _s[0]
def main(g,out):
    c0=time.process_time(); H,P,V,T=layered(f'ABSVAL-DEV-320|H{g}','H',320,120); t_gen=time.process_time()-c0; res={'g':g,'arms':{},'cost':{'generate':t_gen},'meta':[(T[o['id']]['shortest'],T[o['id']]['layer']) for o in V]}
    def ev(name,n,lang):
        c=time.process_time(); rows=A.panel(V,lang); res['arms'][f'{name}|{n}']={'v':[''.join('U' if p is None else 'V' if p==T[r['id']]['judged'] else 'W' for p in r['p']) for r in rows],'a':[sum(r['a'][j] for r in rows) for j in range(4)],'nc':len(lang.c)}; res['cost'][f'{name}|{n}']=round(time.process_time()-c,1)
    NS=(20,40,80,160,320); ev('RESET',0,L.Lang())
    ok=[c for c in H if L.PROBE.look(c['body'])]; ev('ORACLE',0,L.Lang(ok)); ev('ORACLE1',0,L.Lang([c for c in H[:3] if L.PROBE.look(c['body'])])); ev('ORACLE12',0,L.Lang([c for c in H[:6] if L.PROBE.look(c['body'])]))
    for arm in ('RESET','ABS','STITCH'):
        c=time.process_time(); sn,row=stream(P,FORM[arm],NS); res['cost'][f'learn {arm}']=round(time.process_time()-c,1); res[f'learn {arm}']=[sum(r['p']==T[r['id']]['judged'] for r in row[:n]) for n in NS]
        for n in (80,160,320):
            if arm=='RESET':
                c=time.process_time(); g1=L.form(sn[n]['sols']); res['cost'][f'form GEN1|{n}']=round(time.process_time()-c,1); ev('GEN1',n,g1)
            else: ev(arm,n,sn[n]['lang'])
    res['cpu']=round(time.process_time()-c0,1); json.dump(res,open(out,'w')); print(g,res['cpu'],flush=True)
if __name__=='__main__': main(*sys.argv[1:3])
