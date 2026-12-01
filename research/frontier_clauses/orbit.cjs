// Source-only induction of sparse relational edit clauses. No task ID, no target output.
function induce(task,radius){
 const started=Date.now(),meter={atoms:0,bitset_intersections:0,clause_trials:0,fit_calls:0,clauses:0};
 const shape=g=>[g.length,g[0].length],same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 if(task.train.some(p=>!same(shape(p.input),shape(p.output))))return {status:"UNSUPPORTED_SHAPE",chosen:null,meter,wall_ms:Date.now()-started};
 const offsets=[];for(let dr=-radius;dr<=radius;dr++)for(let dc=-radius;dc<=radius;dc++)offsets.push([dr,dc]);
 offsets.sort((a,b)=>Math.abs(a[0])+Math.abs(a[1])-Math.abs(b[0])-Math.abs(b[1])||a[0]-b[0]||a[1]-b[1]);
 const pc=v=>{v-=(v>>>1)&0x55555555;v=(v&0x33333333)+((v>>>2)&0x33333333);return (((v+(v>>>4))&0x0f0f0f0f)*0x01010101)>>>24;};
 const rank=g=>{let counts=Array(10).fill(0);for(let row of g)for(let v of row)counts[v]++;return Array.from({length:10},(_,i)=>i).filter(i=>counts[i]).sort((a,b)=>counts[b]-counts[a]||a-b);};
 function context(g,mode){
   const pal=rank(g), enc=v=>v<0?10:mode==="raw"?v:pal.indexOf(v)>=0?pal.indexOf(v):11+v;
   const dec=v=>mode==="raw"?v:v<10?pal[v]:v-11;
   return {g,pal,enc,dec};
 }
 function sample(p,mode){let x=context(p.input,mode);return p.input.flatMap((row,r)=>row.map((v,c)=>({x,r,c,base:x.enc(v),y:x.enc(p.output[r][c])}))); }
 // Choose an orbit representative using only the input patch, never the label.
 // All eight D4 orientations are compared; the full relative offset vector determines the representative.
 const group=[(r,c)=>[r,c],(r,c)=>[c,-r],(r,c)=>[-r,-c],(r,c)=>[-c,r],(r,c)=>[r,-c],(r,c)=>[-r,c],(r,c)=>[c,r],(r,c)=>[-c,-r]];
 const perms=group.map(f=>offsets.map(([r,c])=>{let [dr,dc]=f(r,c);return offsets.findIndex(([a,b])=>a===dr&&b===dc);}));
 function read(row,i){
   if(!row.orbit){
     let vals=offsets.map(([dr,dc])=>row.x.enc(row.x.g[row.r+dr]?.[row.c+dc]??-1)),best=perms[0];
     for(let p of perms.slice(1)){
       for(let k=0;k<p.length;k++){if(vals[p[k]]===vals[best[k]])continue;if(vals[p[k]]<vals[best[k]])best=p;break;}
     }
     row.orbit=best.map(j=>vals[j]);
   }
   return row.orbit[i];
 }
 function truth(row,a){let v=read(row,a[0]);let ok=a[1]===-1?v===row.base:v===a[1];return a[2]?!ok:ok;}
 function build(rows){
   let n=rows.length,W=Math.ceil(n/32),atoms=[],all=new Uint32Array(W);
   for(let i=0;i<n;i++)all[i>>>5]|=1<<(i&31);
   for(let o=0;o<offsets.length;o++){
     const maps=new Map();for(let i=0;i<n;i++){
       let v=read(rows[i],o);if(!maps.has(v))maps.set(v,new Uint32Array(W));maps.get(v)[i>>>5]|=1<<(i&31);
       if(v===rows[i].base){if(!maps.has(-1))maps.set(-1,new Uint32Array(W));maps.get(-1)[i>>>5]|=1<<(i&31);}
     }
     for(let [v,bits] of maps){
       for(let neg of [0,1]){
         let m=neg?Uint32Array.from(bits,(x,j)=>all[j]^x):bits;
         let count=0;for(let x of m)count+=pc(x);
         if(count>0&&count<n)atoms.push({a:[o,v,neg],m});
       }
     }
   }
   meter.atoms+=atoms.length;
   return {atoms,all,W,n};
 }
 function fit(pairs,mode){
   meter.fit_calls++;const rows=pairs.flatMap(p=>sample(p,mode)),B=build(rows),{atoms,W,n}=B;
   const mask=fn=>{let a=new Uint32Array(W);for(let i=0;i<n;i++)if(fn(rows[i]))a[i>>>5]|=1<<(i&31);return a;};
   const count=a=>{let n=0;for(let x of a)n+=pc(x);return n;};
   const inter=(a,b)=>{let n=0;for(let j=0;j<W;j++)n+=pc(a[j]&b[j]);meter.bitset_intersections++;return n;};
   const and=(a,b)=>Uint32Array.from(a,(v,j)=>v&b[j]);
   const labels=[...new Set(rows.filter(r=>r.y!==r.base).map(r=>r.y))].sort((a,b)=>a-b);
   let rules=[],unexplained=0;
   for(let y of labels){
     let pos=mask(r=>r.y===y&&r.base!==y),neg=mask(r=>r.y!==y);
     for(let round=0;round<12&&count(pos);round++){
       const P=count(pos),N=count(neg);
       const pool=atoms.map((a,i)=>({i,p:inter(pos,a.m),n:inter(neg,a.m)})).filter(t=>t.p>0&&t.n<N);
       pool.sort((a,b)=>(b.p/P-b.n/Math.max(1,N))-(a.p/P-a.n/Math.max(1,N))||b.p-a.p||a.i-b.i);
       // Bound search; learn coordinate tests, not a per-task template.
       const top=pool.slice(0,96).map(t=>t.i);
       let beam=[{p:pos,n:neg,pc:P,nc:N,ids:[]}],best=null;
       for(let depth=1;depth<=4&&beam.length;depth++){
         let next=[],seen=new Set();
         for(let q of beam)for(let i of top){
           if(q.ids.includes(i))continue;
           let p=inter(q.p,atoms[i].m),n=inter(q.n,atoms[i].m);meter.clause_trials++;
           if(!p||n===q.nc)continue;
           let ids=[...q.ids,i].sort((a,b)=>a-b),key=ids.join(",");
           if(seen.has(key))continue;seen.add(key);
           if(n===0){
             if(!best||p>best.pc||p===best.pc&&ids.length<best.ids.length)best={ids,pc:p,p:and(q.p,atoms[i].m)};
           }else if(!best||p>best.pc)next.push({ids,pc:p,nc:n,p:and(q.p,atoms[i].m),n:and(q.n,atoms[i].m)});
         }
         next.sort((a,b)=>(b.pc/P-b.nc/Math.max(1,N))-(a.pc/P-a.nc/Math.max(1,N))||b.pc-a.pc||a.nc-b.nc);
         beam=next.slice(0,6);
         if(best?.pc===P)break;
       }
       if(!best)break;
       rules.push({y,tests:best.ids.map(i=>atoms[i].a),coverage:best.pc});meter.clauses++;
       pos=Uint32Array.from(pos,(v,j)=>v&~best.p[j]);
     }
     unexplained+=count(pos);
   }
   return {mode,rules,unexplained,complexity:rules.reduce((s,r)=>s+1+r.tests.length,0)};
 }
 function predict(m,g){
   const x=context(g,m.mode);let conflicts=0,invalid=0;
   const grid=g.map((row,r)=>row.map((v,c)=>{
     const q={x,r,c,base:x.enc(v)},ys=new Set(m.rules.filter(z=>z.tests.every(a=>truth(q,a))).map(z=>z.y));
     if(ys.size>1){conflicts++;return v;}
     if(!ys.size)return v;
     const y=x.dec([...ys][0]);if(!Number.isInteger(y)||y<0||y>9){invalid++;return v;}return y;
   }));
   return {grid,conflicts,invalid};
 }
 function score(m,pairs){let exact=0,correct=0,total=0,edit_correct=0,edit_total=0,conflicts=0;
   for(let p of pairs){const out=predict(m,p.input);conflicts+=out.conflicts+out.invalid;exact+=+same(out.grid,p.output);for(let i=0;i<p.output.length;i++)for(let j=0;j<p.output[i].length;j++){let ok=out.grid[i][j]===p.output[i][j];correct+=+ok;total++;if(p.input[i][j]!==p.output[i][j]){edit_total++;edit_correct+=+ok;}}}
   return {exact,correct,total,edit_correct,edit_total,conflicts};
 }
 let candidates=[];
 for(let mode of ["raw","rank"]){
   let m=fit(task.train,mode),train=score(m,task.train);
   let loo={exact:0,correct:0,total:0,edit_correct:0,edit_total:0,conflicts:0};
   // LOO is only evaluated on fully fitted candidates, not on target data.
   if(train.exact===task.train.length)for(let i=0;i<task.train.length;i++){
     let q=fit(task.train.filter((_,j)=>j!==i),mode),s=score(q,[task.train[i]]);
     for(let k in loo)loo[k]+=s[k];
   }
   candidates.push({m,train,loo});
 }
 candidates.sort((a,b)=>b.train.exact-a.train.exact||b.loo.exact-a.loo.exact||(b.loo.edit_correct/Math.max(1,b.loo.edit_total)-a.loo.edit_correct/Math.max(1,a.loo.edit_total))||b.train.edit_correct-a.train.edit_correct||a.m.complexity-b.m.complexity);
 const best=candidates[0],chosen=best.train.exact===task.train.length?task.test.map(p=>predict(best.m,p.input)):null;
 return {status:chosen?"PREDICTED":"ABSTAIN_INEXACT_SOURCE",chosen,model:best.m,train:best.train,loo:best.loo,alternatives:candidates.map(z=>({mode:z.m.mode,train:z.train,loo:z.loo,complexity:z.m.complexity,unexplained:z.m.unexplained})),meter,wall_ms:Date.now()-started};
}
if(typeof module!=="undefined")module.exports={induce};
