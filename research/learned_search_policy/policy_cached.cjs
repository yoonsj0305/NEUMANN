// Common source-certified proposal policy over the unchanged PR875 relation primitives.
// No target task name, desired program or target labels. Candidate exploration and final rank
// both use the same trained score. Probe inputs are unlabeled counterfactuals.
function structure(e,lib){
 let a={nodes:0,depth:0,uses:new Set(),constants:0,ops:{}};
 function walk(x,d){a.nodes++;a.depth=Math.max(a.depth,d);if(x[0]==="a"){a.uses.add(x[1]);return;}if(x[0]==="k"){a.constants++;return;}a.ops[x[0]]=(a.ops[x[0]]||0)+1;x.slice(1).forEach(y=>walk(y,d+1));}
 walk(e,1);return a;
}
function distance(a,b){if(a===null||a===undefined)return 2;if(eq(a,b))return 0;if(Array.isArray(a)&&Array.isArray(b)){let n=Math.max(1,a.length,b.length),d=Math.abs(a.length-b.length);for(let i=0;i<Math.min(a.length,b.length);i++)d+=eq(a[i],b[i])?0:1;return d/n;}if(typeof a==="number"&&typeof b==="number")return Math.min(1,Math.abs(a-b)/(1+Math.abs(b)));return 1;}
function probeInputs(pairs){let probes=[];for(let p of pairs.slice(0,4)){for(let i=0;i<p.x.length;i++){let x=p.x[i];if(Array.isArray(x)){for(let z of [x.slice().reverse(),x.concat(x.slice(0,2)),x.slice(1),[]]){let a=p.x.slice();a[i]=z;probes.push(a);}}else if(typeof x==="number"){for(let z of [x+1,x-1,0]){let a=p.x.slice();a[i]=z;probes.push(a);}}}}return probes.slice(0,32);}
const tags=catalog.map(x=>x[0]).concat(["macro"]);
function feats(e,vals,pairs,lib,probeVals){
 const s=structure(e,lib),n=pairs[0].x.length;
 let compatible=vals.filter((v,i)=>typeof v===typeof pairs[i].y&&Array.isArray(v)===Array.isArray(pairs[i].y)).length/vals.length;
 let err=vals.reduce((a,v,i)=>a+distance(v,pairs[i].y),0)/vals.length;
 let unique=new Set(vals.map(JSON.stringify)).size/vals.length;
 let probeValid=probeVals.filter(v=>v!==null&&v!==undefined).length/Math.max(1,probeVals.length);
 let probeVar=new Set(probeVals.map(JSON.stringify)).size/Math.max(1,probeVals.length);
 let inpList=pairs[0].x.filter(Array.isArray).length/n,outList=Array.isArray(pairs[0].y)?1:0;
 let scalarType=typeof pairs[0].y==="boolean"?1:0;
 let sizeRelation=outList?pairs.reduce((a,p)=>a+(p.y.length===p.x.filter(Array.isArray).reduce((s,x)=>s+x.length,0)?1:0),0)/pairs.length:0;
 let f=[1,Math.min(1,s.nodes/12),s.depth/8,s.uses.size/n,s.constants/Math.max(1,s.nodes),compatible,err,unique,probeValid,probeVar,inpList,outList,scalarType,sizeRelation];
 for(let k of tags){let z=k==="macro"?Object.keys(s.ops).some(x=>lib.some(m=>m.id===x)):s.ops[k]||0;f.push(+!!z);}
 for(let k of tags){let z=k==="macro"?Object.keys(s.ops).some(x=>lib.some(m=>m.id===x)):s.ops[k]||0;f.push(+!!z*inpList,+!!z*outList,+!!z*scalarType);}
 return f;
}
function search(pairs,lib,mode,w,cap=7,limit=30000,beam=48){
 const t=Date.now(),meter={eval:0,duplicates:0,invalid:0,exact:0,probes:0},bins=Array.from({length:cap+1},()=>({L:[],V:[],R:[]})),seen={L:new Set(),V:new Set(),R:new Set()},probes=probeInputs(pairs),fitting=[];
 const out=signature(pairs[0].y),ops=catalog.map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib);
 let halted=false;
 const dot=f=>w?w.reduce((s,x,i)=>s+x*f[i],0):0;
 function insert(e,type,c,vals,probeVector=null){
 if(halted)return;if(meter.eval>=limit){halted=true;return;}meter.eval++;
 if(vals.some(v=>v===null||v===undefined)||type==="V"&&vals.some(Array.isArray)||type!=="V"&&vals.some(v=>!Array.isArray(v)||v.length>256)){meter.invalid++;return;}
 const pv=probeVector??probes.map(x=>evalAst(e,x,lib));meter.probes+=pv.length;
 let key=JSON.stringify([vals,pv]);if(seen[type].has(key)){meter.duplicates++;return;}seen[type].add(key);
 let f=feats(e,vals,pairs,lib,pv),s=dot(f);
 let fit=type===out&&vals.every((v,i)=>eq(v,pairs[i].y));
 let row={e,vals,pv,f,s,c,fit};
 if(fit){meter.exact++;fitting.push(row);}
 bins[c][type].push(row);
 }
 function tuple(ins,budget,cb,i=0,a=[]){if(halted)return;if(i===ins.length){if(!budget)cb(a);return;}for(let c=1;c<=budget-ins.length+i+1&&!halted;c++)for(let z of bins[c]?.[ins[i]]??[]){tuple(ins,budget-c,cb,i+1,[...a,z]);if(halted)break;}}
 for(let c=1;c<=cap&&!halted;c++){
 if(c===1){for(let i=0;i<pairs[0].x.length;i++)insert(["a",i],signature(pairs[0].x[i]),1,pairs.map(p=>p.x[i]));for(let v of [0,1,2,3,4,5,-1,true,false])insert(["k",v],"V",1,pairs.map(()=>v));}
 else for(let o of ops){if(halted)break;let m=lib.find(m=>m.id===o.id);tuple(o.ins,c-1,a=>{let vals=pairs.map((p,i)=>{let v=a.map(z=>z.vals[i]);return m?evalAst(m.ast,v,lib):op(o.id,v);});let pv=probes.map((_,i)=>{let v=a.map(z=>z.pv[i]);if(v.some(x=>x===null||x===undefined))return null;return m?evalAst(m.ast,v,lib):op(o.id,v);});insert([o.id,...a.map(z=>z.e)],o.out,c,vals,pv);});}
 // Same beam width and proposal budget for every arm. Only learned arm uses learned ranking.
 for(let type of ["L","V","R"]){let b=bins[c][type];b.sort((a,b)=>mode==="learned"?b.s-a.s||a.c-b.c:mode==="coverage"?b.f[3]-a.f[3]||a.f[6]-b.f[6]||a.c-b.c:a.f[6]-b.f[6]||a.c-b.c);bins[c][type]=b.slice(0,beam);}
 }
 fitting.sort((a,b)=>mode==="learned"?b.s-a.s||a.c-b.c:mode==="coverage"?b.f[3]-a.f[3]||a.c-b.c:a.c-b.c);
 return {program:fitting[0]?.e??null,fit:fitting.slice(0,128).map(x=>({e:x.e,f:x.f,c:x.c,s:x.s})),meter,wall_ms:Date.now()-t,stop:halted?"BUDGET":"EXHAUSTED"};
}
function rng(seed){let s=seed>>>0||1;return n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)%n;};}
function curriculum(lib,N=32,seed=122611){
 // Automatically sample well-typed executable laws, NOT manually authored target solvers.
 const rand=rng(seed),out=[],laws=new Set(),ops=catalog.map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib);
 function expression(t,types,depth){
 let leaves=types.flatMap((v,i)=>v===t?[["a",i]]:[]);if(t==="V")leaves.push(...[0,1,2,3,true,false].map(v=>["k",v]));
 let o=ops.filter(o=>o.out===t);
 if(depth===0||!o.length||leaves.length&&rand(4)===0)return leaves.length?leaves[rand(leaves.length)]:null;
 let m=o[rand(o.length)],a=m.ins.map(v=>expression(v,types,depth-1));return a.some(x=>!x)?null:[m.id,...a];
 }
 function sample(types,domain,long){return types.map(t=>{if(t==="V")return rand(long?17:7)-2;let n=rand(long?11:5);return Array.from({length:n},()=>domain==="text"?String.fromCharCode(65+rand(6)):rand(long?13:6)-2);});}
 for(let attempt=0;attempt<4000&&out.length<N;attempt++){
 let types=[["L"],["L","L"],["L","V"],["V","V"],["V"]][rand(5)],domain=rand(3)===0?"text":"number",ot=rand(2)?"L":"V",e=expression(ot,types,2+rand(2));if(!e||laws.has(JSON.stringify(e)))continue;
 let s=structure(e,lib);if(s.nodes<3||!s.uses.size||s.nodes>10)continue;
 let all=[];for(let j=0;j<180&&all.length<36;j++){let x=sample(types,domain,all.length>=4),y=evalAst(e,x,lib);if(y===null||y===undefined||typeof y==="object"&&!Array.isArray(y))continue;all.push({x,y});}
 if(all.length!==36||new Set(all.slice(4).map(p=>JSON.stringify(p.y))).size<2)continue;
 if(new Set(all.map(p=>JSON.stringify(p.x))).size<12)continue;
 laws.add(JSON.stringify(e));out.push({fit:all.slice(0,4),check:all.slice(4),law:e,domain});
 }
 return out;
}
function trainPolicy(lib){
 let es=curriculum(lib),rows=[],receipt=[];
 for(let [i,ep] of es.entries()){
 let q=search(ep.fit,lib,"coverage",null,6,10000,24);
 let pos=0,neg=0;for(let p of q.fit){let n=ep.check.filter(x=>eq(evalAst(p.e,x.x,lib),x.y)).length;let y=+(n===ep.check.length);rows.push({f:p.f,y});pos+=y;neg+=1-y;}
 receipt.push({i,law:ep.law,domain:ep.domain,positive:pos,negative:neg,candidates:q.meter.eval});
 }
 if(!rows.length)throw Error("no policy data");
 let d=rows[0].f.length,w=Array(d).fill(0),pos=rows.filter(x=>x.y).length,neg=rows.length-pos;
 function loss(w){return rows.reduce((s,r)=>{let z=w.reduce((a,v,i)=>a+v*r.f[i],0);return s+Math.max(z,0)-r.y*z+Math.log1p(Math.exp(-Math.abs(z)));},0)/rows.length;}
 let before=loss(w);
 for(let e=0;e<150;e++){let g=Array(d).fill(0);for(let r of rows){let z=w.reduce((s,v,i)=>s+v*r.f[i],0),p=1/(1+Math.exp(-Math.max(-30,Math.min(30,z)))),err=(p-r.y)/(r.y?Math.max(1,pos):Math.max(1,neg));for(let i=0;i<d;i++)g[i]+=err*r.f[i];}for(let i=0;i<d;i++)w[i]-=.2*(g[i]+.02*w[i]);}
 return {w,rows:rows.length,pos,neg,loss_before:before,loss_after:loss(w),receipt};
}
