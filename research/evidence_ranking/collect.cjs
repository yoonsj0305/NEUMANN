function collectLift(pairs,lib,mode,cap=6,limit=30000,beam=64){
 const t=Date.now(),lifts=mode==="lift"?compileLifts():[],catalog2=catalog.concat(mode==="base"?[]:extraCatalog);
 const ops=catalog2.map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib,lifts);
 const out=signature(pairs[0].y),bins=Array.from({length:cap+1},()=>({L:[],V:[],R:[]})),seen={L:new Set(),V:new Set(),R:new Set()},meter={evaluated:0,invalid:0,duplicate:0,admitted:0,sourceFits:0},fitting=[];
 let halted=false;
 function insert(e,t,c,v){
  if(halted)return;if(meter.evaluated>=limit){halted=true;return;}meter.evaluated++;
  if(v.some(x=>x===null||x===undefined)||t==="V"&&v.some(Array.isArray)||t!=="V"&&v.some(x=>!Array.isArray(x)||x.length>256)){meter.invalid++;return;}
  if(t===out&&v.every((x,i)=>eq(x,pairs[i].y))){meter.sourceFits++;if(fitting.length<128)fitting.push({e,c});} let key=JSON.stringify(v);if(seen[t].has(key)){meter.duplicate++;return;}seen[t].add(key);meter.admitted++;
  let error=v.reduce((s,x,i)=>s+distance(x,pairs[i].y),0)/v.length;
  let row={e,c,v,error};bins[c][t].push(row);
  
 }
 function tuple(ins,budget,cb,i=0,a=[]){if(halted)return;if(i===ins.length){if(!budget)cb(a);return;}for(let c=1;c<=budget-ins.length+i+1&&!halted;c++)for(let z of bins[c]?.[ins[i]]??[]){tuple(ins,budget-c,cb,i+1,[...a,z]);if(halted)break;}}
 for(let c=1;c<=cap&&!halted;c++){
  if(c===1){for(let i=0;i<pairs[0].x.length;i++)insert(["a",i],signature(pairs[0].x[i]),c,pairs.map(p=>p.x[i]));for(let v of mode==="base"?[0,1,2,3,4,5,-1,true,false]:[0,1,2,3,4,5,-1,-2,10,true,false])insert(["k",v],"V",c,pairs.map(()=>v));if(mode!=="base"){let atoms=new Set();for(let p of pairs)if(Array.isArray(p.y)){let inp=new Set(p.x.filter(Array.isArray).flat());for(let y of p.y)if(typeof y==="string"&&!inp.has(y))atoms.add(y);}for(let v of [...atoms].slice(0,16))insert(["k",v],"V",c,pairs.map(()=>v));}}
  else for(let o of ops){if(halted)break;let m=lib.find(m=>m.id===o.id),lift=lifts.find(m=>m.id===o.id),ex=extraCatalog.some(x=>x[0]===o.id);tuple(o.ins,c-1,a=>{let v=pairs.map((_,i)=>{let args=a.map(x=>x.v[i]);return lift?liftApply(lift,args):m?evalAst(m.ast,args,lib):ex?baseExtra(o.id,args):op(o.id,args);});insert([o.id,...a.map(x=>x.e)],o.out,c,v);});}
  for(let t of ["L","V","R"]){let a=bins[c][t];a.sort((a,b)=>a.error-b.error);bins[c][t]=a.slice(0,beam);}
 }
 return {program:fitting[0]?.e??null,candidates:fitting.map(x=>x.e),meter,wall_ms:Date.now()-t,libraryCount:lifts.length,stop:fitting.length?"SOURCE_FIT":halted?"BUDGET":"EXHAUSTED"};
}
