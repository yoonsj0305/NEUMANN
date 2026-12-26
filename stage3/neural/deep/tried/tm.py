import sys,os; sys.path.insert(0,os.getcwd()); import time,collections
import space
T=collections.Counter(); N=collections.Counter(); L0=space.L
class Pr:
    def __getattr__(s,k):
        f=getattr(L0,k)
        def g(*a):
            t=time.process_time(); r=f(*a); T[k]+=time.process_time()-t; N[k]+=1; return r
        return g
space.L=Pr(); import rule,symb,scan,engine
for m in(rule,symb,scan,engine): m.L=space.L
sys.argv=["cell.py","D","3","45","/tmp/dp"]; 
import runpy
try: runpy.run_path("cell.py",run_name="__main__")
finally: print([(k,round(v,1),N[k]) for k,v in T.most_common(9)])
