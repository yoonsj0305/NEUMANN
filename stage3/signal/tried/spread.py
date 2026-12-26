import json,numpy as np
J=json.load(open("out/judged.json")); r=np.random.default_rng(0)
def b(a,c):
    o=[]
    for _ in range(4000):
        z=[]
        for h in J: x=np.array(J[h]["fore"][a]["day"]); y=np.array(J[h]["fore"][c]["day"]); i=r.integers(0,len(x),len(x)); z.append(np.log(x[i].mean()/y[i].mean()))
        o.append(np.exp(np.mean(z)))
    f=[J[h]["fore"][a]["mean"]/J[h]["fore"][c]["mean"] for h in J]; print(a,"/",c,round(float(np.exp(np.mean(np.log(f)))),4),"better",sum(v<1 for v in f),"95%",np.round(np.percentile(o,[2.5,97.5]),3))
for d in("None","2"):
    for a,c in(("E+R+N|%s|all","E+R|%s|all"),("E+R+N|%s|all","E+R+L|%s|all"),("E+R+N|%s|all","E+R+R|%s|all"),("N|%s|all","E+R+N|%s|all"),("N|%s|all","E+R+R|%s|all"),("N|%s|all","N|%s|own"),("N|%s|all","R|%s|own"),("R|%s|all","R|%s|own"),("R|%s|all","N|%s|own")): b(a%d,c%d)
b("N|2|all","N|None|own"); b("E|None|own","same|None|own")
print({h:len(J[h]["fore"]["N|None|all"]["day"]) for h in J})
