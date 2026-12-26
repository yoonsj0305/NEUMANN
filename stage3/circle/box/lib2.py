"""own language of a world of c1..c10 from the records, without its hidden names (truth only to check the replay)"""
from relate import *; ex=Exact(); REC={r["world"]:r for r in R}
def own(w):
    forget(); p=plan(REC[w]); W_,M,Z=open_world(w); X=questions(W_.seed); B=Bench2(X); A={}
    for n in p["sol"]: A[n]=solve(B,W_,n,ex); assert A[n]
    return p,W_,M,Z,X,A
def learn_(A,w=None):
    """answers become words"""
    P0=[name(f) for f in A.values()]; m=[r for r in MADE.values()]; return m,P0
def speak(m,P0,boxes=()):
    forget(); [made(a) for a in m]; [made(Word(q)) for q in dict.fromkeys(map(repr,P0)) for q in [eval(q)] if len(names(q))>1 and len(MADE)<NR-6]; return [made(b) for b in boxes]
