from lib2 import *
for w in sys.argv[1:]:
    p,W_,M,Z,X,A=own(w); m,P0=learn_(A); speak(m,P0); B=Bench2(X); t=time.process_time(); o,s=relations(B,{n:answers(W_,n,X) for n in p["left"]}); print(w,s,"nvals",L.nvals(),flush=True)
    # labels: does a box say one of the world's laws that the language does not know?
    d,_,C_,hid=(lambda z:z)(None) if False else (0,0,0,p["hid"]); F={k:flat_(h,hid) for k,h in enumerate(hid)}
    with WO.On(M):
        def is_(T):
            U=list(T.items())[:60]; g=[]
            for k,f in F.items():
                e=sum(G.safe(f,u,[])==v for u,v in U)/len(U)
                if e>.95: g.append(("itself",k))
                else:
                    for q in UN:
                        if all(G.safe((q,f),u,[])==v for u,v in U): g.append((q+" after",k))
                        if all(G.safe(sub(f,(q,"x")),u,[])==v for u,v in U): g.append((q+" before",k))
            return g
        sc=[(a[4]*2+a[2]-hole(a[0])[4]-hole(a[1])[4],a) for a in o]; sc.sort(key=lambda z:-z[0]); seen=collections.Counter(); k=0
        for v,a in sc:
            i,j=hole(a[0]),hole(a[1]); q=tuple(sorted((i[0],j[0])))
            if seen[q]>=2: continue
            seen[q]+=1; T=table_(a[0]); T.update(table_(a[1])); k+=1; share=[c for c in F if c in (z:=calls_(p,i[0]))&calls_(p,j[0])] if False else ""; print("  ",round(v),"problems",q,"places",a[2],"values",a[3],"price",round(i[4],1),round(j[4],1),"steps",[len(B.path[z[1]]) for z in(i,j)],"known",len(T),is_(T)[:4])
            if k>=14: break
    print("cpu",round(time.process_time()-t,1),flush=True)
