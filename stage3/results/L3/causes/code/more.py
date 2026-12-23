"""Exploratory, on USED groups (W1-W10 of the ABS study) and on new development worlds. The frozen ABS programs are imported unchanged.
PIECE  the same rule `form`, but a concept may have no hole (a fixed part only)
GEN1   the same rule on the solutions the learner finds WITHOUT any concept: what concepts add through further concepts is cut off
python3 more.py <kind W|H|P> <group> <out>"""
import sys,os,json,time,random
S3='/home/claude/d3/stage3'; sys.path.insert(0,S3)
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
def layered(seed,kind):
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
    part={z:[80*w//100,120*w//100] for z,w in W.STRATA.items()}; out,seen={z:[] for z in W.STRATA},set()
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
    return H,[pk(i,p) for i,p in enumerate(a)],[pk(i,p) for i,p in enumerate(b,80)],{f'{i}':{'judged':p['v'][16:30],'shortest':p['shortest'],'layer':p['layer']} for i,p in enumerate(a+b)}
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
def main(kind,g,out):
    c0=time.process_time(); D3=S3+'/results/L3/abs'
    if kind=='W':
        D=json.load(open(D3+'/fit.json'))[g]; T=json.load(open(D3+'/truth.json'))[g]['problems']; P,V,H=D['learn'],D['eval'],None
    else: H,P,V,T=layered(f'ABSVAL-DEV|{kind}{g}',kind)
    res={'kind':kind,'group':g,'arms':{},'learn':{}}
    def ev(name,n,lang):
        rows=A.panel(V,lang); res['arms'][f'{name}|{n}']={'v':[''.join('U' if p is None else 'V' if p==T[r['id']]['judged'] else 'W' for p in r['p']) for r in rows],'a':[sum(r['a'][j] for r in rows) for j in range(4)],'concepts':lang.c}
    arms=['RESET','PIECE']+([] if kind=='W' else ['ABS','STITCH'])
    for arm in arms:
        sn,row=stream(P,FORM[arm]); res['learn'][arm]={'solved':sum(r['p']==T[r['id']]['judged'] for r in row),'n':{k:v['n'] for k,v in sn.items()},'work':{k:v['work'] for k,v in sn.items()}}
        if arm=='RESET':
            if kind!='W': ev('RESET',0,L.Lang())
            for n in (10,40,80) if kind!='W' else (80,): ev('GEN1',n,L.form(sn[n]['sols']))
        else:
            for n in (10,40,80) if kind!='W' else (80,): ev(arm,n,sn[n]['lang'])
    if H:
        ev('ORACLE',80,L.Lang([c for c in H if c['arity']<=2 and L.PROBE.look(c['body'])])); res['H']=H; res['meta']=[(T[o['id']]['shortest'],T[o['id']]['layer']) for o in V]
        ev('SHADOW',80,L.shadow(stream(P,L.form)[0][80]['lang'],f'{kind}{g}'))
    res['cpu']=round(time.process_time()-c0,1); json.dump(res,open(out,'w')); print(kind,g,res['cpu'],flush=True)
if __name__=='__main__': main(*sys.argv[1:4])
