"""The true systems, kept apart from NEUMANN: public engineering simulators (EPANET through wntr, AC power flow through pandapower) run in a process of their own. NEUMANN gets readings of instruments, may ask for a change to be carried out, and every request is counted.
As a program (in the environment that has the simulators): reads one request per line, answers one line."""
import sys,json,os,subprocess,numpy as np
HANOI=([0,890,850,130,725,1005,1350,550,525,525,500,560,940,615,280,310,865,1345,60,1275,930,485,1045,820,170,900,370,290,360,360,105,805],
 [(1,2,100),(2,3,1350),(3,4,900),(4,5,1150),(5,6,1450),(6,7,450),(7,8,850),(8,9,850),(9,10,800),(10,11,950),(11,12,1200),(12,13,3500),(10,14,800),(14,15,500),(15,16,550),(16,17,2730),(17,18,1750),(18,19,800),(19,3,400),(3,20,2200),(20,21,1500),(21,22,500),(20,23,2650),(23,24,1230),(24,25,1300),(25,26,850),(26,27,300),(27,16,750),(23,28,1500),(28,29,2000),(29,30,1600),(30,31,150),(31,32,860),(32,25,950)])
PY=os.environ.get("NETPY","/home/claude/netenv/bin/python")
class World:
    """the other end: World("water Net3").ask(op="observe",...)"""
    def __init__(s,name): s.p=subprocess.Popen([PY,"-W","ignore",os.path.abspath(__file__),name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True); s.n=0; s.what=json.loads(s.p.stdout.readline())
    def ask(s,**k): s.p.stdin.write(json.dumps(k)+"\n"); s.p.stdin.flush(); s.n+=1; return json.loads(s.p.stdout.readline())
    def close(s): s.p.stdin.close(); s.p.wait()
# ---------------------------------------------------------------- inside the other process
def water(name):
    import wntr,tempfile; d=os.path.dirname(wntr.__file__)+"/library/networks/"; tmp=tempfile.mkdtemp()
    if name=="Hanoi":
        wn=wntr.network.WaterNetworkModel(); wn.add_reservoir("1",base_head=100.)
        for i,q in enumerate(HANOI[0][1:],2): wn.add_junction(str(i),base_demand=q/3600,elevation=0.)
        for k,(a,b,l) in enumerate(HANOI[1],1): wn.add_pipe(str(k),str(a),str(b),length=l,diameter=40*.0254,roughness=130,minor_loss=0)
    else: wn=wntr.network.WaterNetworkModel(d+name+".inp")
    wn.options.time.duration=0; wn.options.hydraulic.demand_multiplier=1.; wn.options.hydraulic.pattern=None
    for c in list(wn.control_name_list): wn.remove_control(c)
    J=wn.junction_name_list; base={j:sum(t.base_value*(np.mean(t.pattern.multipliers) if t.pattern is not None else 1.) for t in wn.get_node(j).demand_timeseries_list) for j in J}
    for j in J:
        n=wn.get_node(j)
        while len(n.demand_timeseries_list)>1: del n.demand_timeseries_list[-1]
        n.demand_timeseries_list[0].base_value=base[j]; n.demand_timeseries_list[0].pattern_name=None
    kind=lambda l:"pipe" if l in wn.pipe_name_list else "pump" if l in wn.pump_name_list else "valve"; L=wn.link_name_list
    fixed={n:float(wn.get_node(n).base_head) for n in wn.reservoir_name_list}; fixed.update({n:float(wn.get_node(n).elevation+wn.get_node(n).init_level) for n in wn.tank_name_list}); st0={l:wn.get_link(l).initial_status for l in L}
    what=dict(kind="water",nodes=wn.node_name_list,elevation={n:float(getattr(wn.get_node(n),"elevation",0) or 0) for n in wn.node_name_list},xy={n:list(map(float,wn.get_node(n).coordinates)) for n in wn.node_name_list},fixed=fixed,demand=base,tanks={n:[float(wn.get_node(n).min_level),float(wn.get_node(n).max_level)] for n in wn.tank_name_list},links=[dict(name=l,a=wn.get_link(l).start_node_name,b=wn.get_link(l).end_node_name,kind=kind(l),open=str(st0[l])!="Closed",**({"length":float(wn.get_link(l).length),"diameter":float(wn.get_link(l).diameter),"rough":float(wn.get_link(l).roughness)} if kind(l)=="pipe" else {})) for l in L])
    from wntr.network.base import LinkStatus
    def run(demand={},tank={},closed=(),opened=(),diameter={},rough={},new=()):
        """demand: factor per node; tank: level; new: pipes that were not there (name, a, b, length, diameter, rough)"""
        keep={}
        for j in J: wn.get_node(j).demand_timeseries_list[0].base_value=base[j]*demand.get(j,demand.get("*",1.))
        for t in wn.tank_name_list: keep[t]=wn.get_node(t).init_level; wn.get_node(t).init_level=tank.get(t,keep[t])
        for l in L: wn.get_link(l).initial_status=LinkStatus.Closed if l in closed else LinkStatus.Open if l in opened else st0[l]
        old={l:wn.get_link(l).diameter for l in diameter}
        for l,v in diameter.items(): wn.get_link(l).diameter=v
        for nm,a,b,le,di,ro in new: wn.add_pipe(nm,a,b,length=le,diameter=di,roughness=ro)
        try: r=wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=tmp+"/x"); h=r.node["head"].iloc[0]; q=r.link["flowrate"].iloc[0]; o=dict(head={k:float(v) for k,v in h.items()},flow={k:float(v) for k,v in q.items()},ok=True)
        except Exception as e: o=dict(ok=False,error=str(e)[:200])
        for nm,*_ in new: wn.remove_link(nm)
        for l,v in old.items(): wn.get_link(l).diameter=v
        for t,v in keep.items(): wn.get_node(t).init_level=v
        return o
    return what,run
def power(name):
    import pandapower as pp,pandapower.networks as pn; net=getattr(pn,name)(); net=net[0] if isinstance(net,tuple) else net
    if name=="mv_oberrhein": # line switches become line states
        for i,s in net.switch.iterrows():
            if s.et=="l" and not s.closed: net.line.loc[s.element,"in_service"]=False
        net.switch.drop(net.switch.index[net.switch.et=="l"],inplace=True)
    pp.runpp(net,numba=False); P0=net.load[["p_mw","q_mvar"]].copy(); S0=net.sgen[["p_mw","q_mvar"]].copy() if len(net.sgen) else None; on0=net.line.in_service.copy(); W=net.line
    xy={}
    try:
        for b in net.bus.index: g=json.loads(net.bus.geo.at[b]); xy[str(b)]=list(map(float,g["coordinates"]))
    except Exception: pass
    # nodes that are fed directly (behind the transformer) hold their potential
    vm=net.res_bus.vm_pu; src=[int(b) for b in (net.trafo.lv_bus if len(net.trafo) else net.ext_grid.bus)]
    what=dict(kind="power",nodes=[str(b) for b in net.bus.index if b in set(W.from_bus)|set(W.to_bus)],xy=xy,kv=float(net.bus.vn_kv[W.from_bus.iloc[0]]),source=[str(b) for b in src],links=[dict(name=str(i),a=str(r.from_bus),b=str(r.to_bus),kind="line",open=bool(r.in_service),r=float(r.r_ohm_per_km*r.length_km/r.parallel),x=float(r.x_ohm_per_km*r.length_km/r.parallel),length=float(r.length_km),limit=float(r.max_i_ka)) for i,r in W.iterrows()],load={})
    for i,r in P0.iterrows(): b=str(net.load.bus[i]); a=what["load"].setdefault(b,[0.,0.]); a[0]+=float(r.p_mw*net.load.scaling[i]); a[1]+=float(r.q_mvar*net.load.scaling[i])
    if S0 is not None:
        for i,r in S0.iterrows(): b=str(net.sgen.bus[i]); a=what["load"].setdefault(b,[0.,0.]); a[0]-=float(r.p_mw*net.sgen.scaling[i]); a[1]-=float(r.q_mvar*net.sgen.scaling[i])
    def run(load={},closed=(),opened=(),new=()):
        """load: factor per node; closed (switched on) / opened (switched off) lines; new: (name, a, b, r, x)"""
        for i in P0.index: f=load.get(str(net.load.bus[i]),load.get("*",1.)); net.load.loc[i,"p_mw"]=P0.p_mw[i]*f; net.load.loc[i,"q_mvar"]=P0.q_mvar[i]*f
        net.line["in_service"]=on0
        for l in closed: net.line.loc[int(l),"in_service"]=True
        for l in opened: net.line.loc[int(l),"in_service"]=False
        add=[]
        for nm,a,b,r,x in new: add.append(pp.create_line_from_parameters(net,int(a),int(b),1.,r,x,0.,1.))
        try:
            pp.runpp(net,numba=False); R=net.res_line; o=dict(ok=bool(np.isfinite(net.res_bus.vm_pu[[int(n) for n in what["nodes"]]]).all()),v={n:float(net.res_bus.vm_pu[int(n)]) for n in what["nodes"]},line={str(i):[float(R.p_from_mw[i]),float(R.q_from_mvar[i]),float(R.p_to_mw[i]),float(R.q_to_mvar[i]),float(R.i_ka[i])] for i in net.line.index if net.line.in_service[i] and i not in add},loss=float(np.nansum(R.pl_mw)))
            for (nm,*_),i in zip(new,add): o["line"][nm]=[float(R.p_from_mw[i]),float(R.q_from_mvar[i]),float(R.p_to_mw[i]),float(R.q_to_mvar[i]),float(R.i_ka[i])]
        except Exception as e: o=dict(ok=False,error=str(e)[:200])
        for i in add: net.line.drop(i,inplace=True)
        return o
    return what,run
if __name__=="__main__":
    k,name=sys.argv[1].split(" ",1); out=sys.stdout; sys.stdout=sys.stderr; what,run=(water if k=="water" else power)(name); print(json.dumps(what),file=out,flush=True)
    for l in sys.stdin: print(json.dumps(run(**json.loads(l))),file=out,flush=True)
