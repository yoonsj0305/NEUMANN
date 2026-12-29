"""More true systems in a process of their own (OpenSees for frames that bend their law and move while they are loaded; pandapipes for real gas). NEUMANN gets what instruments show."""
import sys,json,os,subprocess,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path.append(H+"/../../prototype4")
PY=os.environ.get("NETPY","/home/claude/netenv/bin/python")
class World:
    def __init__(s,name): s.p=subprocess.Popen([PY,"-W","ignore",os.path.abspath(__file__),name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True); s.n=0; s.what=json.loads(s.p.stdout.readline())
    def ask(s,**k): s.p.stdin.write(json.dumps(k)+"\n"); s.p.stdin.flush(); s.n+=1; return json.loads(s.p.stdout.readline())
    def close(s): s.p.stdin.close(); s.p.wait()
def frame(name):
    import openseespy.opensees as o; nx,ny=4,3; P=[(x*1.,y*1.) for x in range(nx+1) for y in range(ny)]; T=[]
    for x in range(nx+1):
        for y in range(ny):
            i=x*ny+y
            if x<nx: T.append((i,i+ny))
            if y<ny-1 and x>0: T.append((i,i+1))
            if x<nx and y<ny-1: T+= [(i,i+ny+1),(i+1,i+ny)]
    rng=np.random.default_rng(3); A=rng.choice([4e-4,6e-4,9e-4,14e-4],len(T)); E,s0,al,n=70e9,120e6,.002,5. # aluminium-like: strain = stress/E + 0.002 (stress/120 MPa)^5
    what=dict(kind="frame",xy=P,parts=T,area=A.tolist(),held=[0,1,2]); sg=np.r_[np.linspace(1e6,60e6,12),np.linspace(65e6,300e6,48)]; ep=sg/E+al*(sg/s0)**n
    def run(load,area={},gone=()):
        """load: {joint: [Fx, Fy]}"""
        o.wipe(); o.model("basic","-ndm",2,"-ndf",2)
        for i,(x,y) in enumerate(P): o.node(i+1,x,y)
        for i in (0,1,2): o.fix(i+1,1,1)
        o.uniaxialMaterial("ElasticMultiLinear",1,0.,"-strain",*(-ep[::-1]).tolist(),0.,*ep.tolist(),"-stress",*(-sg[::-1]).tolist(),0.,*sg.tolist())
        for k,(a,b) in enumerate(T):
            if k not in gone: o.element("corotTruss",k+1,a+1,b+1,float(area.get(str(k),A[k])),1)
        o.timeSeries("Linear",1); o.pattern("Plain",1,1)
        for j,q in load.items(): o.load(int(j)+1,*map(float,q))
        o.system("BandGeneral"); o.numberer("RCM"); o.constraints("Plain"); o.test("NormDispIncr",1e-10,60); o.algorithm("Newton"); o.integrator("LoadControl",.05); o.analysis("Static"); ok=o.analyze(20)==0
        return dict(ok=ok,u=[[o.nodeDisp(i+1,1),o.nodeDisp(i+1,2)] for i in range(len(P))])
    return what,run
def gas(name):
    import pandapipes as pp; rng=np.random.default_rng(4); J=36; P=rng.uniform(0,20,(J,2)); D=np.linalg.norm(P[:,None]-P[None],axis=2); T=[]; lab=np.arange(J) # a made layout; the physics of the gas is the simulator's
    for i,j in sorted(((i,j) for i in range(J) for j in range(i)),key=lambda t:D[t]):
        if lab[i]!=lab[j]: T.append((i,j)); lab[lab==lab[i]]=lab[j]
    for i in range(J):
        for j in np.argsort(D[i])[1:4]:
            if (i,int(j)) not in T and (int(j),i) not in T and rng.random()<.45: T.append((i,int(j)))
    dia=rng.choice([.1,.15,.2,.3],len(T)); L=np.array([D[t] for t in T]); src=[0,1]; base=np.where(np.isin(np.arange(J),src),0,rng.uniform(.02,.1,J)); what=dict(kind="gas",xy=P.tolist(),parts=T,diameter=dia.tolist(),length=L.tolist(),held=src,load=base.tolist())
    net=pp.create_empty_network(fluid="hgas"); 
    for i in range(J): pp.create_junction(net,pn_bar=16,tfluid_k=288.15)
    for k,(a,b) in enumerate(T): pp.create_pipe_from_parameters(net,a,b,length_km=float(L[k]),inner_diameter_mm=float(dia[k]*1000),k_mm=.1)
    for i in src: pp.create_ext_grid(net,i,p_bar=16,t_k=288.15)
    for i in range(J): pp.create_sink(net,i,mdot_kg_per_s=float(base[i]))
    def run(load={},p=16.,diameter={},closed=()):
        for i in range(J): net.sink.loc[i,"mdot_kg_per_s"]=float(base[i]*load.get(str(i),load.get("*",1.)))
        net.ext_grid["p_bar"]=float(p); net.pipe["inner_diameter_mm"]=[float(diameter.get(str(k),dia[k])*1000) for k in range(len(T))]; net.pipe["in_service"]=[k not in closed for k in range(len(T))]
        try: pp.pipeflow(net,friction_model="nikuradse"); return dict(ok=True,p=net.res_junction.p_bar.tolist(),f=net.res_pipe.mdot_from_kg_per_s.tolist())
        except Exception as e: return dict(ok=False,error=str(e)[:200])
    return what,run
if __name__=="__main__":
    k=sys.argv[1]; out=sys.stdout; sys.stdout=sys.stderr; what,run=dict(frame=frame,gas=gas)[k](k); out.write(json.dumps(what)+"\n"); out.flush()
    for l in sys.stdin: out.write(json.dumps(run(**json.loads(l)))+"\n"); out.flush()
