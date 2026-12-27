"""Paper replay of resting rules on the stored runs of the base. NOT a run: no search is made. A cycle's backward cost is taken to grow with the cube of the awake unary vocabulary (chains are three deep), its forward cost to stay.
Answers and their order are the stored ones; an answer whose called law sleeps is counted as 'late'.  python3 replay.py"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/../self"); import io,contextlib,collections; import look; from look import *
RATE={"LOOP-2 int":None,"G0 int":4.4e-6}; J=lambda f:json.load(open(f"{S}/{f}")); U=9
def text_cost(f): return 0 if f=="x" else 1+sum(text_cost(c) for c in f[1:])
def go(name,rule,wake):
    """wake: 'every' = a full pass before every doubling (SELF_ANALYSIS v0.1); 'end' = one full pass, at the largest budget; 'never'"""
    tot=new=0; late=n=0; share=[]
    for nm,w,inv,ans,Q,hidden in worlds():
        if nm!=name: continue
        r=J(f"results/LOOP2/B_int_latent_w{w}.json") if nm[0]=="L" else J(f"combine/g0/run/w{w}.json"); pr={int(k):P(v["prog"]) for k,v in r["solved"].items()}
        if nm[0]=="L": f=J(f"results/LOOP2/F_int_latent_w{w}.json")["hist"]; rate=sum(h["cpu"] for h in f)/sum(h["nodes"] for h in f)
        else: rate=RATE[nm]
        born={}; called={}; ever={k for p in ans for k in refs(p)}; hist=r["hist"]
        for j,h in enumerate(hist):
            c=h["cpu"]; fw=min(c,h["nodes"]*rate); bk=c-fw; kept=[k for k in born if born[k]<j]; a=[k for k in kept if rule(k,j,born,called,ever)]; v,va=U+len(kept),U+len(a); share.append((va/v,c))
            solved=bool(h["solved_now"]); first=j==0 or hist[j-1]["solved_now"]; cost=fw+bk*(va/v)**3
            if wake=="every" and not solved: cost+=c
            if wake=="end" and j==len(hist)-1 and not solved: cost+=c
            tot+=c; new+=cost
            for i in h["solved_now"]:
                n+=1; q=refs(pr[i]); late+=any(k in kept and k not in a for k in q)
                for k in q: called[k]=j
            for i in h["solved_now"]:
                for k,p in enumerate(inv):
                    if p==pr[i] and k not in born: born[k]=j; break
    return new/tot,late,n,sum(a*c for a,c in share)/sum(c for _,c in share)
rules={"nothing rests (the base)":lambda k,j,b,c,e:True,"only laws that WILL be called (hindsight, a ceiling)":lambda k,j,b,c,e:k in e,"called before, or kept in the last cycle":lambda k,j,b,c,e:k in c or j-b[k]<=1,"called before, or kept in the last 2 cycles":lambda k,j,b,c,e:k in c or j-b[k]<=2,"recency only: kept in the last cycle":lambda k,j,b,c,e:j-b[k]<=1,"all rest (no memory)":lambda k,j,b,c,e:False}
for name in("LOOP-2 int","G0 int"):
    print("==",name)
    for t,rule in rules.items(): print(f"  {t}:",{wk:"cost x%.2f"%go(name,rule,wk)[0] for wk in("every","end","never")},"late answers %d of %d, awake share of the vocabulary %.2f"%go(name,rule,"never")[1:])
print("== would rewriting make laws cheaper to run? operations executed, written out, before and after taking the cheapest text for every part with the same values")
for name in("LOOP-2 int","G0 int"):
    a=b=0; k=0
    for nm,w,inv,ans,Q,hidden in worlds():
        if nm!=name: continue
        memo={}; beh=lambda p:memo.setdefault(p,tuple(G.safe(p,x,[]) for x in Q)); full=[M.full(p,inv) for p in inv]; best={}
        for f in full:
            for t in set(M.parts(f)):
                q=beh(t)
                if q not in best or text_cost(t)<text_cost(best[q]): best[q]=t
        def cheap(f):
            if f=="x": return f
            t=best[beh(f)]; return t if text_cost(t)<text_cost(f) else (f[0],)+tuple(cheap(c) for c in f[1:])
        for f in full: g=cheap(f); a+=text_cost(f); b+=min(text_cost(f),text_cost(g)); k+=text_cost(g)<text_cost(f)
    print(f"  {name}: {a} -> {b}, laws made cheaper {k}")
