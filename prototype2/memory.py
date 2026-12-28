"""What has been learned stays: shapes of curves that were part of a law, and the network's own curves. They are offered to every later problem: as parts to build with, as starts for the network. What proves useful again moves to the front."""
import json,os,re,time
from core import *
def subs(t):
    if isinstance(t,tuple):
        yield t
        for c in t[1:]: yield from subs(c)
def shape(e): return " ".join("#" if re.match(r"^-?[\d.]+(e[-+]?\d+)?$",t) or t in("inf","nan") else t for t in e.split())
class Memory:
    def __init__(s,path=None,ops=None):
        s.path=path; s.ops=list(ops or "sq cube sqrt exp log sin cos tanh abs inv".split()); s.curves={}; s.nets=[]; s.laws=[]
        if path and os.path.exists(path): d=json.load(open(path)); s.curves=d["curves"]; s.laws=d["laws"]; s.nets=[{k:np.asarray(v,np.float64) for k,v in q.items()} for q in d["nets"]]
    def save(s):
        if s.path: json.dump(dict(curves=s.curves,laws=s.laws,nets=[{k:np.asarray(v).round(5).tolist() for k,v in q.items()} for q in s.nets[-24:]]),open(s.path,"w"))
    def parts(s,K,most=16):
        """the most useful shapes first, one for every variable"""
        top=sorted(s.curves.values(),key=lambda c:-(c["used"]+.5*c["seen"]+.01*c["born"]))[:max(1,most//max(1,K)) if K>2 else most]; return [re.sub(r"x\d+",f"x{k}",c["e"]) for c in top for k in range(K)]
    def learn(s,name,e,net=None,extra=()):
        """e: the law; extra: the same law in the variables that mattered, and its concepts"""
        now=len(s.laws); new=0; used=[]; seen=set()
        for l in (e,)+tuple(extra):
            for t in subs(tree(l)):
                p=post(t); k=p.split(); v={a for a in k if a[0]=="x"}
                if len(v)!=1 or not 4<=len(k)<=17 or sum(a[0] in "0123456789-" and a!="-" for a in k)<1: continue
                p=re.sub(r"x\d+","x0",p); h=shape(p)
                if h in seen: continue
                seen.add(h)
                if h in s.curves: s.curves[h]["used"]+=1; used.append(h)
                else: s.curves[h]=dict(e=p,used=0,seen=1,born=now,frm=name); new+=1
        if net is not None and not net.mix: g=net.P["g"]; import numpy as np_; s.nets+= [{k:np_.asarray(g[k][a,b]) for k in g} for a in range(net.P["w"].shape[0]) for b in range(g["b"].shape[1])]; s.nets=s.nets[-24:]
        s.laws.append(dict(name=name,e=e)); s.save(); return new,used
