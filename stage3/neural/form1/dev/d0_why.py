"""after the stop: which later problems are solved without any formed state, and how much the hidden state really moved in them. Development data only; the gate's official numbers are those of d0.py"""
import sys,json; sys.path.insert(0,"."); from later import *
P=[p for p in json.load(open(sys.argv[1])) if p["later"]]; R=[]
for p in P:
    o,w=score(p["later"],[],1.)
    for q,(k,law) in zip(p["later"],w):
        s=q["s"][3:30]; c=next((c for c in range(1,14) if all(a==b for a,b in zip(s[8:],s[8+c:]))),99); R.append((p["id"],k,len(set(s[13:])),c,q["g"],str(law)))
print("solved without a state, this pass:",sum(r[1]=="right" for r in R),"of",len(R))
for nm,f in (("states visited in terms 17-30",lambda r:min(r[2],6)),("cycle length of the state after term 11 (99: none up to 13)",lambda r:r[3])):
    print(nm); 
    for v in sorted({f(r) for r in R}): x=[r for r in R if f(r)==v]; print("  ",v,"problems",len(x),"solved",sum(r[1]=="right" for r in x),"wrong",sum(r[1]=="wrong" for r in x))
for lim in (3,4): x=[r for r in R if r[2]>=lim]; print(f"if only problems that visit >= {lim} states had been counted: {sum(r[1]=='right' for r in x)} of {len(x)}")
json.dump(R,open("dev/d0_v2_E.json","w"))
