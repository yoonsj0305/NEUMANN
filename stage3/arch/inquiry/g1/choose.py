"""Step 3 (refute by chosen questions) and the ten middle problems a world poses. Same routine for all arms; only the partner differs."""
from learner import *
def agree(a,b):
    c=[u for u in a if u in b]; return (len(c),all(a[u]==b[u] for u in c))
class Chooser:
    def __init__(s,L,S,arm,cpu,pool_n=0,order='least'):
        s.L,s.S,s.arm,s.cpu,s.pool_n=L,S,arm,cpu,pool_n; s.t0=time.process_time(); s.order=order
    def left(s): return s.cpu-(time.process_time()-s.t0)
    def test(s,m):
        """one chosen question round for the candidate m: a new middle place that both sides can show. Returns True if something new was learned"""
        S=s.S; i,ci,j,cj=m[:4]; Gi=S.G[ci[1]][3]; ti=S.full(i,ci)
        if ti is None: return False
        if j is None:                                                            # alone: only its own problem can be asked: ask where the program below is NOT one to one, so the middle can contradict itself, else a new place
            cand=[(0 if (Gi[x] is not None and S.ids.get(Gi[x],-1) in ti) else 1,-len(S.X[x]),x) for x in range(S.nx) if x not in S.data[i] and Gi[x] is not None and x not in s.dead[i,ci]]
            if not cand or len(S.data[i])>=TOTAL: return False
            x=min(cand)[2]; S.ask(i,x); s.dead[i,ci].add(x); S.cnt["chosen questions"]+=1; return True
        Gj=S.G[cj[1]][3]; tj=S.full(j,cj)
        if tj is None: return False
        wi,wj={},{}
        for x in range(S.nx):
            if Gi[x] is not None: wi.setdefault(Gi[x],[]).append(x)
            if Gj[x] is not None: wj.setdefault(Gj[x],[]).append(x)
        best=None
        for u in wi:
            if u not in wj or (u in s.dead[i,ci,j,cj]): continue
            k=S.ids.get(u,-1); a,b=k in ti,k in tj
            if a and b: continue
            xi=[x for x in wi[u] if x not in S.data[i]]; xj=[x for x in wj[u] if x not in S.data[j]]
            if (not a and (not xi or len(S.data[i])>=TOTAL)) or (not b and (not xj or len(S.data[j])>=TOTAL)): continue
            key=(-(len(u)),(not a)+(not b),u)
            if best is None or key<best[0]: best=(key,u,None if a else xi[0],None if b else xj[0])
        if best is None: return False
        _,u,xi,xj=best; s.dead[i,ci,j,cj].add(u)
        if xi is not None: S.ask(i,xi); S.cnt["chosen questions"]+=1
        if xj is not None: S.ask(j,xj); S.cnt["chosen questions"]+=1
        return True
    def run(s):
        S,L,arm=s.S,s.L,s.arm; xs=list(range(FIRST)); s.dead=collections.defaultdict(set); n=S.np
        for i in range(n):
            for x in xs: S.ask(i,x)
        T,C=[],[]
        for i in range(n): a,b=S.tables(i,xs); T.append(a); C.append(b)
        K=S.known(); A=np.concatenate(T); f=[collections.Counter(A[:,u][A[:,u]>=0].tolist()) for u in range(S.nz)]; tot=[sum(c.values()) for c in f]
        def bits(M):
            B=np.zeros(M.shape,np.float32)
            for u in range(S.nz):
                q=np.nonzero(M[:,u]>=0)[0]; B[q,u]=[-math.log2((f[u][v]+1)/(tot[u]+len(f[u])+1)) for v in M[q,u].tolist()]
            return B
        if arm=="R":
            r=np.random.default_rng(1); k=r.integers(0,len(A),200); return dict(arm=arm,chosen=[dict(table=[[S.val[u],S.val[v]] for u,v in enumerate(A[t]) if v>=0],problems=[],shared=0) for t in k],count=dict(S.cnt),cpu=time.process_time()-s.t0,ended="200 drawn at random")
        W=[bits(t) for t in T]; q=[]; s.stat=dict(tables=[len(t) for t in T],bits=[])
        if arm=="D":
            pairs=[(i,j) for i,j in itertools.combinations(range(n),2) if not(i in S.solved and j in S.solved)]; s.need=math.log2(max(2,sum(len(T[i])*len(T[j]) for i,j in pairs)))
            for i,j in pairs:
                o,sc=match(L,S,T[i],T[j],W[i],0.) if len(T[i]) and len(T[j]) else ([],[]); q+=[(-float(b)+s.need,(i,C[i][a],j,C[j][c])) for (a,c),b in zip(o,sc)]; s.stat["bits"].append([i,j,len(o),int(sum(float(b)>=s.need for b in sc))])
        elif arm=="S1":
            for i in range(n):
                if i not in S.solved: q+=[(-float(w.sum())-4*c[3],(i,c,None,None)) for w,c in zip(W[i],C[i])]      # its own confirmations: places seen through more than one input
        else:
            P,size=S.pool(s.pool_n); s.need=math.log2(max(2,sum(len(T[i]) for i in range(n) if i not in S.solved)*len(P)))
            for i in range(n):
                if i not in S.solved and len(T[i]): o,sc=match(L,S,T[i],P,W[i],0.); q+=[(-float(b)+s.need,(i,C[i][a],None,None,("P",int(c)))) for (a,c),b in zip(o,sc)]
            s.P=P; q=sorted((z for z in q if z[0]<=0),key=lambda z:(z[1][1][2]+size[z[1][4][1]],z[0])); q=[(-1e6+k,m) for k,(a,m) in enumerate(q)]      # shortest whole explanation first, after the same cut for chance
        s.first=len(q); s.cut=sum(a>0 for a,_ in q); q=[z for z in q if z[0]<=0]                    # evidence below the number of comparisons made is chance
        if arm=="D":                                                                             # two problems show their common middle only up to steps that can be undone: one candidate for each pair of problems, pairs by their best evidence
            g=collections.defaultdict(list)
            for a,m in q: g[m[0],m[2]].append((a,m))
            f=(lambda z:(z[0],)) if s.order=="evidence" else (lambda z:(z[1][1][2]+z[1][3][2],z[0]))
            q=[]; top=sorted(g.values(),key=lambda l:min(a for a,_ in l))
            for rank,l in enumerate(top): q+=[(rank*1e6+j,m) for j,(a,m) in enumerate(sorted(l,key=f)[:200])]
        s.done=set(); q=[(a,k,m,0,-1) for k,(a,m) in enumerate(q)]; heapq.heapify(q); out=[]; S.cnt["candidates tested"]=0; per=collections.Counter()
        while q and len(out)<TOP and s.left()>0:
            sc,k,m,tests,was=heapq.heappop(q); i,ci,j,cj=m[:4]
            if (i,j) in s.done and j is not None: continue
            ti=S.full(i,ci); S.cnt["candidates tested"]+=1
            if ti is None: S.cnt["refuted"]+=1; continue
            if j is not None:
                tj=S.full(j,cj)
                if tj is None: S.cnt["refuted"]+=1; continue
                sh,ok=agree(ti,tj)
                if not ok: S.cnt["refuted"]+=1; continue
                M={**ti,**tj}
            else:
                M=ti; sh=len(ti)
                if len(m)>4:
                    r=s.P[m[4][1]]; c=[u for u in range(S.nz) if r[u]>=0 and u in ti]; sh=len(c)
                    if any(r[u]!=ti[u] for u in c): S.cnt["refuted"]+=1; continue
            if tests<8:
                if s.test(m): heapq.heappush(q,(sc-(4. if sh>was>=0 else 0.),k,m,tests+1,sh)); continue          # four bits for every chosen place that agreed
            if sh<KEEP: S.cnt["too few places"]+=1; continue
            row=np.array([M.get(u,-1) for u in range(S.nz)],np.int32); kn=((K==row)|(row<0)|(K<0)).all(1)&(((K>=0)&(row>=0)).sum(1)>=min(KEEP,(row>=0).sum())); asked=[{x:S.ids.get(y,-9) for x,y in S.data[p].items() if y is not None} for p in range(n)]
            if (row>=0).sum()<KEEP: S.cnt["too few places"]+=1; continue
            if kn.any(): S.cnt["already at hand"]+=1; continue
            if any((lambda z:z[0]>=KEEP and z[1])(agree(M,d)) for d in asked): S.cnt["is a posed problem"]+=1; continue
            same=[c for c in out if (lambda z:z[0]>=KEEP and z[1])(agree(M,c["table"]))]
            if same: same[0]["problems"]|={p for p in(i,j) if p is not None}; same[0]["table"].update(M); s.done.add((i,j)); S.cnt["same as one chosen"]+=1; continue
            if j is None and per[i]>=2: S.cnt["third from one problem"]+=1; continue
            per[i]+=1; s.done.add((i,j)); out.append(dict(table=M,problems={p for p in(i,j) if p is not None},shared=sh,score=-sc,outside=[ci[0],S.G[ci[1]][0]],partner=None if j is None else [cj[0],S.G[cj[1]][0]]))
        for c in out: c["table"]=[[S.val[u],S.val[v]] for u,v in c["table"].items()]; c["problems"]=sorted(c["problems"]); c["outside"]=repr(c["outside"]); c["partner"]=repr(c["partner"])
        return dict(arm=arm,chosen=out,first_agreeing=s.first,cut_as_chance=s.cut,need=getattr(s,"need",0),stat=s.stat,count=dict(S.cnt),cpu=time.process_time()-s.t0,questions=[len(d) for d in S.data],ended="ten" if len(out)>=TOP else "no candidate left" if not q else "limit")
