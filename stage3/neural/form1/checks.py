"""the D0 checklist (FORM_D0_CHECKS.md) on the development data that already exists. No network. The gate's official result (D0.txt) is not touched. checks.py <dev.json>"""
import sys,json,subprocess,collections,os,itertools; import later; from later import *; import phen
P=json.load(open(sys.argv[1])); HID=[p for p in P if p["later"]]; W=os.environ.get("W","/tmp/f1"); sx=lambda t:t if isinstance(t,str) else str(t) if isinstance(t,int) else t[0]+"("+",".join(sx(c) for c in t[1:])+")"; tt=lambda t:tuple(tt(c) for c in t) if isinstance(t,list) else t
class Part(Principle):                                          # a law of change known only where it was seen
    def starts(s,y):
        seen={}
        for st in s.live:
            c=[st]
            for i in range(4,len(y)):
                n=s.tab[c[-1]][y[i-1]%s.m]
                if n<0: break
                c.append(n)
            else: seen.setdefault(tuple(c),st)
        return [(st,c) for c,st in seen.items()]
def full(sol,p,st,y):
    try: return predict(sol,p,st,y)
    except (IndexError,TypeError): return None
def both(tasks,ps):
    """right wrong silent none with the evidence rule, and right wrong without it"""
    o=collections.Counter(); cpu=0
    for q in tasks:
        y=q["y"]; a,r,s,dt=answer(y,ps,1.); cpu+=dt; z="none"
        if r: later.evidence_keep=evidence; f=later.evidence; later.evidence=lambda v:1e9; a2,_,_,_=answer(y,ps,1.); later.evidence=f; z="right" if a2==y[16:30] else "wrong"; o["raw "+z]+=1
        o["silent" if s else "none" if a is None else "right" if a==y[16:30] else "wrong"]+=1
    o["cpu"]=round(cpu,1); return o
def true(p): L=p["law"]; live=L["live"]; m={s:i for i,s in enumerate(live)}; return Principle(live,[[m[x] for x in L["tab"][s]] for s in live],L["m"])
print("A  is the state identifiable? true law given, only the beginning unknown (promotion trajectories)")
for p in HID:
    L=p["law"]; g=tt(p["g"]); left=collections.defaultdict(list); one=tot=bad=0; tr=set(); live=L["live"]
    for y,s in zip(p["traj"][:64],p["states"]):
        for i in range(4,16): tr.add((s[i-1],y[i-1]%L["m"]))
    for y in p["traj"][64:]:
        S=[]
        for s0,pv in itertools.product(live,live if p["kind"]=="J" else [None]):
            if pv is not None and L["tab"][pv][y[2]%L["m"]]!=s0: continue
            s,q=s0,pv; v=list(y[:3]); ok=True
            for i in range(3,16):
                if i>3: q,s=s,L["tab"][s][(y if i<=10 else v)[i-1]%L["m"]]
                w=phen.ev(g,{"s":s,"p":q,"x":i,"r1":(y if i<=10 else v)[i-1],"r2":(y if i<=10 else v)[i-2]}); v.append(w)
                if i<10 and w!=y[i]: ok=False; break
                if i<10: left[i].append((id(y),s0))
            if ok: S.append(tuple(v[10:16]))
        S=set(S); tot+=1; one+=len(S)==1; bad+=len(S)==1 and list(S)[0]!=tuple(y[10:16])
    n=16; print(f"   {p['id']} states {len(live)} | possible beginnings left after terms 4,6,8,10:",[round(len(set(left[i]))/n,1) for i in (3,5,7,9)],f"| next six terms settled {one}/{tot} wrong {bad} -> true law passes the gate: {one*5>=tot*4 and not bad} | changes seen in training {len(tr)}/{len(live)*L['m']}",flush=True)
print("B  is a new representation needed? same (n, r1, r2, r3), different next term")
for p in P:
    d=collections.defaultdict(set); c=collections.Counter()
    for y in p["traj"][:64]:
        for i in range(3,16): k=(i,y[i-1],y[i-2],y[i-3]); d[k].add(y[i]); c[k]+=1
    rep=[k for k in c if c[k]>1]; print(f"   {p['id']} histories seen more than once {len(rep)}, of these with different next terms {sum(len(d[k])>1 for k in rep)}")
print("C,D  later problems: right/wrong/silent/none with the evidence rule | right/wrong without it | CPU s"); T=collections.defaultdict(collections.Counter); prom={}
for p in P:
    fn=f"{W}/{p['id']}.obs"; open(fn,"w").write("80 16\n"+"\n".join(" ".join(map(str,t[:16])) for t in p["traj"])+"\n"); r=subprocess.run([W+"/sym",fn,"40"],capture_output=True,text=True).stdout.split("\n"); prom[p["id"]]=r[0]; S=None
    if r[0].startswith("FOUND"):
        m=int(r[0].split("| m ")[1].split()[0]); tab=[[int(x) for x in l.split()] for l in r[1:17]]; S=Part(range(16),tab,m); lv=int(r[0].split("live ")[1].split()[0]); S.live=[v for v in range(16) if lv>>v&1]
    if not p["later"]: continue
    for a,ps in (("ceiling",[true(p)]),("E",[]),("S",[S] if S else [])):
        o=both(p["later"],ps); T[a].update({k:v for k,v in o.items()}); print(f"   {p['id']} {a:8s}",f"{o['right']}/{o['wrong']}/{o['silent']}/{o['none']} | {o['raw right']}/{o['raw wrong']} | {o['cpu']}",flush=True)
    print("        S wrote:",r[0])
for a,o in T.items(): print(f"   ALL {a:8s} {o['right']}/{o['wrong']}/{o['silent']}/{o['none']} = {o['right']/1.6:.1f}% | without the rule {o['raw right']}/{o['raw wrong']} = {o['raw right']/1.6:.1f}% | {o['cpu']:.0f} s")
print("E  leaks"); 
for p in HID:
    g=tt(p["g"]); r=random_=__import__("random").Random(1); E=[{"s":r.choice(p["law"]["live"]),"p":r.choice(p["law"]["live"]),"x":r.randint(3,29),"r1":r.randint(0,60),"r2":r.randint(0,60)} for _ in range(300)]; same=sum(all(phen.ev(g,e)==phen.ev(tt(q["g"]),e) for e in E) for q in p["later"]); tr={tuple(y[:16]) for y in p["traj"]}; print(f"   {p['id']} later readings equal as functions to the training reading: {same}/20 ; later sequences among the training ones: {sum(tuple(q['y'][:16]) in tr for q in p['later'])}")
print("F  things that are not there:",{k:v for k,v in prom.items() if k[0] in "OR"})
