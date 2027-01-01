"""Published laws of physics and engineering (the 160 of published.py, all of them met by earlier versions) as tables with scatter: another field than the rates of cells.
life: what may be lived; dev: looked at while 0.11 is made; kept: a third that no one looks at before the version is frozen"""
import os,sys,zlib; T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_]
import numpy as np,published
T={w:published.tables(w) for w in("dev","new","later","last")}
def load(part):
    o=dict(life=[],dev=[],kept=[])
    for w in T:
        for i,(k,nm,v,R,f) in enumerate(T[w]): h=zlib.crc32(f"phys {k}".encode())%6; len(R)<7 and o["life" if h<3 else "dev" if h<4 else "kept"].append(dict(id=f"phys {k}",at=(w,i),d=len(R),e=nm))
    return o[part]
def rows(p,n=400,sc=.01,again=0):
    _,_,_,R,f=T[p["at"][0]][p["at"][1]]; s=zlib.crc32(p["id"].encode())+again; X,y=published.rows(R,f,s,n); return X,y+sc*np.std(y)*np.random.default_rng(s+1).normal(size=len(y)),y
