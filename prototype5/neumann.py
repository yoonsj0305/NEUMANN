"""NEUMANN prototype 5, one door:
  python3 neumann.py law [frame|net] [seed]          find the law of changes on small wholes (some seconds)
  python3 neumann.py whole water|gas|frame <seed>    see a real system from outside only: law of its parts, coordinate, mistakes of the map
  python3 neumann.py rebuild <problem> <seconds>     rebuild a system (problems: see bench.py; power33, oberrhein, hanoi, newyork, ten, ...)"""
import sys,time,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); a=sys.argv[1:]
if not a: print(__doc__); sys.exit()
if a[0]=="law":
    from law import find; from kinds import *; k=a[1] if len(a)>1 else "frame"; L=find(small_frame if k=="frame" else lambda r:small_net(r,1.),int(a[2]) if len(a)>2 else 3); print("law of changes, from",L.rows,"changes of small",k+"s:  change of anything =",L.text,"\n  k, K: stiffness of the part before and after; s: its stretch now; t: its stretch under a push where we look; R: its stretch under a push across itself\n  on wholes never seen: median miss %.0e; %.1f s, looks %d"%(L.new[0],L.cost,L.tries))
elif a[0]=="whole":
    from doubt import *; from cases import *; c=dict(water=water,gas=gas,frame=frame)[a[1]](int(a[2])); o=comprehend(c,int(a[2]),log=print); print("\nlaw of the parts:",o[1].text,"constants",np.round(o[2],3),"| of the whole",np.round(o[3],3),"\nwrong with the map:",[(t[0],t[-2] if len(t)>2 else t[1]) for t in c.told] or "nothing","\nthe whole is missed by %.2f times the noise -> %s"%(o[0],"settled" if o[0]<1.3 else "NOT settled"))
elif a[0]=="rebuild":
    from invent import *; import bench; W=bench.P[a[1]](); D=begin(W) if W.w.kind!="grid" else Draft(W,W.z0); print(W.name,"parts",W.w.E,"now",round(D.price,3)); b=rebuild(D,bench.habit("both",W),np.random.default_rng(1),float(a[2]),shake=60); print("rebuilt:",round(b.price,3),"parts",int((b.z>0).sum()),"| solved in full",W.w.solves,"times, chains of acts tried in the mind",b.tries,"\n  way there:",[(round(t,2),round(float(p),3)) for t,p in b.hist][:12]); print("  carried out on the true system:",W.true(b.z)) if hasattr(W,"true") else None
