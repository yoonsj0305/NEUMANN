"""When the whole does not come out as the parts say: what one thing, if it were different, would make it right?
Everything that could be different is put on the same footing, from the whole down to one part: all loads, all parts, a make of parts, one part, one joint, a part missing from the map. Each is one number.
What each would do to every place is foreseen with the law of changes (nothing is solved for it); the few that fit are worked out in full. Where they still disagree is where to look next."""
import numpy as np,time
from inside import *; from mind import Mind
def makes(s): # parts that share a make
    o=[]
    for j,n in enumerate(s.names):
        v=np.unique(s.X[:,j])
        if len(v)<=12: o+=[(f"parts with {n} = {x:.4g}",np.flatnonzero((s.X[:,j]==x)&np.isfinite(s.res))) for x in v]
    return [q for q in o if 1<len(q[1])<np.isfinite(s.res).sum()]
def suspects(s,law,th,tc,offs,joints,cases=None):
    """-> list of (chi square, name, what, foreseen (cases, places))"""
    w=s.w; S=s.whole(law,th,tc); K=S.L; pos_=np.searchsorted(w.free,s.at); m=Mind(S,np.eye(len(w.free))[pos_]); pos=np.arange(len(pos_)); nc=s.coord.n; k=tc[:nc]; y=s.y; dp=1e-4*np.maximum(np.abs(y),1e-3); sl=np.maximum((s.coord(y+dp,k)-s.coord(y-dp,k))/(2*dp),1e-6) if nc else np.ones_like(y); Y=s.coord(y,k); v0=m.v; big=s.noise*max(1.,float(np.sqrt(np.mean(((v0[:,pos]-Y)/sl)**2)))/s.noise/2); q=lambda v:np.minimum(((v[...,pos]-Y)/sl/big)**2,25.).sum((-1,-2)); inv=1/sl[None]
    def scaled(V): # how strongly it shows may be off where the whole is far from straight; the pattern counts
        D=(V-v0)[...,pos]*inv; e=(Y-v0[:,pos])*inv[0]; x=np.clip((D*e).sum((-1,-2))/((D*D).sum((-1,-2))+1e-300),0,3.); return v0+x[:,None,None]*(V-v0)
    out=[(float(q(v0)),"nothing",("nothing",),v0)]
    def line(name,what,D,lo=-np.inf,hi=np.inf): # one number, straight
        a=(D[:,pos]/sl).ravel(); x=float(np.clip(((Y-v0[:,pos])/sl).ravel()@a/(a@a+1e-300),lo,hi)); v=v0+x*D; out.append((float(q(v)),name,what+(x,),v))
    for n,P in offs: line(n,("load",P),np.stack([-(P[l].ravel()[w.free]@S.Ki[l])[pos_] for l in range(K)]))
    part=np.where(np.isfinite(S.r)[None],S.k*S.s,0.); allp=np.flatnonzero(np.isfinite(s.res))
    for n,g in [("all parts",allp)]+makes(s): line(n,("parts",g),np.stack([part[l,g]@m.T[l][:,g].T for l in range(K)]))
    for j in joints: 
        i=np.searchsorted(w.free,j); own=w.load.reshape(K,-1)[:,j]; line(f"at joint {j}",("joint",j),np.stack([-S.Ki[l][i][pos_] for l in range(K)]))
        if np.ptp(own)>0: line(f"the load at joint {j}",("joint",(j,"own")),np.stack([-own[l]*S.Ki[l][i][pos_] for l in range(K)]))
    e=np.repeat(allp,8); f=np.tile([np.inf,30,8,3,1.7,.55,.25,.08],len(allp)); V=scaled(np.concatenate([m.one(e[i:i+800],(S.r[e]*f)[i:i+800]) for i in range(0,len(e),800)])); c=q(V); 
    for p in allp: i=np.flatnonzero(e==p); b=i[np.argmin(c[i])]; out.append((float(c[b]),f"part {p}",("part",p,f[b]),V[b]))
    new=np.flatnonzero(~np.isfinite(s.res)); new=[p for p in new if p in s.maybe]
    if len(new):
        e=np.repeat(new,4); f=np.tile([.03,.3,3.,30.],len(new)); V=scaled(np.concatenate([m.one(e[i:i+800],f[i:i+800]) for i in range(0,len(e),800)])); c=q(V)
        for p in new: i=np.flatnonzero(e==p); b=i[np.argmin(c[i])]; out.append((float(c[b]),f"a part not on the map, {w.a[p]}-{w.b[p]}",("new",p,f[b]),V[b]))
    return sorted(out,key=lambda o:o[0])
def suppose(s,law,th,tc,what,free=True,its=12,cases=None):
    """take one supposition seriously: the whole is worked out with it, its number and the law fitted again"""
    keep=(s.extra,s.loose,s.res); s.extra,s.loose,s.res=list(s.extra),list(s.loose),s.res.copy(); nc=s.coord.n; ne=len(s.extra); t=tc.copy(); kind=what[0]
    if kind=="load": s.extra.append(what[1]); t=np.insert(t,nc+ne,what[2])
    elif kind=="joint": P=np.zeros((len(s.y),s.w.J*s.w.d)); own=isinstance(what[1],tuple); j=what[1][0] if own else what[1]; P[:,j]=s.w.load.reshape(len(s.y),-1)[:,j] if own else 1.; s.extra.append(P); t=np.insert(t,nc+ne,what[2])
    elif kind=="parts": s.loose.append(what[1]); t=np.r_[t,what[2]]
    elif kind in("part","new"):
        if not np.isfinite(what[2]): s.res[what[1]]=np.inf
        else: s.res[what[1]]=1.; s.loose.append(np.array([what[1]])); t=np.r_[t,np.log(what[2])]
    r=s.fit(law,th,t,its,cases,free=np.full(len(th),free))
    if r is None: s.extra,s.loose,s.res=keep; return None
    S=s.last; pos=np.searchsorted(s.w.free,s.at); k=r[1][:nc]; y=s.y if cases is None else s.y[cases]; dp=1e-4*np.maximum(np.abs(y),1e-3); sl=np.maximum((s.coord(y+dp,k)-s.coord(y-dp,k))/(2*dp),1e-6) if nc else 1.; c=float(25*np.log1p(((S.uf[:,pos]-s.coord(y,k))/sl/s.noise)**2/25).sum()); new=(s.extra,s.loose,s.res); s.extra,s.loose,s.res=keep; return dict(chi=c,th=r[0],tc=r[1],state=new,places=S.uf.copy(),se=s.se.copy())
def explain(s,law,th,tc,offs,log=print,top=16,most=3,enough=1.15,free=True,joints=None,other=0):
    """one supposition after another, until the whole comes out; -> what was concluded, and how sure"""
    told=[]; acts=[]; root=(list(s.extra),list(s.loose),s.res.copy(),th,tc); N=s.y.size; joints=[j for j in range(s.w.J*s.w.d) if j in set(s.w.free)] if joints is None else joints; r0=suppose(s,law,th,tc,("nothing",),free); chi=r0["chi"]; th,tc=r0["th"],r0["tc"]; s.rivals=[]
    for step in range(most):
        if chi<enough**2*N: break
        before=dict(extra=list(s.extra),loose=list(s.loose),res=s.res.copy(),th=th,tc=tc); C=suspects(s,law,th,tc,offs,joints); kinds={}; short=[]
        for c in C: # the best few, but some of every level
            n=c[2][0]
            if n!="nothing" and (len(short)<top or kinds.get(n,0)<2): short.append(c); kinds[n]=kinds.get(n,0)+1
        near={(c[2][1][0] if isinstance(c[2][1],tuple) else c[2][1])//s.w.d for c in short[:6] if c[2][0]=="joint"}; had={c[2][1] for c in short if c[2][0]=="part"}; short+=[(0.,f"part {e}",("part",e,np.inf)) for e in np.flatnonzero(np.isfinite(s.res)) if e not in had and (s.w.a[e] in near or s.w.b[e] in near)] # when something seems wrong at a joint, what is joined there is suspect too
        R=[]; more=[(c[1],("part",c[2][1],5.)) for c in short if c[2][0]=="part" and not np.isfinite(c[2][2])] # a part that seems shut may only be narrow
        for nm,wh in [(c[1],c[2]) for c in short]+more:
            r=suppose(s,law,th,tc,wh,free,4)
            if r: R.append((r["chi"],nm,wh,r))
        R.sort(key=lambda q:q[0]); R2=[]
        for q in R[:7]+[z for z in R[7:] if z[2][0]=="load"][:1]: # the best are worked out to the end, and what concerns the whole
            r=suppose(s,law,th,tc,q[2],free,14); R2.append((r["chi"],q[1],q[2],r) if r and r["chi"]<q[0] else q)
        R=R2; same={}
        for q in sorted(R,key=lambda q:q[0]): k=(q[2][0],str(q[2][1]) if q[2][0]!="load" else q[1]); same.setdefault(k,q) # one entry for one thing
        R=list(same.values())
        if not R: break
        R.sort(key=lambda q:q[0]); R=([q for q in R if q[2][0]=="load"]+[q for q in R if q[2][0]!="load"] if other==-1 else R[other:] if other<len(R) else R) if step==0 else R; b=R[0]
        if b[0]>chi-max(12.,.03*chi): break
        p=np.exp(-.5*(np.array([q[0] for q in R])-b[0])); p/=p.sum(); s.rivals=[(float(x),q[1],q[2],q[3]["places"]) for x,q in zip(p,R)]; s.extra,s.loose,s.res=b[3]["state"]; th,tc=b[3]["th"],b[3]["tc"]; chi=b[0]; s.chi_last=chi; se=b[3]["se"]; num=b[2][2] if b[2][0]!="nothing" else 0
        if b[2][0] in("load","joint"): num=float(tc[s.coord.n+len(s.extra)-1])
        elif b[2][0] in("parts",) or (b[2][0] in("part","new") and np.isfinite(b[2][2])): num=float(np.exp(tc[-1]))
        acts.append((b[2],num)); s.at_step=(list(told),dict(before)); told.append((b[1],b[2][0],b[2][1] if b[2][0]!="load" else None,num,float(p[0]))); log(f"  what would make it right: {b[1]}, {num:.3g}  (sure {p[0]:.2f}; missed {np.sqrt(chi/N):.2f} times the noise; next: "+", ".join(f"{q[1]} {x:.2f}" for x,q in list(zip(p,R))[1:3])+")")
    i=0
    while len(acts)>1 and i<len(acts)-1: # what was supposed early may not be needed once the rest is known: each is tried without
        now=(s.extra,s.loose,s.res); s.extra,s.loose,s.res=list(root[0]),list(root[1]),root[2].copy(); t,q=root[3],root[4]; r=None
        for (w_,x) in acts[:i]+acts[i+1:]:
            r=suppose(s,law,t,q,w_[:2]+(x,) if len(w_)>2 else w_,free,12)
            if r is None: break
            s.extra,s.loose,s.res=r["state"]; t,q=r["th"],r["tc"]
        if r is not None and r["chi"]<chi+12: chi=r["chi"]; th,tc=t,q; acts.pop(i); told.pop(i); s.at_step=(told[:-1],s.at_step[1]); i=0
        else: s.extra,s.loose,s.res=now; i+=1
    return dict(told=told,miss=float(np.sqrt(chi/N)),th=th,tc=tc)
def look_next(s,among): # where the rival explanations part most, in units of the noise
    p=np.array([r[0] for r in s.rivals]); V=np.stack([r[3] for r in s.rivals]); m=np.tensordot(p,V,1); v=np.tensordot(p,(V-m)**2,1).sum(0); i=np.searchsorted(s.w.free,among); return int(among[np.argmax(v[i])]),float(np.sqrt(v[i].max())/s.noise)

def see(c,j): # one more instrument
    s=c.s; i=int(np.searchsorted(s.at,j)); s.at=np.insert(s.at,i,j); s.y=np.insert(s.y,i,c.all[:,j],1)
def settle(c,law,th,tc,told,log=print,most=3,rng=None):
    """while the last conclusion has rivals that are as good: put an instrument where they disagree (rng: anywhere), and judge them again"""
    s=c.s; asked=[]; t0,b=s.at_step; free=np.ones(len(th),bool)
    if float(np.sqrt(s.chi_last/s.y.size))>1.35: s.rivals=[(min(p,.5),)+tuple(q) for p,*q in s.rivals]; return th,tc,told,asked # the whole still does not come out: nothing is certain
    while len(asked)<most: # not how sure it is counts, but how wrong it would be elsewhere if it were the other one
        among=np.array([j for j in s.w.free if j not in set(s.at)]); j,apart=look_next(s,among); 
        if rng is not None: j=int(rng.choice(among))
        elif apart<1.5: break
        see(c,j); asked.append(j); R=[]
        for p,n,what,_ in s.rivals:
            if p<1e-12: continue
            s.extra,s.loose,s.res=list(b["extra"]),list(b["loose"]),b["res"].copy(); r=suppose(s,law,b["th"],b["tc"],what,True)
            if r: R.append((r["chi"],n,what,r))
        R.sort(key=lambda q:q[0]); p=np.exp(-.5*(np.array([q[0] for q in R])-R[0][0])); p/=p.sum(); s.rivals=[(float(x),q[1],q[2],q[3]["places"]) for x,q in zip(p,R)]; q=R[0]; s.extra,s.loose,s.res=q[3]["state"]; th,tc=q[3]["th"],q[3]["tc"]; told=t0+[(q[1],q[2][0],q[2][1] if q[2][0]!="load" else None,float(q[2][2]) if q[2][0] in("part","new") else float(tc[-1]),float(p[0]))]; log(f"  one more instrument, at place {j} (rivals {apart:.0f} times the noise apart there): {q[1]} (sure {p[0]:.2f})")
    return th,tc,told,asked
def agree(c,log=print,most=3):
    """when no law fits the whole as the map has it: what do most of the readings agree on? One mistake of the map spoils many places, but not all. Straight laws are looked at by how well the best third of all readings comes out, and are fitted to what agrees; what then does not agree tells where the map is wrong"""
    s=c.s; w=s.w; d=1+s.X.shape[1]; pos=np.searchsorted(w.free,s.at); fr=w.fix.sum(); t0=time.process_time(); s.extra,s.loose,s.res,s.coord=[P for _,P in c.off],[],s.res0.copy(),s.coord0; tc0=np.r_[s.coord.start() if s.coord.n else [],np.zeros(len(c.off))]; k=tc0[:s.coord.n]; F=straight(np.zeros(d)); O=[]; few=np.arange(len(s.y))[:3]; w.calm=True
    h=s.coord(s.held[few],k); y=s.coord(s.y[few],k); hm=np.where(w.fix.ravel(),h,0).sum(1,keepdims=True)/fr; y=(y-hm).ravel()
    for p in itertools.product((1.,1.5,2.),*[(-5.,-2.5,-1.,0.,1.)]*(d-1)):
        th=np.r_[0.,p]; S=s.whole(F,th,tc0,few,its=15)
        if S is None or not np.all(np.isfinite(S.uf)): continue
        A=np.stack([(S.uf[:,pos]-hm).ravel()]+[np.stack([-(P[l].ravel()[w.free]@S.Ki[i])[pos] for i,l in enumerate(few)]).ravel() for _,P in c.off],1); k0=A[:,0]@y/(A[:,0]@A[:,0]+1e-300)
        if k0<=0: continue
        x=np.linalg.lstsq(np.r_[A*k0,.03*np.linalg.norm(y)*np.eye(A.shape[1])[1:]],np.r_[y,np.zeros(A.shape[1]-1)],rcond=None)[0]*k0
        if x[0]>0: th[0]=np.log(x[0]); O.append((float(np.quantile(np.abs(A@x-y),.3)),tuple(th)))
    few=np.arange(len(s.y))[:5]; T=[]
    for _,th in sorted(O)[:14]:
        r=(np.array(th),tc0)
        for far in(30.,10.,4.):
            s.far=far; r=s.fit(F,r[0],r[1],8,few)
            if r is None: break
        if r is not None: T.append((s.third(F,r[0],r[1],few,s.last),)+r[:2])
    w.calm=False
    if not T: return False
    s.far=5.; r=s.fit(F,*min(T,key=lambda t:t[0])[1:],30); s.far=None
    if r is None: return False
    th,tc=r[:2]; log(f"  what most readings agree on: "+" ".join(f"{n}^{q:.2f}" for n,q in zip(["f"]+s.names,th[1:]))+f"   ({time.process_time()-t0:.0f} s)"); told=[]; N=s.y.size; nc=s.coord.n; s.rivals=[]; c.asked_more=[]
    def each(W): # one supposition after another, worked out in a few states, and the law is free to follow each time
        w.calm=True; s.far=5.; R=[(q["chi"],n,x,q) for n,x in W for q in [suppose(s,F,now["th"],now["tc"],x,True,5,few)] if q]; w.calm=False; s.far=None; return R
    for step in range(most):
        s.far=5.; now=suppose(s,F,th,tc,("nothing",),True,8,few); s.far=None; R=each([(f"part {e}",("part",int(e),np.inf)) for e in np.flatnonzero(np.isfinite(s.res))]); R.sort(key=lambda q:q[0])
        if not R or R[0][0]>.5*now["chi"]: R+=each([(f"part {e}",("part",int(e),1.)) for e in np.flatnonzero(np.isfinite(s.res))]+[(f"at joint {j}",("joint",int(j),0.)) for j in w.free]+[(n,("parts",g,0.)) for n,g in makes(s)]+[(f"a part not on the map, {w.a[p]}-{w.b[p]}",("new",int(p),1.)) for p in s.maybe if not np.isfinite(s.res[p])]); R.sort(key=lambda q:q[0])
        if not R or R[0][0]>.75*now["chi"]: break
        before=dict(extra=list(s.extra),loose=list(s.loose),res=s.res.copy(),th=R[0][3]["th"],tc=tc); Q=[]
        for x,n,h,q in [q for q in R[:8] if q[0]<2*R[0][0]+100]:
            v=h[2] if not np.isfinite(h[2]) else float(q["tc"][nc+len(s.extra)]) if h[0]=="joint" else float(np.exp(q["tc"][-1])) if h[0] in("part","new") else float(q["tc"][-1]); q=suppose(s,F,q["th"],q["tc"][:len(tc)] if h[0]!="joint" else np.delete(q["tc"],nc+len(s.extra)),(h[0],h[1],v),True,20)
            if q: Q.append((q["chi"],n,(h[0],h[1],v),q))
        Q.sort(key=lambda q:q[0]); b=Q[0]; p=np.exp(-.5*(np.array([q[0] for q in Q])-b[0])); p/=p.sum(); s.rivals=[(float(x),q[1],q[2],q[3]["places"]) for x,q in zip(p,Q)]; s.at_step=(list(told),before); s.extra,s.loose,s.res=b[3]["state"]; th,tc=b[3]["th"],b[3]["tc"]; s.chi_last=b[0]; told.append((b[1],b[2][0],b[2][1],b[2][2],float(p[0]))); log(f"  with the law free to follow, what would make it right: {b[1]}, {b[2][2]:.3g}  (sure {p[0]:.2f}; missed {np.sqrt(b[0]/N):.2f} times the noise; next: "+", ".join(f"{q[1]} {x:.2f}" for x,q in list(zip(p,Q))[1:3])+f")   ({time.process_time()-t0:.0f} s)")
        if b[0]<1.3**2*N: break
    f=s.fit(F,th,tc,30)
    if f is None or f[2]>1.3: return False
    th,tc=f[:2]; loads=[(n,"load",None,float(tc[nc+i]),1.) for i,(n,_) in enumerate(c.off) if abs(tc[nc+i])>.02]
    if told: s.at_step=(loads+s.at_step[0],s.at_step[1]); th,tc,told,c.asked_more=settle(c,F,th,tc,loads+told,log=log)
    al,am=np.arange(len(s.y)),np.arange(len(s.at)); judge=lambda f,th,tc:s.miss(f,th,tc,al,am); o=tidy(s,(judge(F,th,tc),F,th,tc),judge,al,am,d,log); c.law=(o[0],)+tuple(o[1:4]); c.told=told; return True
def comprehend(c,seed=0,log=print,most=3,store=None):
    """the whole and its parts at once: a law for the parts; if the whole still does not come out, first ask whether the map is wrong somewhere under the simplest law, and only then allow a richer law.
    When one road ends short, another beginning is tried: other first suspicions, and with nothing of the whole left open beforehand"""
    s=c.s; t=time.process_time(); at,y=s.at.copy(),s.y.copy()
    def ask(free): # not even a free law fits
        keep=(s.extra,s.loose,s.res,s.coord); s.coord=s.coord0
        if store is not None and recall(c,store,log=log,mine=False,free=free): return True
        s.at,s.y=at,y; s.coord=s.coord0
        if agree(c,log=log): return True
        s.at,s.y=at,y; s.extra,s.loose,s.res,s.coord=keep; return False
    s.ask=ask; o=study(s,seed,log=log,off=c.off,store=store)
    if o is None: return c.law
    c.net=s.net; c.netstate=(list(s.extra),[],s.res0.copy(),s.netcoord)
    best=(o[0],o,(s.extra,s.loose,s.res),s.coord,list(s.told),[])
    if o[0]>1.3:
        roads=[(s.first,s.extra,s.coord,list(s.told),[],k) for k in(0,1)] if s.told else [(s.first,"open",s.coord,[],[],k) for k in(0,1)]+[(s.first,s.extra,s.coord,[],c.off,k) for k in(0,1)]
        if s.told: roads+=[(s.first0,"open",s.coord,[],[],k) for k in(0,1)]
        for b,ex,co,told,offs,k in roads:
            if best[0]<1.3: break
            g,form,th,tc=b; wide=ex=="open"; tc=np.r_[tc[:co.n],np.zeros(len(c.off))] if wide else tc; ex=[P for _,P in c.off] if wide else ex; s.extra,s.loose,s.res,s.coord=ex,[],np.where(np.isfinite(s.res0),1.,np.inf),co
            if len(tc)!=co.n+len(ex): continue
            r=explain(s,form,th,tc,offs,log=log,most=most+(1 if offs else 0),other=k)
            if wide: told=[(n,1+float(r["tc"][co.n+i])) for i,(n,_) in enumerate(c.off) if abs(r["tc"][co.n+i])>.02]
            if r["told"] and r["miss"]<best[0]*.97: best=(r["miss"],(r["miss"],form,r["th"],r["tc"]),(s.extra,s.loose,s.res),s.coord,told,r["told"]); riv=(s.rivals,s.at_step)
    _,o,(s.extra,s.loose,s.res),s.coord,t1,t2=best; c.asked_more=[]
    if t2 and o[0]<1.3: s.rivals,s.at_step=riv; th,tc,t2,c.asked_more=settle(c,o[1],o[2],o[3],t2,log=log); o=(o[0],o[1],th,tc)
    c.law=o; c.cpu=time.process_time()-t; c.told=t1+t2; return o

def candidates(c,store,mine,most=60):
    """laws that have as many quantities as a part has, met under these very names (mine), or anywhere else, in a table or inside another whole: which of them, with its quantities taken in which order, comes nearest to this whole with only its size left open, and what concerns the whole as a whole? one glance each, the most proved first; then a closer look at the nearest few"""
    s=c.s; w=s.w; d=1+s.X.shape[1]; few=np.arange(len(s.y))[:3]; pos=np.searchsorted(w.free,s.at); fr=w.fix.sum(); O=[]; n=0; nm=["f"]+s.names; own=lambda L:sorted(L.get("names") or [])==sorted(nm); done=set(); w.calm=True # a law with which the whole does not come to rest is none
    for L in sorted([l for D in store.laws.values() for l in D if l["on"] and len(l["size"])==d and own(l)==mine],key=lambda l:("part" not in l,-l["held"])):
        p=L.get("part") or {}; co=s.coord; fx=co
        if co.n and p.get("coord"): w_=Shifted(co.lo,co.hi); a_=np.array([p["coord"][0],p["coord"][1]/(co.hi-co.lo)]); fx=Fixed(lambda q,w_=w_,a_=a_:w_(q,a_))
        ref=np.r_[s.f1,np.exp(np.log(s.X).mean(0))]; ways=[tuple(nm.index(v) for v in L["names"])] if mine else itertools.permutations(range(d)) # called the same: taken as the same; else in any order
        for order,same in itertools.product(ways,(True,False) if L["free"] else (True,)): # the units may be the same, or only the usual sizes
            if n>=most: break
            if L.get("powers"): # a part that gives way the more it is asked would let the whole fall in on itself; and what comes to the same is looked at once
                z=np.array(L["powers"])[np.argsort(order)]; k=(fx is co,*np.round(z,2))
                if z[0]<=0 or k in done: continue
                done.add(k)
            n+=1; F=Said(L["e"],L["free"],L["size"],order) if not L.get("powers") else straight(z); keep=s.coord; s.coord=fx; tc=fx.start() if fx.n else np.zeros(0); th=F.th0.copy()
            if same: th[1:1+len(L["free"])]=[np.log(ref[order[j]]/L["size"][j]) for j in L["free"]]
            if not L.get("powers") and not mine: # the same asked of a formula, over all loads that may occur
                z=F(np.concatenate([np.repeat(np.linspace(-6,1.1,24)[:,None,None],w.E,1),np.broadcast_to(s.LX,(24,)+s.LX.shape)],-1),th)[1]
                if not np.all(z>.1): continue
            try:
                S=s.whole(F,th,tc,few,its=15); h=s.coord(s.held[few],tc) if fx.n else s.coord(s.held[few],None); y=s.coord(s.y[few],tc if fx.n else None)
            except (FloatingPointError,ValueError): S=None
            s.coord=keep
            if S is None or not np.all(np.isfinite(S.uf)): continue
            hm=np.where(w.fix.ravel(),h,0).sum(1,keepdims=True)/fr; A=np.stack([(S.uf[:,pos]-hm).ravel()]+[np.stack([-(P[l].ravel()[w.free]@S.Ki[i])[pos] for i,l in enumerate(few)]).ravel() for _,P in c.off],1); y=(y-hm).ravel(); k0=A[:,0]@y/(A[:,0]@A[:,0]+1e-300)
            if k0<=0: continue
            k=np.linalg.lstsq(np.r_[A*k0,.03*np.linalg.norm(y)*np.eye(A.shape[1])[1:]],np.r_[y,np.zeros(A.shape[1]-1)],rcond=None)[0]*k0 # the size of the law, and by how much the loads are off: rather not
            if k[0]<=0: continue
            th[0]+=np.log(k[0]); O.append((float(np.quantile(np.abs(A@k-y),.3)/s.noise),L,F,th,fx,p,order))
    O.sort(key=lambda o:o[0]); B=[]; few=np.arange(len(s.y))[:4]
    for v,L,F,th,fx,p,order in O[:14]:
        keep=s.extra,s.loose,s.res,s.coord; s.extra,s.loose,s.res,s.coord=[P for _,P in c.off],[],s.res0.copy(),fx; f=s.fit(F,th,np.zeros(fx.n+len(c.off)),12,free=F.scales,cases=few)
        v=s.third(F,f[0],f[1],few,s.last) if f else np.inf; s.extra,s.loose,s.res,s.coord=keep; B.append((v,L,F,f[0] if f else th,fx,p,order))
        if f and f[2]<1.25: break # that is it
    w.calm=False; return sorted(B,key=lambda o:o[0])
def recall(c,store,log=print,most=4,tries=2,mine=True,doubt=True,free=16.):
    """first try what is known: a law with only its scale left open. If the whole comes out, perhaps with a mistake of the map, there is little to learn anew; if it nearly does, the law is adjusted from where it stands.
    mine: laws met under these very names; otherwise laws from elsewhere, and with them the map is doubted only when a free law does not fit it either (free: by how much that misses)"""
    s=c.s; t0=time.process_time(); s.f1=float(np.abs(s.w.load).sum(-1).sum(-1).max()/np.sqrt(s.w.E)); co=s.coord
    if mine or not doubt: C=c.near=candidates(c,store,mine)
    for v,L,F,th,fx,p,order in c.near[:tries if mine else 2*tries]:
        if v>free and not mine: break
        if mine or doubt: log(f"  known from {L['seen'][0]}: {say(L['e'],[(['f']+s.names)[j] for j in order])[:120]}; at a glance it misses by {v:.1f} times the noise")
        if recall_(c,L,F,th,fx,p,co,log,most,mine,doubt,free): L["held"]+=1; c.known=L; c.order=order; c.how="known"; c.cpu=time.process_time()-t0; return True
        s.coord=co
    c.cpu=time.process_time()-t0; return False
def recall_(c,L,F,th,fx,p,co,log,most,mine=True,doubt=True,free=16.):
    s=c.s; t0=time.process_time(); scale=F.scales; a=np.zeros(0); wide=None; good=1.25 if mine else 1.12 # a law from elsewhere has to fit as well as the noise allows
    if fx is not co: wide=Shifted(co.lo,co.hi); a=np.array([p["coord"][0],p["coord"][1]/(co.hi-co.lo)])
    best=None
    s.extra,s.loose,s.res,s.coord=[],[],s.res0.copy(),fx; z0=fx.start() if fx.n else np.zeros(0); f=s.fit(F,th,z0,20,free=scale) # does it fit as it is, or with the law moved a little, and nothing wrong with the map?
    if f and f[2]<good: c.law=(f[2],F,f[0],f[1]); c.told=[]; c.asked_more=[]; c.cpu=time.process_time()-t0; return True
    if f and f[2]<(4 if mine else 1.6):
        if wide is not None: s.coord=wide
        f2=s.fit(F,f[0],a if wide is not None else f[1],40)
        if f2 and f2[2]<good: c.law=(f2[2],F,f2[0],f2[1]); c.told=[]; c.asked_more=[]; c.cpu=time.process_time()-t0; return True
    if not doubt: return False
    if not mine: # a law from elsewhere: one quick suspicion has to bring it much closer than a free law comes, or it is not the law
        s.extra,s.loose,s.res,s.coord=[P for _,P in c.off],[],s.res0.copy(),fx
        if explain(s,F,th,np.r_[z0,np.zeros(len(s.extra))],[],log=lambda *a:None,most=1,top=8,free=scale)["miss"]>min(4,.5*free): return False
    for other,open_ in((0,True),(1,True),(0,False),(1,False)): # what concerns the whole stays open while its parts are suspected
        s.extra,s.loose,s.res,s.coord=[P for _,P in c.off] if open_ else [],[],s.res0.copy(),fx; r=explain(s,F,th,np.r_[z0,np.zeros(len(s.extra))],[] if open_ else c.off,log=log,most=most,free=scale,other=other)
        if open_ and r["told"] or open_ and r["miss"]<1.3: r["told"]=[(n,"load",None,float(r["tc"][i]),1.) for i,(n,_) in enumerate(c.off) if abs(r["tc"][i])>.02]+r["told"]
        st=(s.extra,s.loose,s.res,s.coord,s.rivals,getattr(s,"at_step",None))
        if best is None or r["miss"]<best[0]: best=(r["miss"],r,st)
        if best[0]<1.3: break
    m,r,(s.extra,s.loose,s.res,s.coord,s.rivals,s.at_step)=best; c.asked_more=[]
    if 1.1<m<3: # nearly: everything the law consists of may move a little
        if wide is not None: s.coord=wide
        f=s.fit(F,r["th"],np.r_[a,r["tc"]] if wide is not None else r["tc"],40)
        if f and f[2]<.95*m: r=dict(r,th=f[0],tc=f[1],miss=f[2]); m=f[2]
        elif wide is not None: s.coord=fx
    if m<1.3 and r["told"] and s.rivals and s.coord is fx: t2,tc,told,c.asked_more=settle(c,F,r["th"],r["tc"],r["told"],log=log); r=dict(told=told,miss=m,th=t2,tc=tc)
    c.law=(m,F,r["th"],r["tc"]); c.told=r["told"]; c.cpu=time.process_time()-t0; return m<(1.3 if mine else good)
class Fixed(Same):
    def __init__(s,f): s.f=f
    def __call__(s,p,t): return s.f(p)
def keep(c,store,frm):
    """what the parts turned out to be, said as a formula and filed with everything else that is known, so that a table or another whole can use it"""
    s=c.s; m,f,th,tc=c.law; d=1+s.X.shape[1]; ref=np.r_[s.f1,np.exp(np.log(s.X).mean(0))]; S=s.whole(f,th,tc); F=np.abs(S.f); F=F[F>0]; r=np.random.default_rng(0); lo,hi=np.r_[np.quantile(F,.1),s.X.min(0)],np.r_[F.max(),s.X.max(0)]; w=np.maximum(np.log(hi/lo),.7); m0=.5*np.log(lo*hi); X=np.exp(m0+(r.random((1500,d))-.5)*w); e=formula(f,th,ref); y=value(X,e) # a formula can be asked anywhere
    q=understand(X,y,["f"]+s.names,store,sec=8.,exact=1e-10); remember(q,X,["f"]+s.names,store,frm); L=[l for D in store.laws.values() for l in D if frm in l["seen"]]
    for l in L[-1:]: l["part"]=seen_as(s,tc,m)
    return q
def seen_as(s,tc,m): # in which coordinate of the whole the law of the parts is a law
    co=s.coord; a=tc[:co.n]; return dict(coord=[float(a[0]),float(a[1]*(co.hi-co.lo)) if len(a)>1 else 0.] if isinstance(co,(Shifted,Power)) else [float(getattr(s,"zero_at",0)),0.] if getattr(s,"zero_at",None) else None,miss=float(m))
def adopt(c,store,frm):
    """a law from elsewhere that proved itself here is filed once more, under the names it has here: next time it is the first thing that is tried"""
    s=c.s; m,f,th,tc=c.law; L=c.known; o=list(c.order); ref=np.r_[s.f1,np.exp(np.log(s.X).mean(0))]; n=dict(L,names=["f"]+s.names,size=[float(v) for v in ref],free=[o[j] for j in L["free"]],held=1,failed=0,seen=[L["seen"][0],frm],part=seen_as(s,tc,m)); e=formula(f,th,ref)
    if L.get("powers"): p=np.array(L["powers"])[np.argsort(o)]; n["powers"]=p.tolist(); e=" ".join(["1.0"]+[w for j,v in enumerate(p) for w in(f"x{j}",repr(round(float(v),9)),"^","*")]+[repr(float(value(ref[None],e)[0]/np.prod(ref**p))),"*"])
    n["e"]=e; store.laws.setdefault("parts",[]).append(n)
def formula(f,th,ref):
    if isinstance(f,Said): return f.formula(th,ref)
    d=len(ref); return " ".join(["0.0"]+[z for i in range(0,len(th),1+d) for z in ["1.0"]+[w for j in range(d) for w in (f"x{j}",repr(float(1/ref[j])),"*",repr(float(th[i+1+j])),"^","*")]+[repr(float(np.exp(th[i]))),"*","+"]])
def meet(c,store,frm,seed=0,log=print):
    """a whole seen from outside: first what is known, then learning anew; what proves itself is kept -> settled?"""
    s=c.s; at,y,co=s.at.copy(),s.y.copy(),s.coord; t=time.process_time(); c.how="known"
    if not recall(c,store,log=log) and not recall(c,store,log=log,mine=False,doubt=False):
        s.at,s.y=at,y; s.extra,s.loose,s.res,s.coord=[],[],s.res0.copy(),co; c.how="learned"; comprehend(c,seed,log=log,store=store)
    ok=c.law[0]<1.3
    if ok and c.how=="learned": keep(c,store,frm)
    elif ok: c.known["seen"]=(c.known["seen"]+[frm])[-40:]
    if ok and c.how=="known" and sorted(c.known.get("names") or [])!=sorted(["f"]+s.names): adopt(c,store,frm)
    c.cpu=time.process_time()-t; return ok
