"""A system of many parts: nodes that hold a potential, links that carry a flow. What NEUMANN needs to know it brings itself: how a link answers to its flow is read from instruments (principle.py), as one law for all links in which what differs is said by what is known of each link.
What the whole does then follows from two things only: what flows into a node flows out of it, and every link obeys its law.
So a link can be closed, a node can draw more, a part can be added that never existed, and the whole is worked out again. The solver is in networks.cpp."""
import ctypes as ct,numpy as np,os; from shared import *
_N=ct.CDLL(os.path.dirname(os.path.abspath(__file__))+"/networks.so"); _I=ct.POINTER(ct.c_int); _N.solve.restype=ct.c_int
_N.solve.argtypes=[I,I,_I,_I,DP,DP,DP,_I,DP,DP,_I,DP,DP,I,_I,DP]
QG=np.geomspace(1e-6,1e1,71) # flows at which a link's law is written down
class LinkLaw:
    """drop = f(flow, what is known of the link). from: the exact law, its scales, and the numbers of links that were seen themselves"""
    def __init__(s,f): s.f=f
    def table(s,U):
        """log of the drop at the flows QG for every link (rows)"""
        o=np.zeros((len(U),len(QG)))
        for i,u in enumerate(U): h=np.maximum(np.asarray(s.f(QG,u),float),0); h=np.maximum.accumulate(np.nan_to_num(h,nan=0,posinf=1e12)); o[i]=np.log(np.maximum(h,1e-300)); g=np.flatnonzero(h>1e-14); 
        for i in range(len(o)): # below what the law was seen for: go on as it goes
            k=o[i]; good=np.flatnonzero(k>-30)
            if len(good)<3: k[:]=np.log(1e-6)+1.8*np.log(QG); continue
            j=good[0]; s_=(k[j+2]-k[j])/(np.log(QG[j+2]/QG[j])); k[:j]=k[j]+max(s_,1.)*np.log(QG[:j]/QG[j])
            d=np.maximum(np.diff(k),.3*np.diff(np.log(QG))); k[1:]=k[0]+np.cumsum(d)
        return o
class Net:
    """nodes 0..n-1; fixed: node -> potential; links a,b with a table each; gain: links that lift the potential (a pump): table of what is gained"""
    def __init__(s,n,a,b,T): s.n,s.a,s.b=n,i_(a),i_(b); s.T=f_(T); s.m=len(a)
    def run(s,fixed,draw,on=None,lift=None,worst=None):
        """draw: what every node takes out. -> potentials, flows, ok; if worst is given also how its potential answers to the potential loss of each link (adjoint)"""
        H=np.zeros(s.n); isf=np.zeros(s.n,np.int32); 
        for k,v in fixed.items(): isf[k]=1; H[k]=v
        q=np.zeros(s.m); on=np.ones(s.m,np.int32) if on is None else i_(on); lf=np.zeros(s.m) if lift is None else f_(lift); adj=np.zeros(s.n); w=-1 if worst is None else worst
        ok=_N.solve(s.n,s.m,s.a.ctypes.data_as(_I),s.b.ctypes.data_as(_I),p(s.T),p(H),p(f_(draw)),isf.ctypes.data_as(_I),p(q),p(lf),on.ctypes.data_as(_I),p(np.array([np.log(QG[0]),np.log(QG[1]/QG[0])])),p(adj),w,None,None); s.why={1:"solved",0:"nodes cut off",-1:"not solved"}[ok]; return H,q,ok==1,adj
