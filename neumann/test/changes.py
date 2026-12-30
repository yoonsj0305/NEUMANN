"""The law of changes found again from nothing, from small wholes of either kind: python3 test/changes.py <out.json> <seeds>   (prototype 5: 120.65 CPU s)"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+"/.."); from law import *; from kinds import *
O=[]
for nm,mk in(("frame",small_frame),("net",lambda r:small_net(r,1.))):
    for sd in map(int,sys.argv[2].split(",")):
        st=Store(cache=os.path.dirname(os.path.abspath(__file__))+"/../knowledge/map.npz"); t=time.process_time(); L=find(mk,st,nm,seed=sd,log=lambda *a:None); t=time.process_time()-t; m={k:L.check(f,900+sd,40) for k,f in(("frames",small_frame),("nets",lambda r:small_net(r,1.)),("curved nets",lambda r:small_net(r,1.852)))} if L else None
        O.append(dict(kind=nm,seed=sd,text=L and L.text,tries=L and L.tries,cpu=t,missed=m)); json.dump(O,open(sys.argv[1],"w")); print(nm,sd,L and L.text,"looks",L and L.tries,"cpu %.1f"%t,"missed on unseen wholes",m and {k:float("%.0e"%v) for k,v in m.items()},flush=True)
