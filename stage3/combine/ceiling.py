"""After material.txt (not in PLAN.md): how much could extraction from solved answers have gained in LOOP-2 at the very most, and how often does a solved caller show its principle?  python3 ceiling.py"""
import collections,math
from material import *
for dom in("list","int"):
    t=collections.Counter(); left=down=0
    for w in range(1,6):
        r,C,hid,P,beh,sol=world(dom,"B",w); o,_,_=one(dom,"B",w)
        for h,x in zip(r["hidden"],o):
            call=[i for i in r["posed"] if h in calls(C[i][2])]; s=[i for i in call if i in sol]; t["callers"]+=len(call); t["solved"]+=len(s); t["shown"]+=len(set(x["hole"])&set(s)); t["shown by value"]+=len(set(x["value"])&set(s)); t[C[h][0],"callers"]+=len(call); t[C[h][0],"solved"]+=len(s); t[C[h][0],"shown"]+=len(set(x["hole"])&set(s))
            if len(x["hole"])>=2: left+=len(call)-len(s)
    q=t["shown"]/t["callers"]; f=lambda n:1-(1-q)**n-n*q*(1-q)**(n-1)
    print(f"{dom}: callers {t['callers']}, solved by B {t['solved']}, of those showing the principle as a one-hole part {t['shown']} (by value {t['shown by value']}) | by layer",{l:(t[l,'solved'],t[l,'shown'],t[l,'callers']) for l in(2,4)},f"| unsolved callers of principles that could be extracted: {left} | chance of >=2 showing callers if all alike: 3 callers {100*f(3):.0f}%, 5 {100*f(5):.0f}%, 8 {100*f(8):.0f}%")
print("exact test, 6 of 20 against 0 of 20:",round(math.comb(20,6)/math.comb(40,6),3))
