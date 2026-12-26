import sys; sys.path[:0]=["/home/claude/neumann/stage3/whole"]; from whole import *; import made; sys.path.append(HW+"/../joint"); from eye import by_eye,Plain
import beats as B; T=Tongue("own"); one.HUMAN=False; P_=by_eye(Plain()); res={}
def show(nm,Sc,st,info,E,s): f=[max([float(B.match(Sc.t[c.kind>=0]+o,e)) for c in st.C for o in(-.04,-.02,0,.02,.04)] or [0]) for e in E]; res.setdefault(nm,[]).append((f[1],info["bits"],info["cpu"],f[0])); print(s,f"{nm:22}","strong, weak F1",np.round(f,2),"bits",round(info["bits"]),"cpu",round(info["cpu"],1),"causes",[c.n for c in st.C],info["stat"],flush=True)
for s in range(int(sys.argv[1]),int(sys.argv[2])):
    x,E,Lw=made.scene(s,40); Sc=B.Beats(B.together(x)); print("law of the weak",Lw[1],[len(e) for e in E],flush=True)
    st,i=whole(Sc,P_,2.); show("eye alone",Sc,st,i,E,s); st,i=whole(Sc,P_,2.,T); show("both ways",Sc,st,i,E,s)
    for c in st.C:
        if c.rule: print("     ",c.n,{k:str(l.show()[0])[:230] for k,l in c.rule.laws.items()})
for k,v in res.items(): print(k,np.round(np.mean(v,0),3))
