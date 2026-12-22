import sys, math, statistics, contextlib, io
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_act as A
from nsub import run as R, solve as S
from nsub.ctx import Config, Context
rec=[]; per=[]
orig=A.direct_need
import ctypes
def wrapped(tab, lib, cids, ctx, t_end, depth, limit=None):
    a0=ctx.apps[0]; n0=ctx.stats.get("need",[0,0,0])[2]
    r=orig(tab, lib, cids, ctx, t_end, depth, limit)
    own=ctx.apps[0]-a0-(ctx.stats["need"][2]-n0) if "need" in ctx.stats else 0
    rec.append((depth,own/13,len(cids),A.LAST[0] if A.LAST else 0))
    return r
import re
src=open("/home/claude/neumann/stage3/l3pc_act.py").read()
# record how many own terms were in the index at the last matching round
src2=src.replace("            if s <= 2:                                     # later rounds","            LAST[:] = [sum(sz[:nl.value]) * len(zs) * 272]\n            if s <= 2:                                     # later rounds").replace("R_BOUND = 10 ** 15\n","R_BOUND = 10 ** 15\nLAST = []\n",1)
ns={"__name__":"act_probe","__file__":"/home/claude/neumann/stage3/l3pc_act.py"}
exec(compile(src2,"/home/claude/neumann/stage3/l3pc_act.py","exec"),ns)
tot=[];cur=[]
for stream in ("REL","REL59","UNREL59"):
    rows=[]
    dn=ns["direct_need"]
    def w(tab, lib, cids, ctx, t_end, depth, limit=None):
        ns["LAST"][:]=[]; r=dn(tab,lib,cids,ctx,t_end,depth,limit); rows.append(ns["LAST"][0] if ns["LAST"] else 0); return r
    S.direct=w; marks=[]
    def probe(i,o,tab,lib,meta,active): marks.append(len(rows))
    ctx=Context(Config(**dict(R.CONFIGS["C5S"],cpu=20.0)),"wu",ns["K"])
    with contextlib.redirect_stdout(io.StringIO()): out=R.run_stream(ns["FIT"][stream],"ML",ctx,None,probe)
    marks.append(len(rows))
    for t,a,b in zip(out,marks,marks[1:]):
        tot.append((t["struct"] is None,sum(rows[a:b])+t["apps"]/13)); cur.append(t["apps"]/13)
un=[x for u,x in tot if u]
print("unsolved tasks",len(un),"hypotheses compared per task: median 2^%.1f max 2^%.1f"%(math.log2(statistics.median(un)),math.log2(max(un))),"| candidates evaluated per task at most 2^%.1f"%math.log2(max(cur)))
al=[x for u,x in tot]; print("all: median 2^%.1f"%math.log2(statistics.median(al)))
