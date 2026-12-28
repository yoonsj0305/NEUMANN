"""LLM-SRBench, once its files are here (they are behind a form on huggingface.co/datasets/nnheui/llm-srbench): python3 srbench.py <folder with lsr_bench_data.hdf5> <split> <seconds> <lane> <of> [neumann|operon]
splits: lsr_transform, lsr_synth/bio_pop_growth, lsr_synth/chem_react, lsr_synth/matsci, lsr_synth/phys_osc.   NOT YET RUN ON THE REAL FILES. tested only on a file of the same shape made here (python3 srbench.py --self)"""
from core import *; import h5py
def go(folder,split,sec,lane,of,method="neumann",out="run"):
    f=h5py.File(folder+"/lsr_bench_data.hdf5","r")[split]; mem=None; R=[]
    if method=="neumann": from neumann import solve,Memory; mem=Memory()
    for i,n in enumerate(sorted(f)):
        if i%of!=lane: continue
        g={k:v[...].astype(float) for k,v in f[n].items()}; key=lambda *a:next((g[k] for k in a if k in g),None); tr,te,oo=key("train_data","train"),key("id_test_data","test_data","test"),key("ood_test_data"); X,Y=tr[:,1:],tr[:,0] # the first column is what is to be explained
        if method=="operon": from operon import run; P,tx,cp=run(X,Y,sec,1)
        else: z=solve(X,Y,sec=sec,seed=1,mem=mem,log=lambda t:None); P,tx,cp=z["predict"],z["text"],z["cpu"]
        acc=lambda D:float(np.max(np.abs((P(D[:,1:])-D[:,0])/D[:,0]))<=.1) if D is not None else None; r=dict(problem=n,split=split,method=method,id=nmse(P(te[:,1:]),te[:,0]) if te is not None else None,ood=nmse(P(oo[:,1:]),oo[:,0]) if oo is not None else None,acc=acc(te),text=tx,cpu=cp); R.append(r); print(r["problem"],r["id"],r["ood"],f"{cp:.0f}s",tx[:120],flush=True)
        json.dump(R,open(f"{out}/srbench_{method}_{split.replace('/','_')}_{lane}.json","w"))
    return R
if __name__=="__main__":
    if sys.argv[1]=="--self":
        d="/tmp/srb"; os.makedirs(d,exist_ok=True); r=np.random.default_rng(0); h=h5py.File(d+"/lsr_bench_data.hdf5","w")
        for k in range(2): X=r.uniform(.1,2,(3000,2)); y=-.3*X[:,1]**2*(k+1)+.5*np.sin(X[:,1])*np.exp(-.4*X[:,0]); a=np.c_[y,X]; [h.create_dataset(f"lsr_synth/chem_react/T{k}/{n}",data=a[i*1000:i*1000+1000]) for i,n in enumerate(("train_data","id_test_data","ood_test_data"))]
        h.close(); go(d,"lsr_synth/chem_react",25.,0,1,out="/tmp")
    else: go(sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),*(sys.argv[6:7]))
