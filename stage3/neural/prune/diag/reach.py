"""After the verdicts: does every table that can be reached without statements still have a way that no statement cuts? World 4, human operations, unary steps only, three steps deep"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import *; from cell import used; from axioms import Axioms
W_=used(4); give(UN); s=Grow(W_,1e9,None,None); L.shelf(2000,2); L.setban(np.zeros(13,np.uint8).ctypes.data_as(ct.c_void_p)); n=(ct.c_int*1)(0); L.operands(n,0); cx=Ctx(); A=Axioms(); A.find(list(range(13)),lambda o:1.5); fd=np.empty(900,np.int32); ch=np.empty(NSX,np.int32); no=np.zeros(64,np.uint8)
def reach(i,deep=3):
    L.reset(); lv=[L.root(P(s.ids[i]),i)]; H={L.hash(lv[0]):0}
    for d in range(1,deep+1):
        nx=[]
        for r in lv:
            L.expand(r,MIN,P(I32([0])),0,P(no),P(ch),P(fd),0,0)
            for c in ch[ch>=0].tolist():
                h=L.hash(c)
                if h not in H: H[h]=d; nx.append(c)
        lv=nx
    return H
def off(): L.equations(P(np.zeros((NU,NU),np.int32)),np.zeros((NU,NU),np.uint8).ctypes.data_as(ct.c_void_p),np.zeros(NU,np.uint8).ctypes.data_as(ct.c_void_p)); L.usesame(0)
for i in (5,12,14,16,2,9):
    off(); a=reach(i); o={}
    A.tell(False); L.usesame(0); o["pairs only"]=reach(i); off(); L.usesame(1); o["order of outside and inside only"]=reach(i); A.tell(False); o["both"]=reach(i); A.tell(True); o["and what follows is put off"]=reach(i)
    print("problem",i,"tables within three steps",len(a),"| no way left:",{k:len(set(a)-set(v)) for k,v in o.items()},"| of those within two steps:",{k:sum(d<=2 for h,d in a.items() if h not in v) for k,v in o.items()},flush=True)
