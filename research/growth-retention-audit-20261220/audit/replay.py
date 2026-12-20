"""Audit harness only; original imported NEUMANN solver is never edited."""
import time
START=time.process_time()
import argparse, json, os, sys, pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
FROZEN=ROOT/'frozen'/'stage3'
sys.path.insert(0,str(FROZEN))
os.chdir(FROZEN)
import l3p1 as P
import loop3

def run(arm):
    data=json.loads((FROZEN/'results/L3/ar58/streams.json').read_text())
    n_tasks=len(data['REL'])
    assert n_tasks==75
    loop3.set_dom('nat')
    lib,meta={},{}
    out=ROOT/'audit'/'runs'
    out.mkdir(exist_ok=True)
    with (out/f'{arm}.jsonl').open('x') as fp:
        for i,o in enumerate(data['REL']):
            t0=time.process_time()
            off=o['offset']; vals=o['terms']
            assert len(vals)>=30
            tab={off+j:vals[j] for j in range(16)}
            if arm=='RESET':
                lib,meta={},{}
            if arm=='HUMAN':
                lib={}
                for b in data['human'].get(o['id'],[]):
                    bt={b['offset']+j:v for j,v in enumerate(b['terms'])}
                    lib['H'+b['id']]=(lambda bt:lambda n:bt.get(n))(bt)
                active=list(lib)
            else:
                active=[c for c in lib if meta[c]['promoted'] or i-meta[c]['last']<=P.W]
            formed=[]
            s0=time.process_time()
            if arm=='HUMAN':
                s=P.direct(tab,lib,active,s0+3.0)
            else:
                s=P.solve(tab,lib,active,0,'STD' if arm=='STD' else 'ML',s0+3.0,formed)
            scpu=time.process_time()-s0
            pred=None; used=[]; layers=0; used_formed=False
            if s is not None:
                f=P.build_fn(tab,s,lib)
                # No observed future labels are passed here.
                pred=[f(off+j) for j in range(16,30)]
                used=sorted(P.uses(s))
                layers=P.residual_layers(s)
                used_formed=any(meta.get(c,{}).get('kind')=='formed' for c in used)
                for c in used:
                    if c in meta:
                        meta[c]['used_by'].add(o['id']);meta[c]['last']=i
                        if len(meta[c]['used_by'])>=2:meta[c]['promoted']=True
                if arm!='HUMAN':
                    dep=1+max([meta[c]['depth'] for c in used if c in meta] or [0])
                    cid='L'+o['id']
                    lib[cid]=f
                    meta[cid]={'kind':'law','depth':dep,'source':o['id'],'used_by':set(),'born':i,'last':i,'promoted':False}
                    if arm in ('KEEP','RESET'):
                        for k,(r,sub) in enumerate(formed):
                            fid=f"F{o['id']}_{k}"
                            lib[fid]=P.build_fn(r,sub,lib)
                            meta[fid]={'kind':'formed','depth':dep,'source':o['id'],'used_by':set(),'born':i,'last':i,'promoted':False}
            row={'i':i,'id':o['id'],'role':o['role'],'cpu':time.process_time()-t0,'search_cpu':scpu,'pred':pred,
                 'struct':P.show(s) if s else None,'used':used,'used_formed':used_formed,'layers':layers,
                 'active':len(active),'library':len(lib)}
            fp.write(json.dumps(row)+'\n'); fp.flush()
            print(arm,i+1,round(row['cpu'],3),flush=True)
    (out/f'{arm}_process.json').write_text(json.dumps({'arm':arm,'n':n_tasks,'process_cpu':time.process_time()-START}))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('arm',choices=['KEEP','RESET','STD','HUMAN']);run(ap.parse_args().arm)
