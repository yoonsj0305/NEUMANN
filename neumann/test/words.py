"""Curves for which there is no formula in the language: python3 test/words.py <out.json>
1. five laws of heat, soil, steel, crowds and swings that hide the same two such curves under other names and units, met one after another with one store, and each alone with none
2. sleep: what was learned once is put into what is known; five new laws made of it are then met awake (never met it), after meeting it, and after sleeping on it"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]; from neumann import *; from scipy.special import erf,ellipk; from published import rows,miss; O=[]
P=[("swing with a wide arc","L g A",[(.2,3),(9.7,9.9),(.2,2.6)],lambda L,g,A:4*np.sqrt(L/g)*ellipk(np.sin(A/2)**2)),
("heat into the ground","Ts Ti x a t",[(20,60),(-5,15),(.02,.3),(3e-7,1.5e-6),(3e3,6e4)],lambda Ts,Ti,x,a,t:Ts+(Ti-Ts)*erf(x/(2*np.sqrt(a*t)))),
("carbon into steel","cs c0 x D t",[(.8,1.3),(.05,.3),(5e-4,4e-3),(1e-11,8e-11),(3e3,8e4)],lambda cs,c0,x,D,t:cs-(cs-c0)*erf(x/(2*np.sqrt(D*t)))),
("share of a crowd","n h m s",[(10,500),(160,175),(150,165),(4,12)],lambda n,h,m,s:n/2*(1+erf((h-m)/(s*np.sqrt(2))))),
("swing on a ship, other names","q w G",[(.2,2.6),(.5,4),(9.7,9.9)],lambda q,w,G:.7*np.sqrt(w/G)*ellipk(np.sin(q/2)**2))]
one=Neumann("")
for i,(nm,v,R,f) in enumerate(P):
    X,Y=rows(R,f,40+i); U,V=rows(R,f,90+i)
    for who,n in(("one after another",one),("alone",Neumann(""))): a=n.see(X,Y,v.split(),frm=nm); o=dict(law=nm,who=who,unseen=miss(a.ask,U,V),law_=a.law,cpu=a.cpu,how=a.how,text=a.text[:160]); O.append(o); print(f"{nm:30s} {who:18s} unseen {o['unseen']:.0e} {a.cpu:5.1f}s {a.how} {a.text[:90]}",flush=True)
A=([(.02,.3),(3e-7,1.5e-6),(3e3,6e4)],lambda x,a,t:erf(x/(2*np.sqrt(a*t)))); Q=[("its root",[(.2,3),(.5,2)],lambda q,w:w*np.sqrt(erf(q/w))),("one over it",[(.3,3),(.5,2)],lambda q,w:w/erf(q/w)),("times what is in it",[(.2,3),(.5,2)],lambda q,w:q*erf(q/w)),("its size",[(.2,3),(.5,2)],lambda q,w:w*np.log(erf(q/w))),("the rest of it, squared",[(.2,1.5),(.5,2)],lambda q,w:w*(1-erf(q/w))**2)]
for when in("never met it","met it once","slept on it"):
    for i,(nm,R,f) in enumerate(Q):
        n=Neumann(""); extra=0.
        if when!="never met it": extra=n.see(*rows(A[0],A[1],7),"x a t".split(),frm="soaking in").cpu
        if when=="slept on it": t=time.process_time(); n.sleep(); extra+=time.process_time()-t
        X,Y=rows(R,f,60+i); U,V=rows(R,f,80+i); a=n.see(X,Y,["q","w"]); o=dict(law=nm,who=when,unseen=miss(a.ask,U,V),cpu=a.cpu,before=extra,how=a.how,text=a.text[:160]); O.append(o); print(f"{nm:24s} {when:13s} unseen {o['unseen']:.0e} {a.cpu:5.2f}s (before: {extra:.1f}s) {a.how} {a.text[:80]}",flush=True)
json.dump(O,open(sys.argv[1],"w"),indent=0)
