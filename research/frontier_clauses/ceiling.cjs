// Exact empirical representation ceiling: no model fitting or target outputs.
function ceiling(task){
 const same=(a,b)=>a.length===b.length&&a[0].length===b[0].length;
 if(task.train.some(p=>!same(p.input,p.output)))return {status:"UNSUPPORTED_SHAPE"};
 const out={};const group=[(r,c)=>[r,c],(r,c)=>[c,-r],(r,c)=>[-r,-c],(r,c)=>[-c,r],(r,c)=>[r,-c],(r,c)=>[-r,c],(r,c)=>[c,r],(r,c)=>[-c,-r]];
 for(let radius of [1,4])for(let mode of ["raw","rank"])for(let orbit of [false,true]){
  if(radius===1&&orbit)continue;
  const rows=[];
  for(let [demo,p] of task.train.entries()){
   let count=Array(10).fill(0);for(let v of p.input.flat())count[v]++;
   let pal=Array.from({length:10},(_,i)=>i).filter(i=>count[i]).sort((a,b)=>count[b]-count[a]||a-b);
   let enc=v=>v<0?10:mode==="raw"?v:pal.includes(v)?pal.indexOf(v):11+v;
   for(let r=0;r<p.input.length;r++)for(let c=0;c<p.input[0].length;c++){
    let signatures=(orbit?group:group.slice(0,1)).map(f=>{let a=[];for(let dy=-radius;dy<=radius;dy++)for(let dx=-radius;dx<=radius;dx++){let [u,v]=f(dy,dx);a.push(String.fromCharCode(65+enc(p.input[r+u]?.[c+v]??-1)));}return a.join("");});
    signatures.sort();rows.push({demo,k:signatures[0],y:enc(p.output[r][c]),base:enc(p.input[r][c])});
   }
  }
  let M=new Map();for(let row of rows){if(!M.has(row.k))M.set(row.k,new Map());let v=M.get(row.k);v.set(row.y,(v.get(row.y)||0)+1);}
  let unavoidable=0,ambiguous=0;for(let v of M.values()){unavoidable+=[...v.values()].reduce((a,b)=>a+b,0)-Math.max(...v.values());ambiguous+=+(v.size>1);}
  let novel=0,novel_edits=0,edits=0,loo_conflict=0,loo_seen=0;
  for(let i=0;i<task.train.length;i++){
   let other=new Map();for(let row of rows)if(row.demo!==i){if(!other.has(row.k))other.set(row.k,new Set());other.get(row.k).add(row.y);}
   for(let row of rows)if(row.demo===i){let v=other.get(row.k),e=row.y!==row.base;edits+=+e;if(!v){novel++;novel_edits+=+e;}else{loo_seen++;loo_conflict+=+(!v.has(row.y));}}
  }
  out[[radius,mode,orbit].join(":")]={cells:rows.length,unique_signatures:M.size,unavoidable_train_errors:unavoidable,ambiguous_signatures:ambiguous,loo_unseen_cells:novel,loo_unseen_edits:novel_edits,loo_edits:edits,loo_seen_cells:loo_seen,loo_seen_label_conflicts:loo_conflict};
 }
 return {status:"OK",out};
}
if(typeof module!=="undefined")module.exports={ceiling};
