"""World by world from replay.py's model, a check of its cube against the measured arm without memory, and how many worlds would be needed.  python3 power.py"""
import io,contextlib,math,random
with contextlib.redirect_stdout(io.StringIO()): from replay import *
import replay
rule=rules["called before, or kept in the last cycle"]; rec=rules["recency only: kept in the last cycle"]; out=[]
real=replay.worlds
for name,ws in(("LOOP-2 int",range(1,6)),("G0 int",range(1,5))):
    for w in ws:
        replay.worlds=lambda w=w,name=name:(z for z in real() if z[0]==name and z[1]==w)
        r=J(f"results/LOOP2/B_int_latent_w{w}.json") if name[0]=="L" else J(f"combine/g0/run/w{w}.json"); c=sum(h["cpu"] for h in r["hist"]); a=go(name,rule,"end"); b=go(name,rec,"end"); out.append((name,w,c,a[0],b[0])); print(f"{name} {w}: base {c:.0f} s | rule x{a[0]:.2f}, late {a[1]} | recency x{b[0]:.2f}, late {b[1]}")
replay.worlds=real
m=t=0
for w in range(1,6):
    x=J(f"arch/check1/run/int_w{w}.json"); v=sum(l["V_cpu"] for l in x["levels"] if l["budget"]<=960000 and "V" in l["arms"]); b=sum(h["cpu"] for h in J(f"results/LOOP2/B_int_latent_w{w}.json")["hist"])*x["ratio"]; m+=v; t+=b
print(f"check of the cube: arm without memory, measured {m/t:.2f} of the base's CPU up to the same largest budget; the model said {go('LOOP-2 int',rules['all rest (no memory)'],'never')[0]:.2f} (that arm also has more unsolved tasks)")
r=random.Random(2)
for n in(8,10,12,16):
    k=0; g=0
    for _ in range(400):
        W=[(c,x*math.exp(r.gauss(0,.25))) for _,_,c,x,_ in r.choices(out,k=n)]; s=sorted((lambda q:sum(c*x for c,x in q)/sum(c for c,_ in q))(r.choices(W,k=n)) for _ in range(300)); k+=s[292]<.9; l=sorted(math.exp(sum(math.log(x) for _,x in q)/n) for q in(r.choices(W,k=n) for _ in range(300))); g+=l[292]<.9
    print(f"{n} worlds, if the model were true (with 25% noise): upper bound of the total below 0.9 in {100*k/400:.0f}% , of the geometric mean in {100*g/400:.0f}%")
