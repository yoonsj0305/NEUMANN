import hold,json,re,random; from defs import *
import l3lst as L
r=random.Random(5); n=bad=0
for i in ALL:
    if not hold.build(i) if i!='x' else 0: continue
    s=hold.build(i); E=ex(i); lo=max(2,min(len(x) for x,_ in E)); big=max(e for x,_ in E for e in x)
    for _ in range(40):
        x=tuple(r.randint(0,r.choice([9,big])) for _ in range(r.randint(lo,10)))
        try: y=ALL[i].run(x)
        except Exception: continue
        if len(y)>40: continue
        n+=1; bad+=hold.run(s,x)!=y
        if hold.run(s,x)!=y and bad<12: print(i,x,y,hold.run(s,x))
print('translated structure against the table on new random inputs:',n,'different',bad)
