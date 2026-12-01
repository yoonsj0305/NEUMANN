// Relation equivalence discovery: induce a compressed repeated coordinate class model.
// Shared over all tasks; no task IDs or target outputs; developer supplied model class.
function periodic(task){
 const start=Date.now(),meter={regions:0,models:0,cell_visits:0};
 const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 const clone=g=>g.map(r=>r.slice());
 function regions(g,split){
  let H=g.length,W=g[0].length,res=[];
  function go(r0,c0,r1,c1,depth){
   if(r0>r1||c0>c1)return;
   let h=r1-r0+1,w=c1-c0+1;
   if(depth<8&&split){
    let rs=[],cs=[];
    for(let r=r0;r<=r1;r++)if(w>=2&&Array.from({length:w},(_,i)=>g[r][c0+i]).every(v=>v===g[r][c0]))rs.push(r);
    for(let c=c0;c<=c1;c++)if(h>=2&&Array.from({length:h},(_,i)=>g[r0+i][c]).every(v=>v===g[r0][c]))cs.push(c);
    // Partition at uniform observed rows/columns, leaving separators unmodified.
    if(rs.length&&rs.length<h){let a=r0;for(let z of [...rs,r1+1]){if(a<z)go(a,c0,z-1,c1,depth+1);a=z+1;}return;}
    if(cs.length&&cs.length<w){let a=c0;for(let z of [...cs,c1+1]){if(a<z)go(r0,a,r1,z-1,depth+1);a=z+1;}return;}
    if(rs.length===h||cs.length===w)return;
   }
   res.push([r0,c0,r1,c1]);
  }
  go(0,0,H-1,W-1,0);return res;
 }
 function predict(g,cfg){
  const out=clone(g);
  for(let [r0,c0,r1,c1] of regions(g,cfg.split)){
   meter.regions++;let h=r1-r0+1,w=c1-c0+1,n=h*w;
   let best={cost:n,err:0,grid:null};
   for(let axis of [0,1]){
    let L=axis?w:h,other=axis?h:w;
    for(let p=1;p<=Math.floor(L/cfg.repeats);p++){
     meter.models++;
     let counts=Array.from({length:p*other},()=>Array(10).fill(0));
     for(let i=0;i<h;i++)for(let j=0;j<w;j++){let k=axis?i*p+j%p:j*p+i%p;counts[k][g[r0+i][c0+j]]++;meter.cell_visits++;}
     let labels=counts.map(a=>a.indexOf(Math.max(...a)));
     let err=n-counts.reduce((a,x)=>a+Math.max(...x),0);
     // Model length counts one color token per prototype position; a repair costs cfg.penalty tokens.
     let cost=p*other+cfg.penalty*err;
     if(err/n>cfg.maxfrac||cost>=best.cost)continue;
     best={cost,err,grid:Array.from({length:h},(_,i)=>Array.from({length:w},(_,j)=>labels[axis?i*p+j%p:j*p+i%p]))};
    }
   }
   if(best.grid)for(let i=0;i<h;i++)for(let j=0;j<w;j++)out[r0+i][c0+j]=best.grid[i][j];
  }
  return out;
 }
 const configs=[];for(let split of [false,true])for(let repeats of [2,3,4])for(let penalty of [2,4,8])for(let maxfrac of [.125,.25])configs.push({split,repeats,penalty,maxfrac});
 const train=task.train;
 if(train.some(p=>p.input.length!==p.output.length||p.input[0].length!==p.output[0].length))return {chosen:null,outputs:null,candidates:[],loo:0,meter,wall_ms:Date.now()-start};
 const all=configs.map(cfg=>({cfg,fit:train.map(p=>eq(predict(p.input,cfg),p.output))}));
 // Prefer larger repeated support, fewer edits and higher penalty; deterministic.
 all.sort((a,b)=>b.cfg.repeats-a.cfg.repeats||b.cfg.penalty-a.cfg.penalty||a.cfg.maxfrac-b.cfg.maxfrac||Number(a.cfg.split)-Number(b.cfg.split));
 const candidates=all.filter(a=>a.fit.every(Boolean));let loo=0;
 for(let i=0;i<train.length;i++){let a=all.find(a=>a.fit.every((v,j)=>j===i||v));loo+=+(a?.fit[i]??false);}
 const chosen=candidates[0]?.cfg??null;
 return {chosen,outputs:chosen?task.test.map(p=>predict(p.input,chosen)):null,candidates:candidates.map(a=>a.cfg),loo,meter,wall_ms:Date.now()-start};
}
if(typeof module!=="undefined")module.exports={periodic};
