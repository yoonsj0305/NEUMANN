"""How much shorter could the stored answers be written if the TRUE hidden principles had names? (evaluator's knowledge, diagnosis only)   python3 room.py"""
from count import *
def line(name,T): print(f"{name}: answers {len(T)} | operations an answer, as the learner wrote it {sum(a for a,_ in T)/len(T):.2f} | the generator's own text, every principle and every earlier law named {sum(b for _,b in T)/len(T):.2f} | learner shorter or equal in {sum(a<=b for a,b in T)}")
print("----")
for dom in("list","int"):
    T=[]
    for w in range(1,6):
        r=json.load(open(f"{S}/results/LOOP2/B_{dom}_latent_w{w}.json")); G.set_domain(dom); C,_=G.make_world(r["seed"],"latent"); T+=[(size(P(v["prog"])),size(C[int(i)][2])) for i,v in r["solved"].items()]
    line(f"LOOP-2 {dom} arm B",T)
T=[]
for k in(1,2,3,4):
    d=json.load(open(f"{S}/combine/g0/run/w{k}.json")); T+=[(size(P(v["prog"])),size(P(d["concepts"][int(i)]))) for i,v in d["solved"].items()]
line("G0 worlds 1-4",T)
