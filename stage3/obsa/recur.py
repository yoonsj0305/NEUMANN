"""do the laws of hidden columns come back in different tasks? A count on the hand-written tables of the 84 list tasks (an evaluator's key, not something an engine formed). python3 recur.py"""
import sys,os,collections,re; M=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../results/L3/midq"); os.chdir(M); sys.path.insert(0,M); from defs import D
C=collections.Counter(); per=[]
for l in D.strip().split("\n"):
    i,s,c,p=l.split("|"); L=[x.split("=",1)[1] for x in c.split(";") if x]; per.append((i,L)); C.update(set(L))
n=len(per); w=[(i,L) for i,L in per if L]; print("tasks",n,"with a hidden column",len(w),"| column laws, different ones",len(C),"| laws in 2 or more tasks",sum(v>1 for v in C.values())); print(C.most_common(8))
k=lambda e:len(re.findall(r"[+\-*%]|//|eq|no|min|max",e)); one=[e for e,v in C.items() if v==1]; many=[e for e,v in C.items() if v>1]; print("operations, median: laws that come back",sorted(map(k,many))[len(many)//2],"| laws seen once",sorted(map(k,one))[len(one)//2]); print("tasks whose every column law is found in another task",sum(all(C[e]>1 for e in L) for i,L in w),"of",len(w))
