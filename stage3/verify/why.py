"""After the count, not part of it: where the lost right answers come from. python3 why.py > why.txt"""
import collections; from common import *
R=list(everything()); M=lambda r:r["E"]-r["C"]; tie=lambda r:r["dom"] in("lists","table on sequences") and not r["now"]
for d in("sequences A (COL-1)","sequences B (OBS-A)","sequences C (ABS external)","table on sequences"):
    L=[r for r in R if r["dom"]==d and r["right"] and r["now"] and M(r)<-10]; print(d,"lost",len(L),"| margins",sorted(round(M(r),1) for r in L),"| price of steps and starts alone decides",sum(r["E"]-r["C3"]>=-10 for r in L),"| more rows or the ninth guess lowered the evidence",sum(r["E"]<r["E3"] for r in L))
# the same sequence told by both engines
C={r["id"].split("/")[1]:r for r in R if r["dom"]=="sequences C (ABS external)" and r["right"]}; T={r["id"]:r for r in R if r["dom"]=="table on sequences" and r["right"] and r["now"]}; b=sorted(set(C)&set(T)); df=[T[i]["C"]-C[i]["C"] for i in b]
print("sequences told rightly by both engines",len(b),"| bits of the law, table - sequence engine: same",sum(abs(x)<.1 for x in df),"longer",sum(x>=.1 for x in df),"shorter",sum(x<=-.1 for x in df),"| median of the absolute difference",sorted(map(abs,df))[len(df)//2],"largest",max(map(abs,df)))
print("   evidence differs (start rows are given to one engine and earned by the other):",sum(abs(T[i]["E"]-C[i]["E"])>.1 for i in b),"| one engine's margin passes and the other's does not",sum((M(T[i])>=-10)!=(M(C[i])>=-10) for i in b))
print("   lost in the table, and what the shorter telling of the two would do:",[(i,round(M(T[i])),round(M(C[i])) if i in C else None) for i in T if M(T[i])<-10])
# are A and B the same? how much of a margin's meaning is the domain: share right between -13 and 13, engines alike (A, B) and unlike (C)
for d in("sequences A (COL-1)","sequences B (OBS-A)","sequences C (ABS external)","table on sequences","made sequences (ABS)"): L=[r for r in R if r["dom"]==d and not tie(r) and -13<=M(r)<=13]; print("   margin -13..13",d,len(L),"right %.0f%%"%(100*sum(r["right"] for r in L)/len(L)))
for d,t in(("sequences A (COL-1)",3000),("sequences B (OBS-A)",2000),("sequences C (ABS external)",750)): L=[r for r in R if r["dom"]==d]; print("  ",d,"problems",t,"| a law was given for %.0f%%"%(100*len(L)/t),"| right laws %.1f%% of the problems"%(100*sum(r["right"] for r in L)/t),"| wrong laws %.1f%%"%(100*sum(not r["right"] for r in L)/t))
