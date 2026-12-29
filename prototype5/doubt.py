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
def suppose(s,law,th,tc,what,free=True,its=12):
    """take one supposition seriously: the whole is worked out with it, its number and the law fitted again"""
    keep=(s.extra,s.loose,s.res); s.extra,s.loose,s.res=list(s.extra),list(s.loose),s.res.copy(); nc=s.coord.n; ne=len(s.extra); t=tc.copy(); kind=what[0]
    if kind=="load": s.extra.append(what[1]); t=np.insert(t,nc+ne,what[2])
    elif kind=="joint": P=np.zeros((len(s.y),s.w.J*s.w.d)); own=isinstance(what[1],tuple); j=what[1][0] if own else what[1]; P[:,j]=s.w.load.reshape(len(s.y),-1)[:,j] if own else 1.; s.extra.append(P); t=np.insert(t,nc+ne,what[2])
    elif kind=="parts": s.loose.append(what[1]); t=np.r_[t,what[2]]
    elif kind in("part","new"):
        if not np.isfinite(what[2]): s.res[what[1]]=np.inf
        else: s.res[what[1]]=1.; s.loose.append(np.array([what[1]])); t=np.r_[t,np.log(what[2])]
    r=s.fit(law,th,t,its,free=np.full(len(th),free))
    if r is None: s.extra,s.loose,s.res=keep; return None
    S=s.last; pos=np.searchsorted(s.w.free,s.at); k=r[1][:nc]; y=s.y; dp=1e-4*np.maximum(np.abs(y),1e-3); sl=np.maximum((s.coord(y+dp,k)-s.coord(y-dp,k))/(2*dp),1e-6) if nc else 1.; c=float(25*np.log1p(((S.uf[:,pos]-s.coord(y,k))/sl/s.noise)**2/25).sum()); new=(s.extra,s.loose,s.res); s.extra,s.loose,s.res=keep; return dict(chi=c,th=r[0],tc=r[1],state=new,places=S.uf.copy(),se=s.se.copy())
def explain(s,law,th,tc,offs,log=print,top=16,most=3,enough=1.15,free=True,joints=None,other=0):
    """one supposition after another, until the whole comes out; -> what was concluded, and how sure"""
    told=[]; acts=[]; root=(list(s.extra),list(s.loose),s.res.copy(),th,tc); N=s.y.size; joints=[j for j in range(s.w.J*s.w.d) if j in set(s.w.free)] if joints is None else joints; r0=suppose(s,law,th,tc,("nothing",),free); chi=r0["chi"]; th,tc=r0["th"],r0["tc"]; s.rivals=[]
    for step in range(most):
        if chi<enough**2*N: break
        before=dict(extra=list(s.extra),loose=list(s.loose),res=s.res.copy(),th=th,tc=tc); C=suspects(s,law,th,tc,offs,joints); kinds={}; short=[]
        for c in C: # the best few, but some of every level
            n=c[2][0]
            if n!="nothing" and (len(short)<top or kinds.get(n,0)<2): short.append(c); kinds[n]=kinds.get(n,0)+1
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
def settle(c,law,th,tc,told,log=print,most=3,sure=.95,rng=None):
    """while the last conclusion has rivals that are as good: put an instrument where they disagree (rng: anywhere), and judge them again"""
    s=c.s; asked=[]; t0,b=s.at_step; free=np.ones(len(th),bool)
    if float(np.sqrt(s.chi_last/s.y.size))>1.35: s.rivals=[(min(p,.5),)+tuple(q) for p,*q in s.rivals]; return th,tc,told,asked # the whole still does not come out: nothing is certain
    while s.rivals[0][0]<sure and len(asked)<most:
        among=np.array([j for j in s.w.free if j not in set(s.at)]); j,apart=look_next(s,among); 
        if rng is not None: j=int(rng.choice(among))
        elif apart<1.5: break
        see(c,j); asked.append(j); R=[]
        for p,n,what,_ in s.rivals:
            if p<1e-4: continue
            s.extra,s.loose,s.res=list(b["extra"]),list(b["loose"]),b["res"].copy(); r=suppose(s,law,b["th"],b["tc"],what,True)
            if r: R.append((r["chi"],n,what,r))
        R.sort(key=lambda q:q[0]); p=np.exp(-.5*(np.array([q[0] for q in R])-R[0][0])); p/=p.sum(); s.rivals=[(float(x),q[1],q[2],q[3]["places"]) for x,q in zip(p,R)]; q=R[0]; s.extra,s.loose,s.res=q[3]["state"]; th,tc=q[3]["th"],q[3]["tc"]; told=t0+[(q[1],q[2][0],q[2][1] if q[2][0]!="load" else None,float(q[2][2]) if q[2][0] in("part","new") else float(tc[-1]),float(p[0]))]; log(f"  one more instrument, at place {j} (rivals {apart:.0f} times the noise apart there): {q[1]} (sure {p[0]:.2f})")
    return th,tc,told,asked
def comprehend(c,seed=0,log=print,most=3):
    """the whole and its parts at once: a law for the parts; if the whole still does not come out, first ask whether the map is wrong somewhere under the simplest law, and only then allow a richer law.
    When one road ends short, another beginning is tried: other first suspicions, and with nothing of the whole left open beforehand"""
    s=c.s; t=time.process_time(); o=study(s,seed,log=log,off=c.off); c.net=s.net; c.netstate=(list(s.extra),[],s.res0.copy(),s.netcoord); best=(o[0],o,(s.extra,s.loose,s.res),s.coord,list(s.told),[])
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
    if t2 and o[0]<1.3: s.rivals,s.at_step=riv; th,tc,t2,c.asked_more=settle(c,o[1],o[2],o[3],t2,log=log,sure=.999); o=(o[0],o[1],th,tc)
    c.law=o; c.cpu=time.process_time()-t; c.told=t1+t2; return o

def recall(c,K0,log=print,most=4):
    """first try what was learned from another system of the same kind: its law with only the scale left open. If the whole comes out, perhaps with a mistake of the map, there is little to learn anew;
    if it nearly does, the law is adjusted from where it stands"""
    s=c.s; t0=time.process_time(); d=len(K0["names"]); L=len(s.y); s.f1=float(np.abs(s.w.load).sum(-1).sum(-1).max()/np.sqrt(s.w.E)); co=s.coord; shift=np.r_[np.log(s.f1/K0["f1"]),np.log(s.X).mean(0)-np.array(K0["mu"])]; th=np.array(K0["law"]) # the same law in the units of this whole
    for i in range(0,len(th),1+d): th[i]+=shift@th[i+1:i+1+d]
    F=Form((lambda x,t:t[0]+x@t[1:]) if len(th)==1+d else (lambda x,t:np.logaddexp(t[0]+x@t[1:1+d],np.clip(t[1+d]+x@t[2+d:],-50,50))),th,K0["form"]); scale=np.arange(len(th))%(1+d)==0; a=np.zeros(0); wide=None
    if K0["coord"] in("Shifted","Power"): wide=Shifted(co.lo,co.hi); a=np.array(K0["whole"][:1]+([K0["whole"][1]*(K0["hi"]-K0["lo"])/(co.hi-co.lo)] if K0["coord"]=="Shifted" else [0.])); fx=Fixed(lambda p:wide(p,a))
    elif K0.get("zero"): wide=Shifted(co.lo,co.hi); a=np.array([K0["zero"],0.]); fx=Fixed(lambda p:wide(p,a))
    else: fx=co
    best=None
    s.extra,s.loose,s.res,s.coord=[],[],s.res0.copy(),fx; f=s.fit(F,th,np.zeros(0),20,free=scale) # does it fit as it is, or with the law moved a little, and nothing wrong with the map?
    if f and f[2]<4:
        if wide is not None: s.coord=wide
        f2=s.fit(F,f[0],a if wide is not None else np.zeros(0),40)
        if f2 and f2[2]<1.25: c.law=(f2[2],F,f2[0],f2[1]); c.told=[]; c.asked_more=[]; c.cpu=time.process_time()-t0; return True
    for other,open_ in((0,True),(1,True),(0,False),(1,False)): # what concerns the whole stays open while its parts are suspected
        s.extra,s.loose,s.res,s.coord=[P for _,P in c.off] if open_ else [],[],s.res0.copy(),fx; r=explain(s,F,th,np.zeros(len(s.extra)),[] if open_ else c.off,log=log,most=most,free=scale,other=other)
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
    if m<1.3 and r["told"] and s.rivals and s.coord is fx: t2,tc,told,c.asked_more=settle(c,F,r["th"],r["tc"],r["told"],log=log,sure=.999); r=dict(told=told,miss=m,th=t2,tc=tc)
    c.law=(m,F,r["th"],r["tc"]); c.told=r["told"]; c.cpu=time.process_time()-t0; return m<1.3
class Fixed(Same):
    def __init__(s,f): s.f=f
    def __call__(s,p,t): return s.f(p)
