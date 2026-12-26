"""The judge inside dloop.py was broken (it rebuilt the world while D's own operations were still in the language), and D's programs were not kept. So D is given every problem it says it solved: the most it can have. (D had 0 wrong of 86 in its own record.)"""
import json
A=json.load(open("../run/after_a.json")); O={o["world"]:o for f in "ab" for o in json.load(open(f"../bundle/{f}.json"))}; t=[0]*7
for r in A:
    w=r["world"]; nd=set(r["need"]); q=json.load(open(f"run/d_{w}.json")); dd={int(n) for n in q["solved"]}; new={int(n) for n,v in r["first"].items() if v["right"]}|{int(n) for n,v in O[w]["own"]["got"].items() if v["right"]}
    z=[len(new&nd),len(dd&nd),len(new),len(dd),len((dd-new)&nd),len(dd-new),len(nd)]; t=[a+b for a,b in zip(t,z)]; print(w,"need",len(nd),"| new form",z[0],"D at most",z[1],"| all of 17: new",z[2],"D at most",z[3],"| only D: needing",z[4],"all",z[5],"| D cpu",round(q["cpu"],1))
print("sum of",t[6],": new",t[0],"D at most",t[1],"| all 85: new",t[2],"D at most",t[3],"| only D: needing",t[4],"all",t[5])
