"""python3 main.py <lane> <of>    hidden operations never used in this study's development. every run of every world is written when it ends; a finished one is not run again."""
from go import *
pool=machines("sc"); random.Random("cascade main").shuffle(pool); PLAN=[]
for i in range(12): PLAN.append(("N",i,pool[i*5:i*5+5]))
for i in range(6): PLAN.append(("S",i,pool[60+i*4:64+i*4]))
ARM=dict(N=(("integ",1),("integ",0),("few",1),("statw",1),("soft",1),("integ0",1)),S=(("integ",1),("integ",0),("few",1),("soft",1)))
def world(kind,i,ms):
    M=[m for _,m in ms]; sd=f"main {kind}{i}"
    if kind=="N": return M,mixed(M,sd,n=240,sizes=(.25,.5,.25)),exam(random.Random("exam "+sd),M,[c["need"] for c in mixed(M,"needs "+sd,n=30,sizes=(.25,.5,.25))])
    return M,strict(M,sd,n=48),exam(random.Random("exam "+sd),M,[nd for nd in([0],[0,1],[1,2],[2,3]) for _ in range(6)])
def go(kind,i,ms,arm,g):
    M,cs,E=world(kind,i,ms); R=cascade(cs,arm,150. if kind=="N" else 120.,15.,grow=bool(g)); d=done(cs); t=cpu(); L.grow_(1); says=[sayable(m) for m in M]; A=[answers(c["x"],c["y"],c["long"]) for c in E]
    t=ct.create_string_buffer(400); how=[]
    for z in d[:400]: L.how_(z,t,400); how.append([z,t.value.decode()])
    return dict(kind=kind,world=i,machines=[n for n,_ in ms],arm=arm,grow=g,formed=says,right=[a[0]==c["key"] for a,c in zip(A,E)],said=[a[0] is not None for a in A],exam=[c["need"] for c in E],closed=len(d),n=len(cs),needs=[c["need"] for c in cs],how=how,rounds=[{k:v for k,v in r.items() if k!="done"}|dict(solved=sum(r["done"].values())) for r in R],lib=lib() if arm!="soft" else [],cpu=R[-1]["t"])
if __name__=="__main__":
    lane,of=int(sys.argv[1]),int(sys.argv[2]); J=[(k,i,ms,a,g) for k,i,ms in PLAN for a,g in ARM[k]]
    # both kinds from the start, whole worlds by lane
    for k,i,ms,a,g in J:
        f=f"run/{k}{i}_{a}{g}.json"
        if (i+(k=='S'))%of!=lane or os.path.exists(f): continue
        r=go(k,i,ms,a,g); json.dump(r,open(f,"w")); print(k,i,a,g,"formed",sum(x is not None for x in r["formed"]),"closed",r["closed"],"of",r["n"],"| new problems right",sum(r["right"]),"of",len(r["right"]),"| cpu",r["cpu"],flush=True)
