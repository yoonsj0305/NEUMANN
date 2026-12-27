"""Second count of the numbers the review rests on, written apart from window.py (text matching on the stored records, no shared helper)."""
import json,re,os,sys
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../.."); sys.path.insert(0,S); import loop2 as G
tot={}
ops=lambda s:len(re.findall(r"'(?!x')[a-zA-Z0-9]+'",s))
for dom in("list","int"):
    n=dict(callers=0,not3=0,opens=0,opens_without_material=0,material=0,both=0)
    for w in range(1,6):
        B,O=[json.load(open(f"{S}/results/LOOP2/{a}_{dom}_latent_w{w}.json")) for a in "BO"]; G.set_domain(dom); C,_=G.make_world(B["seed"],"latent"); posed=set(B["posed"])
        for h in range(len(C)):
            if h in posed: continue
            c=[i for i in posed if re.search(rf"\('I', {h}, ",repr(C[i][2]))]; b=[i for i in c if str(i) in B["solved"]]; new=[i for i in c if str(i) not in B["solved"] and str(i) in O["solved"]]
            n["callers"]+=len(c); n["not3"]+=sum(ops(repr(C[i][2]))!=4 for i in c); n["opens"]+=len(new); n["opens_without_material"]+=len(new) if len(b)<2 else 0; n["material"]+=len(b)>=2; n["both"]+=len(b)>=2 and len(b)<len(c)
    print(dom,n)
q=dict(callers=0,not3=0,material=0,both=0)
for w in(1,2,3,4):
    d=json.load(open(f"{S}/combine/g0/run/w{w}.json")); L=set(d["learn"])
    for h in map(int,d["callers"]):
        c=[i for i in L if re.search(rf"\('I', {h}, ",d["concepts"][i])]; b=[i for i in c if str(i) in d["solved"]]; q["callers"]+=len(c); q["not3"]+=sum(ops(d["concepts"][i])!=4 for i in c); q["material"]+=len(b)>=2; q["both"]+=len(b)>=2 and len(b)<len(c)
print("G0",q)
