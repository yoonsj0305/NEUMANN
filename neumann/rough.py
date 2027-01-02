"""Rows with scatter. No relation closes any more, so nothing can be read off exactly; but what is a law stays the same: a few words that leave nothing that could still be foretold.
Sizes first, then the answer said in several ways (as it is, squared, turned over, as a size) as a sum of the fewest terms that the scatter asks for, and at last all numbers settled on the rows themselves."""
import time,math,itertools,numpy as np
from store import value,fit,num,nmse
from words import dress,taken,places,foretold
from terms import few,hopeful,nudged,sharpened,missed,bare,told
from sayings import vocabulary,learned,Tongue,simpler
from apart import first,builds,children,joined
from met import recall,same,own,told as rowed
from axiom import first_of_all,came_true,search_pays,MOST,said_at; from one import price
from sayings import summed
def library(X,words,most=1400):
    """terms: products of powers of up to three quantities, and a word about one or two of them times something plain"""
    d=X.shape[1]; deep=4 if d<4 else 3 if d<6 else 2; o=[]
    for e in itertools.product(range(-2,4),repeat=d) if d<7 else (tuple(int(i==j)*a+int(i==k)*b for i in range(d)) for j in range(d) for k in range(j,d) for a in(-1,1,2) for b in(-1,0,1)):
        if sum(map(abs,e))>deep or sum(v!=0 for v in e)>3: continue
        f,t=taken(X,e,{}); o.append((t or "1.0",f,sum(map(abs,e))+1))
    seen=set(); o=[z for z in sorted(o,key=lambda z:z[2]) if not(z[0] in seen or seen.add(z[0]))]; plain=[z for z in o if z[2]<=(3 if d<5 else 2)]
    if d>1: o+=[(f"x{i} x{j} -1.0 * + sq",(X[:,i]-X[:,j])**2,3) for i in range(d) for j in range(i+1,d)]+[(f"x{i} x{j} -1.0 * + sq x{k} {w_} *",(X[:,i]-X[:,j])**2*v_,5) for i in range(d) for j in range(i+1,d) for k in range(d) if k not in(i,j) and d<5 for w_,v_ in(("sq inv",1/X[:,k]**2),("inv",1/X[:,k]))] # how far apart two of them are
    for w in words:
        for h,q in places(X):
            if "inv" in h and "exp" not in w: continue
            v=value(q[:,None],w.replace("{}","x0")); s=np.abs(q).max()
            if not np.all(np.isfinite(v)) or s>60 and "exp" not in w or np.ptp(v)<1e-3*np.abs(v).max() or np.abs(v).max()>1e6*(np.median(np.abs(v))+1e-300): continue
            for t,f,k in plain: o.append((w.replace("{}",h)+("" if t=="1.0" else f" {t} *"),v*f,k+2+len(h.split())//2))
    o=[z for z in o if np.all(np.isfinite(z[1])) and np.abs(z[1]).max()<1e9*(np.median(np.abs(z[1]))+1e-300)]; return o[:most]
def fewest(L,T,w,n,most=4,keep=6,some=None):
    """the best sums of one, two, three, four terms -> [(misses, which, how much)]. some: terms of which there may be at most two, and never they alone"""
    A=np.stack([v for _,v,_ in L],1)*w[:,None]; y=T*w; z=np.linalg.norm(A,axis=0)+1e-300; A=A/z; G=A.T@A; g=A.T@y; yy=float(y@y); m=len(L); o=[]
    def put(S): b=np.linalg.lstsq(A[:,S],y,rcond=1e-10)[0]; o.append((float(np.mean((A[:,S]@b-y)**2)),list(S),b/z[S]))
    one=np.argsort(-g*g)[:keep]; [put([int(i)]) for i in one]
    if m<2: return o
    D=1-G*G; W=np.where(D>1e-6,(g[:,None]**2+g[None]**2-2*g[:,None]*g[None]*G)/np.maximum(D,1e-6),0); W[np.tril_indices(m)]=0; top=24
    if some is not None: W[np.ix_(some,some)]=0; top=60
    ban=lambda S,h:np.where(some,-1,h) if some is not None and sum(some[i] for i in S)>1 else h
    at=np.argpartition(-W.ravel(),min(top,W.size-1))[:top]; P=[[int(i),int(j)] for i,j in zip(*np.unravel_index(at,W.shape))]; [put(S) for S in P[:keep]]; S_=P
    for k in range(3,most+1): # one more, and then whichever of them can be exchanged for a better one
        N=[]
        for S in S_[:top//2]:
            U=np.linalg.qr(A[:,S])[0]; r=y-U@(U.T@y); B=A-U@(U.T@A); q=(B*B).sum(0); h=np.where(q>1e-6,(r@B)**2/np.maximum(q,1e-6),0)
            h=ban(S,h)
            for i in np.argsort(-h)[:2]: N.append((float(r@r-h[i]),sorted(S+[int(i)])))
        N.sort(); best=N[0][1] if N else None
        for _ in range(2):
            for i in range(k):
                R=best[:i]+best[i+1:]; U=np.linalg.qr(A[:,R])[0]; r=y-U@(U.T@y); B=A-U@(U.T@A); q=(B*B).sum(0); h=np.where(q>1e-6,(r@B)**2/np.maximum(q,1e-6),0); best=sorted(R+[int(np.argmax(ban(R,h)))])
        N.insert(0,(0.,best)); S_=[s for _,s in N]; done=[]
        for S in S_[:3 if some is None else 24]:
            if S not in done and len(set(S))==k: put(S); done.append(S)
    return o
def every(A,y,sets):
    """least squares for very many small choices of columns at once -> misses, how much of each"""
    z=np.linalg.norm(A,axis=0)+1e-300; B=A/z; G=B.T@B; g=B.T@y; S=np.array(sets); H=G[S[:,:,None],S[:,None,:]]+1e-11*np.eye(S.shape[1]); h=g[S]; b=np.linalg.solve(H,h[...,None])[...,0]; return (float(y@y)-(h*b).sum(1))/len(y),b/z[S]
def shares(X,Y,L,most=4):
    """the answer as a share of two sums, every choice of a few plain terms -> candidates, best first"""
    L=L[:15]; m=len(L); y=Y/(np.std(Y)+1e-300); V=np.stack([v for _,v,_ in L],1); below=[i for i in range(m) if L[i][0]!="1.0"][:9]; A=np.c_[V,-y[:,None]*V]; O=[]
    for nd in(1,2):
        for nn in range(1,most+1):
            sets=[n_+tuple(m+j for j in d_) for d_ in itertools.combinations(below,nd) for n_ in itertools.combinations(range(m),nn)]; sets=sets[:24000]; e,b=every(A,y,sets); D=[]
            for i in np.argsort(e)[:60]:
                N=A[:,list(sets[i][:nn])]@b[i][:nn]; q=1+V[:,[j-m for j in sets[i][nn:]]]@b[i][nn:]
                if np.median(q)<=0: continue
                r=np.abs(N/np.where(q==0,1e-9,q)-y); D.append((float(np.mean(np.minimum(r,1)**2)),i)) # judged on the answer itself, not on the answer times what stands below it
            for f,i in sorted(D)[:2]: O.append((len(y)/8*math.log(f+1e-7)+1.5*(nn+nd)+.3*sum(L[j%m][2] for j in sets[i]),[(L[j][0],float(c*np.std(Y))) for j,c in zip(sets[i][:nn],b[i][:nn])],[(L[j-m][0],float(c)) for j,c in zip(sets[i][nn:],b[i][nn:])]))
    plus=lambda T:" ".join(f"{t} {c!r} *"+(" +" if j else "") for j,(t,c) in enumerate(T)); return [dict(kind="share",e=f"{plus(N)} {plus(D)} 1.0 + inv *",top=([t for t,_ in N],np.array([c for _,c in N]))) for _,N,D in sorted(O,key=lambda o:o[0])]
def ways(Y,big):
    """how the answer may be said: itself, squared, turned over, as a size -> (T, slope, how to say it back)"""
    s=float(np.sign(np.median(Y))); a=np.abs(Y)+1e-300; s=float(np.sign(np.median(Y[big]))); one=np.mean(np.sign(Y[big])==s)>.98; o=[("as it is",Y,np.ones(len(Y)),lambda e:e,1)]
    o.append(("turned over",1/np.where(Y==0,1e-300,Y),1/a**2,lambda e:f"{e} inv",2))
    if one: o+=[("its square",a*a,2*a,lambda e:f"{e} abs sqrt {s!r} *",2),("one over its square",a**-2,2*a**-3,lambda e:f"{e} abs sqrt inv {s!r} *",3),("its size",np.log(a),1/a,lambda e:f"{e} exp {s!r} *",2)]
    return o
def above(X,Y,fine):
    """rows whose answer is more than scatter. They are chosen by what a rough guess says of their size, not by the answer itself: otherwise the choice would bend what is read from them"""
    u=np.log(np.abs(X)+1e-300); m,s=u[fine].mean(0),u[fine].std(0)+1e-12; z=(u-m)/s; g=np.sign(X)*(X.min(0)<0); d=X.shape[1]; a=np.abs(Y); L=np.log(a+1e-300); B=np.c_[tuple([np.ones(len(Y)),z,z*z]+[z[:,i]*z[:,j] for i in range(d) for j in range(i+1,d)]+[g[:,i]*g[:,j] for i in range(d) for j in range(i+1,d) if X[:,i].min()<0 and X[:,j].min()<0])]; o=[fine]; k=fine&(a>=np.quantile(a[fine],.5))
    s0=0.
    for _ in range(4):
        if k.sum()<3*B.shape[1]: break
        p=B@np.linalg.lstsq(B[k],L[k],rcond=None)[0]; i=np.argsort(p[fine])[:max(30,int(.04*fine.sum()))]; s0=1.48*np.median(a[fine][i]); k=fine&(p>math.log(6*s0+1e-300))&(a>s0)
        if k.sum()<150: k=fine&(p>=np.quantile(p[fine],max(0,1-300/fine.sum())))&(a>s0)
    above.scatter=float(s0)
    if k.sum()>=150: o.append(k)
    k2=fine&(p>=np.quantile(p[fine],.97 if fine.sum()>6000 else .9)); return o+([k2] if k2.sum()>=150 else [])
def overlaid(X,Y,store,sec=6.,seed=0,log=None,full=False,w0=None,depth=0,free=False,search=False):
    """the law of an answer that stands beside its quantities, read as the law of a change is read (moving.py): the same network and the same memory say what may stand in it, a few likely terms first and more only when those leave something that could still be foretold. The sum may be the answer itself, its size, the answer turned over, or its square. When the first glance does not do, the whole is taken apart (apart.py) and each part is read in the same way, as a smaller question of its own -> [(hidden rows missed, formula, what is left)]"""
    from moving import offered,worthwhile,worth,tongue_cost; from sense import feel; t0=time.process_time(); late=lambda q=1.:time.process_time()-t0>q*sec; g_=np.random.default_rng(seed); n,d=X.shape; o=g_.permutation(n); hi,tr=o[:max(40,n//5)],o[max(40,n//5):][:1600]; Xt,Yt=X[tr],Y[tr]; seen_=None if w0 is not None else first(X,Y,seed=seed); m0=1. if w0 is None else float(np.median(w0)); sg=seen_[2] if seen_ else 1/m0; w0=np.ones(n) if w0 is None else np.clip(w0/m0,.05,20.); wt=w0[tr]; vy=float(np.average((Y[hi]-np.average(Y[hi],weights=w0[hi]**2))**2,weights=w0[hi]**2))+1e-300; C=[]; s=float(np.sign(np.median(Yt))); one=np.mean(np.sign(Yt)==s)>.995; a=np.abs(Yt)+1e-300; sense=feel(store); tongue=sense.t; ln=.75*math.log(len(tr))
    W=[(Yt,np.ones(len(Yt)),None,1.)]+[(Yt*Xt[:,j],1/(np.abs(Xt[:,j])+.1*np.median(np.abs(Xt[:,j]))+1e-300),j,1.5) for j in range(d) if d>1]+[(Yt,np.ones(len(Yt)),lambda e:e,0.)]+([(np.log(a),a,lambda e:f"{e} exp {s!r} *",2.),(1/Yt,a*a,lambda e:f"{e} inv",2.),(a*a,.5/a,lambda e:f"{e} abs sqrt {s!r} *",2.)] if one else [])+([(np.exp(Yt-Yt.max()),np.exp(-np.maximum(Yt-Yt.max(),-12.)),lambda e,k=float(Yt.max()):f"{e} abs log {k!r} +",3.)] if np.ptp(Yt)<14 else [])
    miss=lambda e:(lambda p:float(np.mean((p-Yt)**2*wt**2)) if np.all(np.isfinite(p)) else np.inf)(value(Xt,e)); best=None; out=[]; own__=f"x{d} "; plain_=lambda e:own(e)<4; was=None; spent=[0.]*5; tick=t0; told_=lambda z,f:z<.045 and f<(1.35 if depth<1 else 1.6)*sg*sg or z<.25 and f<1.1*sg*sg; fits_=lambda f:missed(len(Yt)*f/(sg*sg),len(Yt)); out=[]; own__=f"x{d} "
    for f,e in same(Xt,Yt[:,None],store,True) if depth<1 else []: # just this was met before: then there is nothing to find out
        e=e[0]; f=miss(e)
        if f<1.5*sg*sg: f,e=fit(Xt,Yt,e,40,wt); f=miss(e); z=left(X,Y,e,w0); C.append((fits_(f)+math.log(1+len(store.facts["sayings"])),f,e))
        if C and told_(z,f): p=value(X[hi],e); overlaid.depth=dict(wide=0,spent=[time.process_time()-t0]+[0.]*4,scatter=sg); return [(float(np.mean((p-Y[hi])**2))/vy,e,min(z,.04))]
    G=[]; took=None # what tells the rows so far: (price of saying it, formula, what it left, its coordinates)
    for wide_ in range(4) if d<7 and not search else (): # all laws it knows have one thing in common: has this one, too? And if not in what was met so far, then in something a little wider?
        new=False
        for v_,f,e,T_ in first_of_all(Xt,Yt,sg/wt,store,log,wide_):
            g,e_=fit(X,Y,e,30,w0); e_=e_ if np.isfinite(g) else e; z=left(X,Y,e_,w0); f=miss(e_)
            if log: log(f"    as one relation{['',' of fewer quantities',' behind a veil',' in a wider language'][wide_]} {f/sg/sg:.2f} left {z:.2f} price {v_:.0f} {e_[:130]}  {time.process_time()-t0:.2f}s")
            if f<1.35*sg*sg and z<.045 or z<.2 and f<1.1*sg*sg: new=new or not G or v_<min(G)[0]; G.append((v_,e_,z,T_)); break
            if np.isfinite(f): C.append((fits_(f)+v_*0+ln*own(e_),f,e_))
        if store: came_true(store,new) # counted; each way has an account of its own
        if G and min(G)[0]-.5*min(MOST,len(Yt))<price(min(MOST,len(Yt)),d)*(d+5): break # it is plain: nothing plainer is looked for
    if G:
        v_,e_,z,T_=min(G); p=value(X[hi],e_); t_=time.process_time()-t0; plain__=v_-.5*min(MOST,len(Yt))<price(min(MOST,len(Yt)),d)*(d+5); better=False
        if not plain__ and depth<1 and (full or search_pays(store)): # it is told, but at length: as long as searching pays, is there a shorter law?
            r=overlaid(X,Y,store,.7*sec,seed,log,full,None,0,free,True)[:1]; w=overlaid.depth; better=bool(r and r[0][2]<.045 and said_at(X,Y,r[0][1],sg)<said_at(X,Y,e_,sg)-1)
            if better: overlaid.depth=dict(w,after=True,spent=[t_+w["spent"][0]]+list(w["spent"][1:])); return r
            t_=time.process_time()-t0
        overlaid.depth=dict(wide=0,spent=[t_]+[0.]*4,scatter=sg,after=not plain__ and t_>0 and depth<1 and bool(full or search_pays(store)),better=better,one=T_,inner=T_ if isinstance(T_,str) else None); return [(float(np.mean((p-Y[hi])**2))/vy,e_,min(z,.04))]
    if depth<1 and store and (store.facts.get("axioms") or {}).get("tries"):
        came_true(store,False)
        if not full and not search_pays(store): overlaid.depth=dict(wide=0,spent=[time.process_time()-t0]+[0.]*4,scatter=sg,enough=True); return [(lambda p,z:(float(np.mean(((p-Y[hi])*w0[hi])**2)/np.mean(w0[hi]**2))/vy if np.all(np.isfinite(p)) else np.inf,e,max(z,.05)))(value(X[hi],e),left(X,Y,e,w0)) for _,f,e in sorted(C)[:1]]
        after=True
    else: after=False
    L_=recall(Xt,Yt,wt,store,lambda f,e,k:fits_(f)+ln*own(e)+math.log(1+len(store.facts["forms"])/k)-ln*free,free); C+=[z[:3] for z in L_]
    parted=False
    for wide in range(4):
        if C and not wide: # what was met before may already say it all
            b=min(C); best=(left(X,Y,b[2],w0),b[2],b[1])
            if log: log(f"    recalled {b[1]/sg/sg:.2f} left {best[0]:.2f} {b[2][:110]}  {time.process_time()-t0:.2f}s")
            if told_(best[0],best[2]) and (plain_(best[1]) or L_ and len(L_[0][3]["seen"])>1): break
        for T,w,back_,extra in W:
            if late(): break
            if type(back_)==int and wide!=1: continue
            own_y=back_ is None or type(back_)==int
            w=np.minimum(w,20*np.median(w))*wt; w=w/np.sqrt(np.mean((T*w)**2))*1e7 # how large the scatter is nobody knows: only shares of it count
            V,c_=offered(Xt,sense,None,[0],*[(None,False),(70,False),(240,True),(700,True)][wide],T[:,None],[d])
            cost=c_[:,0]+ln*(1+np.array([k for *_,k in V]))
            if own_y: # the answer may stand in its own law: y = N - y D, or y x = N - y D; a share of two sums
                I=[i for i in np.argsort(cost,kind="stable") if V[i][3]==0 and V[i][0]!=("1.0" if back_ is None else f"x{back_}")][:40]; cost=np.r_[cost,cost[I]]; V=V+[(f"x{d} {V[i][0]} *",Yt*V[i][1],V[i][2],0) for i in I]
            sh={}; shape=[sh.setdefault(bare(e),len(sh)) for e,_,_,_ in V]; y=T*w; A=np.stack([v for _,v,_,_ in V],1)*w[:,None]; q=few(A,y,cost,shape,light=wide<1)
            if wide<1: q=[(v,f,[(V[i][0],float(b_)) for i,b_ in zip(S_,b)]) for v,f,S_,b in sorted(q,key=lambda z:z[0])]
            else: W_,N_,own_=nudged(V,Xt); q=sharpened(q+hopeful(A,N_*w[:,None],own_,W_,y,cost,shape),V,d+1,lambda U,th:np.stack([value(np.c_[Xt,Yt,np.tile(th,(len(Xt),1))],u) for u in U],1)*w[:,None],y,cost)
            def weigh(c): # a candidate, its numbers settled on the rows themselves, and all it costs to say
                plus=lambda c:" ".join(f"{t} {b!r} *"+(" +" if i else "") for i,(t,b) in enumerate(c)) or "0.0"
                if own_y: D_=[(t[len(own__):-2],-b) for t,b in c if t.startswith(own__)]; e=plus([z for z in c if not z[0].startswith(own__)])+(f" {'1.0' if back_ is None else f'x{back_}'} {plus(D_)} + inv *" if D_ else "" if back_ is None else f" x{back_} inv *")
                else: e=back_(plus(c))
                f,g=fit(Xt,Yt,e,80,wt); f=miss(g); k=sum(1 for t in e.split() if num.match(t) and t not in("1.0","-1.0")); return (fits_(f)+extra+ln*k+worth(c,V,tongue) if np.isfinite(f) else np.inf,f,g,c)
            R=sorted([weigh(z[2]) for z in q[:4 if wide<1 else 7] if z[2]],key=lambda z:z[0])
            for z in R[:2 if wide<1 else 3]: # nothing stays that nobody misses: whole terms, and numbers that may as well be plain
                while not late():
                    c=z[3]; O=[weigh(c[:i]+c[i+1:]) for i in range(len(c)) if len(c)>1]+[weigh(c[:i]+[(a_,b*v) for a_,v in s_]+c[i+1:]) for i,(t,b) in enumerate(c) for s_ in simpler(t)]; O=[o_ for o_ in O if o_[0]<z[0]]
                    if not O: break
                    z=min(O,key=lambda o_:o_[0])
                R.append(z)
            C+=[z[:3] for z in R if np.isfinite(z[0])]
        if C:
            b=min(C)
            if log: log(f"    {wide} {b[0]:.0f} {b[1]/sg/sg:.2f} {b[2][:150]}  {time.process_time()-t0:.2f}s")
            if best is None or b[2]!=best[1]: best=(left(X,Y,b[2],w0),b[2],b[1])
        if not wide and d>1 and depth<3 and not(best and told_(best[0],best[2]) and plain_(best[1])): # the whole before its parts
            seen_=seen_ or first(X,Y,w0,seed=seed)
            B_=builds(X,Y,w0,seen_)[:2]
            for v,way,G,B in B_:
                E=[]; L=[]; words=0.; P__=[]
                for g,T,s_ in children(X,Y,sg/w0,way,B):
                    k=np.isfinite(T)&(s_<.2*np.median(np.abs(T[np.isfinite(T)])))
                    if k.sum()<60: break
                    r=overlaid(X[k][:,list(g)],T[k],store,max(.3,.4*(sec-(time.process_time()-t0))),seed,log and (lambda s:log("      "+s)),full,1/s_[k],depth+1,way=="+")
                    if not r: break
                    E.append(" ".join(f"x{g[int(t[1:])]}" if t[0]=="x" and t[1:].isdigit() else t for t in r[0][1].split())); L.append(r[0][2]); P__.append(plain_(r[0][1])); words+=tongue_cost(r[0][1],tongue)
                if log: log(f"    {way} {G} likelier by {v:.0f}: {[round(z,2) for z in L]} {[z[:60] for z in E]}")
                if len(E)<len(G): continue
                e=" ".join(E[:1]+[z+" "+way for z in E[1:]]); f,e=fit(Xt,Yt,e,150,wt)
                if way=="+": # of what stands apart from everything there is one at most
                    try: P_=summed(e); k_=P_.pop((),0.); f,e=min([fit(Xt,Yt,z,150,wt) for z in ((rowed(P_)+f" {k_!r} +",rowed(P_)) if P_ else (repr(float(k_)),))],key=lambda z:fits_(miss(z[1]))+ln*own(z[1]))
                    except Exception: pass
                if np.isfinite(f):
                    C.append((fits_(miss(e))+words+sum(1 for t in e.split() if num.match(t) and t not in("1.0","-1.0"))*ln,miss(e),e)); z=left(X,Y,e,w0)
                    if best is None or C[-1][0]==min(C)[0]: best=(z,e,C[-1][1])
                    if told_(z,C[-1][1]): parted=all(P__); break # each part is plainly said: then so is the whole
            if not(best and told_(best[0],best[2]) and(plain_(best[1]) or depth)): # and what acts only together, as one thing
                for v,i,j,u,U in joined(X,Y,w0,seen_)[:2]:
                    if late(.7) or v<max([3.]+[b[0] for b in B_]): break
                    K_=[k for k in range(d) if k not in(i,j)]; r=overlaid(np.c_[X[:,K_],U],Y,store,max(.3,.45*(sec-(time.process_time()-t0))),seed,log and (lambda s:log("      "+s)),full,w0/sg,depth+1,free)
                    if not r: continue
                    e=" ".join((u if int(t[1:])==len(K_) else f"x{K_[int(t[1:])]}") if t[0]=="x" and t[1:].isdigit() else t for t in r[0][1].split()); f,e=fit(Xt,Yt,e,150,wt); z=left(X,Y,e,w0); f=miss(e)
                    if log: log(f"    one thing: {u} likelier by {v:.0f}: {z:.2f} {f/sg/sg:.2f} {e[:110]}")
                    if np.isfinite(f):
                        C.append((fits_(f)+sum(1 for t in e.split() if num.match(t) and t not in("1.0","-1.0"))*ln+tongue_cost(r[0][1],tongue)+math.log(d*d*2),f,e))
                        if best is None or C[-1][0]==min(C)[0]: best=(z,e,f)
                        if told_(z,f): parted=plain_(r[0][1]); break
        q_=time.process_time(); spent[wide]+=q_-tick; tick=q_
        if best and told_(best[0],best[2]) and (plain_(best[1]) or parted and best[1]==C[-1][2] or was and min(C)[0]>was-3) or late(.6) or wide<3 and not(full or worthwhile(store,wide+1,sec,"depths of tables")): break
        was=min(C)[0] if C else None # what tells it all, but in many words, has to stand one more look
    for s_,f,e in sorted(C)[:3]:
        e=plainer(e,Xt,Yt,wt); p=value(X[hi],e); v=float(np.mean(((p-Y[hi])*w0[hi])**2)/np.mean(w0[hi]**2)) if np.all(np.isfinite(p)) else np.inf; z=left(X,Y,e,w0); out.append((v/vy,e,min(z,.04) if told_(z,miss(e)) else max(z,.05)))
    overlaid.depth=dict(wide=wide,spent=spent,scatter=sg,after=after); return out
def cost_of(t,V):
    D=cost_of.__dict__.setdefault("memo",{}); 
    if D.get("V") is not V: D.clear(); D["V"]=V; D["c"]={}; [D["c"].setdefault(bare(e),v) for e,_,v,_ in V]
    return D["c"].get(bare(t),8.)
def rough(X,Y,words,sec=6.,seed=0,log=None):
    """-> [(hidden rows missed, formula, whether anything is left in what it leaves)], plainest good one first"""
    t0=time.process_time(); r_=np.random.default_rng(seed); n,d=X.shape; o=r_.permutation(n); hi,tr=o[:max(40,n//5)],o[max(40,n//5):]; z_=np.argsort(-np.abs(Y[tr])); tr=np.unique(np.r_[tr[:2400],tr[z_[:600]]]); Xt,Yt=X[tr],Y[tr]; vy=float(np.var(Y[hi]))+1e-300; C={}; k=np.abs(Yt)>=np.quantile(np.abs(Yt),.4); sig=None
    opts=[]; above.scatter=None; fine=np.ones(n,bool); fine[hi]=False
    for k in above(X,Y,fine) if d>1 else []:
        for D in dress(X[k],Y[k]) if k.sum()>=150 else []: opts+=[D] if D not in opts and (any(D[0]) or D[1]) else []
    scatter=above.scatter
    for P,W,S in opts[:4]: # what is left may have a factor of its own; and what looked like a power may be a wave
        if len(S)>1:
            for k in above(X[:,S],Y/taken(X,P,W)[0],fine)[1:]:
                for P2,W2,S2 in dress(X[k][:,S],(Y/taken(X,P,W)[0])[k]):
                    Q=list(P); [Q.__setitem__(S[j],v) for j,v in enumerate(P2) if v]; D=(Q,{**W,**{(w,S[j]):p for (w,j),p in W2.items()}},[S[j] for j in S2]); opts+=[D] if D not in opts else []
    for P,W,S in opts[:4]:
        for j in range(d):
            if P[j] and 1.5<np.abs(X[:,j]).max()<60: D=([0. if i==j else v for i,v in enumerate(P)],W,sorted(set(S)|{j})); opts+=[D] if D not in opts else []
    opts=[D for D in opts if all(abs(p)<6 for p in D[1].values())][:9]
    opts.append(([0.]*d,{},list(range(d))))
    def judge(e): p=value(X[hi],e); return float(np.mean((p-Y[hi])**2)) if np.all(np.isfinite(p)) else np.inf
    def offer(e,cost):
        nonlocal sig
        sh=" ".join("#" if num.match(t) else t for t in e.split())
        if sh in C: return
        f,g=fit(Xt,Yt,e,60); v=judge(g); C[sh]=(v,cost,g)
        if np.isfinite(v): sig=min(sig or np.inf,math.sqrt(v))
    for P,W,S in opts:
        if time.process_time()-t0>sec: break
        fr,h=taken(Xt,P,W); 
        with np.errstate(all="ignore"): Y1=Yt/fr
        size=sum(p!=0 for p in P)+2*len(W); say_=lambda e,b:(lambda q:f"{q} {h} *" if h else q)(b(" ".join(f"x{S[int(t[1:])]}" if t[0]=="x" and t[1:].isdigit() else t for t in e.split())))
        if not S: offer(say_(f"{float(Yt@fr/(fr@fr))!r} 1.0 *",lambda e:e),size); continue
        Q=Xt[:,S]; L=library(Q,words)
        def share(near,w): # a share of two sums: y = N - y D
            y=Y1[near]; low=[(t,v[near],c) for t,v,c in L if c<=(5 if len(S)<5 else 3) and not ('sin' in t.split() or 'exp' in t.split())]; o=[(t,v,c) for t,v,c in low]+[(("/",t),-y*v,c+1) for t,v,c in low if t!="1.0"]; F=fewest(o,y,w,len(y),most=5,some=np.array([not isinstance(t,str) for t,_,_ in o])); m0=min(f for f,_,_ in F)+1e-300
            def real(z): # judged on the answer itself, not on the answer times what stands below it
                N=sum((c*o[i][1] for i,c in zip(z[1],z[2]) if isinstance(o[i][0],str)),0.); D=1-sum((c*o[i][1]/y for i,c in zip(z[1],z[2]) if not isinstance(o[i][0],str)),0.)*1.
                with np.errstate(all="ignore"): q=(N/D-y)*w; q=np.where(np.isfinite(q),q,1e30)
                return float(np.quantile(q*q,.9))
            y=np.where(y==0,1e-300,y); F=[(real(z),z[1],z[2]) for z in F]; m0=min(f for f,_,_ in F)+1e-300
            for f,I,b in sorted(F,key=lambda z:len(y)/2*math.log(z[0]/m0+1e-12)+math.log(len(y))*len(z[1]))[:3]:
                N=[(o[i][0],float(c)) for i,c in zip(I,b) if isinstance(o[i][0],str)]; D=[(o[i][0][1],float(c)) for i,c in zip(I,b) if not isinstance(o[i][0],str)]; plus=lambda T:" ".join(f"{t} {c!r} *"+(" +" if j else "") for j,(t,c) in enumerate(T))
                if log: log(f"      share {f/m0:.2f} {N} / {D}")
                if N and D: offer(say_(f"{plus(N)} {plus(D)} 1.0 + inv *",lambda e:e),size+3+sum(o[i][2] for i in I)+len(I))
        for nm,T,g,back,more in ways(Y1,np.abs(Yt)>=np.quantile(np.abs(Yt),.7)):
            if time.process_time()-t0>sec: break
            s_=min(v for v in (sig,scatter,.05*float(np.std(Yt))) if v is not None); near=np.isfinite(T)&np.isfinite(g)&(np.abs(Yt)>(0 if nm=="as it is" else 3*s_)) # an answer that is mostly scatter cannot be turned over
            if near.sum()<80: continue
            w=np.abs(fr[near])/(g[near]+1e-300)/np.sqrt(s_**2+(.02*Yt[near])**2); w=w/np.median(w); w=np.minimum(w,np.quantile(w,.999)); L_=[(t,v[near],c) for t,v,c in L]+([(f"x{j} log",np.log(np.abs(Q[near,j])+1e-300),2) for j in range(len(S))] if nm=="its size" else []); F=fewest(L_,T[near],w,near.sum()); m0=min(f for f,_,_ in F)+1e-300
            best=sorted(F,key=lambda z:near.sum()/2*math.log(z[0]/m0+1e-12)+math.log(near.sum())*len(z[1])+.7*sum(L_[i][2] for i in z[1]))[:3]
            for f,I,b in best: offer(say_(" ".join(f"{L_[i][0]} {float(c)!r} *"+(" +" if j else "") for j,(i,c) in enumerate(zip(I,b))),back),size+more+sum(L_[i][2] for i in I)+len(I))
            if nm=="as it is" and len(S)>1: share(near,w)
            if log and best: log(f"      {nm:20s} {S} {h[:30]:30s} {best[0][0]:.1e} {[L_[i][0] for i in best[0][1]]} -> hidden {list(C.values())[-1][0]/vy:.1e}")
    C={k:v for k,v in C.items() if np.isfinite(v[0])}
    if not C: return []
    m=min(v for v,_,_ in C.values()); nh=len(hi); R=sorted(C.values(),key=lambda z:nh/2*math.log(z[0]/m+1e-12)+.5*math.log(nh)*sum(num.match(t) is not None for t in z[2].split())+.7*z[1] if np.isfinite(z[0]) else np.inf)[:4]; out=[]
    for v,c,e in R[:3]:
        e=plainer(e,Xt,Yt); out.append((judge(e)/vy,e,left(X,Y,e)))
    return out
def plain(X,Y):
    """few rough rows, nothing known: the plainest thing they could be saying, chosen anew without each fifth of them -> (share missed on rows left out, formula)"""
    n,d=X.shape; L=library(X,[],most=160)+([(f"x{j} log",np.log(np.abs(X[:,j])+1e-300),3) for j in range(d)] if np.all(X>0) else []); o=np.random.default_rng(0).permutation(n)%5; W=ways(Y,np.ones(n,bool)); s_=.1*np.std(Y)
    def choose(i):
        best=None
        for nm,T,g,back,more in W:
            k=i[np.abs(Y[i])>(0 if nm=="as it is" else s_)]
            if len(k)<max(8,.7*len(i)): continue
            w=1/(g[k]+1e-300); w=np.minimum(w/np.median(w),5.); F=fewest([(t,v[k],c) for t,v,c in L],T[k],w,len(k),most=2)
            for f,I,b in F:
                e=back(" ".join(f"{L[q][0]} {float(c)!r} *"+(" +" if j else "") for j,(q,c) in enumerate(zip(I,b)))); f,e=fit(X[i],Y[i],e,40); c=len(i)/2*math.log(f+1e-300)+math.log(len(i))*len(I)+1.*(sum(L[q][2] for q in I)+more)
                if np.isfinite(f) and (best is None or c<best[0]): best=(c,e)
        return best and best[1]
    p=np.full(n,np.nan)
    for q in range(5):
        e=choose(np.flatnonzero(o!=q))
        if e is None: return 9.,None
        p[o==q]=value(X[o==q],e)
    e=choose(np.arange(n)); return (nmse(p,Y) if np.all(np.isfinite(p)) else 9.),e
def left(X,Y,e,w=1.):
    """can what it leaves still be foretold, anywhere: over all rows, and where the answer is large?"""
    P=value(X,e); r=(Y-P)*w
    if not np.all(np.isfinite(P)): return 1.
    big=np.argsort(-np.abs(P)); n=len(Y); o=[foretold(X,r,k=12,m=2500)]+[foretold(X[i],r[i],k=8,m=2500)-.7/math.sqrt(len(i)) for i in (np.sort(big[:max(120,int(n*q))]) for q in(.5,.12,.03)) if len(i)<n]
    for q in(1.,.12): i=big[:max(120,int(n*q))]; j=i[np.argsort(P[i])]; c=np.convolve(np.sign(r[j]),np.ones(25)/25,"valid"); o.append(float(np.var(c)*25-1)*.12) # does it stay on one side for a while?
    return max(o)
def plainer(e,X,Y,w=None):
    """numbers that the scatter cannot tell from plain ones are plain; terms that nobody misses go"""
    t=e.split(); f0,e=fit(X,Y,e,60,w); t=e.split(); n=len(Y)
    for i,z in enumerate(t):
        if not num.match(z) or i+1>=len(t) or t[i+1]!="^": continue
        for q in (1,2,3):
            u=t[:]; u[i]=repr(round(float(z)*q)/q); f,g=fit(X,Y," ".join(u),60,w)
            if u[i]!=z and value(X,g) is not None and np.mean((value(X," ".join(g.split()[:i]+[u[i]]+g.split()[i+1:]))-Y)**2*(1. if w is None else w*w))*n<f0*n*(1+8/n): t=g.split(); t[i]=u[i]; f0=max(f0,f); break
    return " ".join(t)
