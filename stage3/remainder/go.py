"""python3 go.py base <data> <out>                         first pass: every part once on every question, nothing kept
   python3 go.py second <data> <base out> <arm> <s> <out> [part of]   the questions still open, in order. arm: shared|complete [-nomem] [-net|-lin|-rand]
Nothing here reads a hidden answer; judge.py does."""
import sys,json,time; from ledger import *
BT=5.
def first(T,out):
    R={}
    for n,(X,Y) in T.items():
        t=cpu(); led=Ledger(X,Y,t+1e9); r,st,b=table(X,Y,BT); tc=cpu()-t; how="table"
        if r is None:
            r,_,_=old(X,Y,.5); how="old: list composition"
            if r is None: r,_,_=old(X,Y,.5,fold=True); how="old: self-reference"
        R[n]=dict(cpu=round(cpu()-t,2),table=st,how=how if r is not None else None,law=say(r) if r is not None else None,prog=pack(r) if r is not None else None,pred=runs(r,X[16:]) if r is not None else None); json.dump(R,open(out,"w"))
def second(T,B,arm,R,out,part=0,of=1):
    from allot import Picture
    mode,*opt=arm.split("-"); names=list(T); mem={n:unpack(B[n]["prog"]) for n in names if B[n]["prog"]}; memory=[]
    probe=[x for n in names for x in T[n][0][:2]][:60]; builtin={tuple(lop(o,x) for x in probe) for o in OPS[1:13]}; seen={tuple(probe)}; plainop=set()
    def keep(k):
        key=tuple(runs(k,probe))
        if "nomem" in opt or key in seen or sum(z is None for z in key)>len(key)/2 or len(set(key))<4: return 0
        seen.add(key); memory.append(k); key in builtin and plainop.add(k); return 1
    [keep(mem[n]) for n in names if n in mem]; kept0=len(memory); parts_kept=0
    kind=next((k for k in("net","lin","rand","none") if k in opt),"net"); Xs=[x for n in names for x in T[n][0]]; pic=None if kind=="none" else Picture(kind,[] if "nomem" in opt else memory,Xs); rule=plain if pic is None else pic.rule; open_=[n for n in names if not B[n]["prog"] and ("made" not in opt or n[0]=="m")]; learn=(pic.cpu if pic else 0)/max(1,len(open_)); O=dict(arm=arm,learn=round(pic.cpu if pic else 0,1),memory=len(memory),rows={})
    for n in open_[part::of]:
        X,Y=T[n]; t=cpu(); led=Ledger(X,Y,t+R-learn); extra=sorted((k for k in memory if k not in plainop),key=L.bits)[:40]
        if mode=="shared": shared(led,extra,rule,BT,memory)
        else: complete(led,extra,rule,BT)
        v=led.verdict(); r=v and v["node"]; full=keep(r) if r is not None else 0; pk=sum(keep(k) for k in led.keep) if mode=="shared" and "whole" not in opt else 0; parts_kept+=pk; O.update(kept_after=len(memory),parts_kept=parts_kept); O["rows"][n]=dict(cpu=round(cpu()-t-led.free,2),again=round(led.free,2),why_open=led.why,how=v and v["how"],law=v and v["law"],bits=v and round(v["bits"],1),why=v and v.get("why"),law2=v and v.get("law2"),pred=runs(r,X[16:]) if r is not None else None,log=led.log,kinds=getattr(led,"kinds",None),also=[(round(b,1),h,say(k)) for b,k,_,h in led.whole[1:4]]); json.dump(O,open(out,"w"))
if __name__=="__main__":
    T,_=tasks(sys.argv[2]); del _
    if sys.argv[1]=="base": first(T,sys.argv[3])
    else: second(T,json.load(open(sys.argv[3])),sys.argv[4],float(sys.argv[5]),sys.argv[6],*map(int,sys.argv[7:9]))
