// Evidence-driven identification on the frozen relation substrate.
// The generator is blind to pool labels except the initial observations.
// All acquisition arms share one candidate version space and the same label budget.
function buildSpace(initial,pool,lib,cap=7,limit=12000,beam=80){
 const start=Date.now(),n=initial.length,xs=initial.map(p=>p.x).concat(pool);
 const out=signature(initial[0].y),bins=Array.from({length:cap+1},()=>({L:[],V:[],R:[]})),seen={L:new Set(),V:new Set(),R:new Set()};
 const ops=catalog.map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib);
 let fit=[],meter={evaluated:0,vectorEvaluations:0,duplicates:0,invalid:0,sourceFits:0},halt=false;
 const cost=(e,c)=>c;
 function insert(e,t,c,v){
  if(halt)return;if(meter.evaluated>=limit){halt=true;return;}meter.evaluated++;meter.vectorEvaluations+=v.length;
  if(v.slice(0,n).some(x=>x===null||x===undefined)||t==="V"&&v.some(Array.isArray)||t!=="V"&&v.some(x=>x!==null&&(!Array.isArray(x)||x.length>256))){meter.invalid++;return;}
  let key=JSON.stringify(v);if(seen[t].has(key)){meter.duplicates++;return;}seen[t].add(key);
  let error=v.slice(0,n).reduce((s,x,i)=>s+distance(x,initial[i].y),0)/n;
  let p={e,c,v,error};bins[c][t].push(p);
  if(t===out&&initial.every((a,i)=>eq(a.y,v[i]))){meter.sourceFits++;fit.push({e,c,pred:v.slice(n)});}
 }
 function tuple(ins,budget,cb,i=0,a=[]){if(halt)return;if(i===ins.length){if(!budget)cb(a);return;}for(let c=1;c<=budget-ins.length+i+1&&!halt;c++)for(let z of bins[c]?.[ins[i]]??[]){tuple(ins,budget-c,cb,i+1,[...a,z]);if(halt)break;}}
 for(let c=1;c<=cap&&!halt;c++){
  if(c===1){for(let i=0;i<xs[0].length;i++)insert(["a",i],signature(xs[0][i]),1,xs.map(x=>x[i]));for(let v of [0,1,2,3,4,5,-1,true,false])insert(["k",v],"V",1,xs.map(()=>v));}
  else for(let o of ops){if(halt)break;let m=lib.find(z=>z.id===o.id);tuple(o.ins,c-1,a=>insert([o.id,...a.map(z=>z.e)],o.out,c,xs.map((_,i)=>{let v=a.map(z=>z.v[i]);if(v.some(x=>x===null||x===undefined))return null;return m?evalAst(m.ast,v,lib):op(o.id,v);}))); }
  for(let t of ["L","V","R"]){let a=bins[c][t];a.sort((a,b)=>a.error-b.error);bins[c][t]=a.slice(0,beam);}
 }
 return {fit,meter,wall_ms:Date.now()-start};
}
function chooseEvidence(space,pool,query,mode,extra,lambda=0.8){
 let live=space.fit.slice(),remaining=pool.map((_,i)=>i),log=[],comparisons=0;
 for(let j=0;j<extra&&remaining.length;j++){
  let k=remaining[0],best=-Infinity;
  if(mode!=="passive"&&live.length){
   for(let i of remaining){
    let groups=new Map(),total=0;
    for(let p of live){let w=mode==="weighted"?Math.exp(-lambda*(p.c-1)):1,key=JSON.stringify(p.pred[i]);groups.set(key,(groups.get(key)||0)+w);total+=w;comparisons++;}
    // Shannon information gain under uniform or complexity-prior hypothesis weights.
    let score=0;for(let w of groups.values()){let q=w/total;score-=q*Math.log(q);}
    if(score>best){best=score;k=i;}
   }
  }
  const y=query(k);let before=live.length;live=live.filter(p=>eq(p.pred[k],y));remaining=remaining.filter(i=>i!==k);
  log.push({index:k,before,after:live.length,information:mode==="passive"?null:best});
 }
 // Cost order is common to all acquisition arms, no target inputs used.
 live.sort((a,b)=>a.c-b.c);
 return {program:live[0]?.e??null,remaining:live.length,log,comparisons};
}
function evidenceRun(initial,poolInputs,poolQuery,testInputs,lib,extra){
 let space=buildSpace(initial,poolInputs,lib),arms={};
 for(let mode of ["passive","greedy","weighted"]){let t=Date.now(),q=chooseEvidence(space,poolInputs,poolQuery,mode,extra);arms[mode]={...q,outputs:q.program?testInputs.map(x=>evalAst(q.program,x,lib)):null,wall_ms:Date.now()-t};}
 let q=chooseEvidence(space,poolInputs,poolQuery,"passive",poolInputs.length);
 arms.all_source={...q,outputs:q.program?testInputs.map(x=>evalAst(q.program,x,lib)):null};
 return {initialCount:initial.length,poolCount:poolInputs.length,testCount:testInputs.length,extra,space:{meter:space.meter,wall_ms:space.wall_ms,count:space.fit.length},arms};
}
