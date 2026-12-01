// Existing executable semantics are imported from pinned PR876. No benchmark dispatch.
// A source-induced macro is a typed, acyclic wrapper around a verified existing AST.
function argSet(e,out=new Set()){if(e[0]==="a")out.add(e[1]);else if(e[0]!=="k")e.slice(1).forEach(x=>argSet(x,out));return out;}
function astSize(e){return e[0]==="a"||e[0]==="k"?1:1+e.slice(1).reduce((s,x)=>s+astSize(x),0);}
function macroTrain(rows,lib){let lifts=compileLifts(),macros=[],seen=new Set(),receipts=[];for(let row of rows){
 if(row.status!=="READY"){receipts.push({id:row.id,status:row.status});continue;}
 let q=synthLift(row.source,lib,"lift"),p=q.program,check=p?row.target.map(x=>execLift(p,x,lib,lifts)):null,ok=!!check&&check.every((y,i)=>eq(y,row.gold[i])),uses=p?argSet(p).size:0,ins=row.source[0].x.map(signature),out=signature(row.source[0].y);
 let key=JSON.stringify([ins,out,p]),admit=ok&&uses===ins.length&&astSize(p)>=3&&!seen.has(key)&&macros.length<32;
 if(admit){seen.add(key);macros.push({id:"learn"+macros.length,ins,out,ast:p,source:row.id});}
 receipts.push({id:row.id,status:ok?"CHECK_PASS":p?"CHECK_FAIL":"NO_FIT",program:p,admit,meter:q.meter,wall_ms:q.wall_ms});
 }return {macros,receipts};}
function execExtended(e,args,lib,lifts,macros){if(e[0]==="a")return args[e[1]];if(e[0]==="k")return e[1];let v=e.slice(1).map(x=>execExtended(x,args,lib,lifts,macros));if(v.some(x=>x===null||x===undefined))return null;let m=macros.find(p=>p.id===e[0]);if(m)return execLift(m.ast,v,lib,lifts);let l=lifts.find(p=>p.id===e[0]);if(l)return liftApply(l,v);let old=lib.find(p=>p.id===e[0]);if(old)return evalAst(old.ast,v,lib);if(extraCatalog.some(x=>x[0]===e[0]))return baseExtra(e[0],v);return op(e[0],v);}
function fragment(v,y){if(!Array.isArray(v)||!Array.isArray(y)||!v.length||!y.length||v.length>y.length)return 0;for(let j=0;j<=y.length-v.length;j++)if(v.every((x,i)=>eq(x,y[j+i])))return v.length/y.length;return 0;}
function isPrefix(v,y){return Array.isArray(v)&&Array.isArray(y)&&v.length<=y.length&&v.every((x,i)=>eq(x,y[i]));}
function isSuffix(v,y){return Array.isArray(v)&&Array.isArray(y)&&v.length<=y.length&&v.every((x,i)=>eq(x,y[y.length-v.length+i]));}
function indexedSynth(pairs,lib,macros=[],cap=6,limit=30000,beam=64){
 let t0=Date.now(),lifts=compileLifts(),ys=pairs.map(x=>x.y),out=signature(ys[0]),ops=catalog.concat(extraCatalog).map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib,lifts,macros);
 const bins=Array.from({length:cap+1},()=>({L:[],V:[],R:[]})),seen={L:new Map(),V:new Map(),R:new Map()},prefixNeeds=new Map(),suffixNeeds=new Map(),meter={evaluated:0,invalid:0,duplicate:0,admitted:0,skippedTypes:0,joinChecks:0,sourceFits:0};let stop=false,solution=null;
 function solved(e){if(!solution){solution=e;meter.sourceFits++;stop=true;}}
 function join(a,b){if(stop||!a||!b||a.c+b.c+1>cap||meter.evaluated>=limit)return;meter.joinChecks++;meter.evaluated++;if(a.v.every((x,i)=>eq(x.concat(b.v[i]),ys[i])))solved(["cat",a.e,b.e]);}
 function insert(e,t,c,v){
 if(stop||meter.evaluated>=limit){stop=true;return;}meter.evaluated++;
 if(v.some(x=>x===null||x===undefined)||t==="V"&&v.some(Array.isArray)||t!=="V"&&v.some(x=>!Array.isArray(x)||x.length>256)){meter.invalid++;return;}
 let key=JSON.stringify(v);if(seen[t].has(key)){meter.duplicate++;return;}
 let err=v.reduce((s,x,i)=>s+distance(x,ys[i]),0)/v.length;
 let support=out==="L"?v.reduce((s,x,i)=>s+Math.max(fragment(x,ys[i]),Array.isArray(x)?Math.max(0,...x.filter(Array.isArray).map(z=>fragment(z,ys[i]))):0),0)/v.length:0;
 let row={e,c,v,err,support};seen[t].set(key,row);bins[c][t].push(row);meter.admitted++;
 if(t===out&&v.every((x,i)=>eq(x,ys[i]))){solved(e);return;}
 if(t!=="L"||out!=="L")return;
 for(let a of prefixNeeds.get(key)||[]){join(a,row);if(stop)return;}for(let b of suffixNeeds.get(key)||[]){join(row,b);if(stop)return;}
 if(v.every((x,i)=>isPrefix(x,ys[i]))&&v.some(x=>x.length)){let k=JSON.stringify(v.map((x,i)=>ys[i].slice(x.length)));join(row,seen.L.get(k));if(!prefixNeeds.has(k))prefixNeeds.set(k,[]);prefixNeeds.get(k).push(row);}
 if(v.every((x,i)=>isSuffix(x,ys[i]))&&v.some(x=>x.length)){let k=JSON.stringify(v.map((x,i)=>ys[i].slice(0,ys[i].length-x.length)));join(seen.L.get(k),row);if(!suffixNeeds.has(k))suffixNeeds.set(k,[]);suffixNeeds.get(k).push(row);}
 }
 function tuple(ins,budget,cb,i=0,a=[]){if(stop)return;if(i===ins.length){if(!budget)cb(a);return;}for(let c=1;c<=budget-ins.length+i+1&&!stop;c++)for(let z of bins[c]?.[ins[i]]??[]){tuple(ins,budget-c,cb,i+1,[...a,z]);if(stop)break;}}
 for(let c=1;c<=cap&&!stop;c++){
 if(c===1){for(let i=0;i<pairs[0].x.length;i++)insert(["a",i],signature(pairs[0].x[i]),c,pairs.map(p=>p.x[i]));for(let v of [0,1,2,3,4,5,-1,-2,10,true,false])insert(["k",v],"V",c,pairs.map(()=>v));let atoms=new Set();for(let p of pairs)if(Array.isArray(p.y)){let inp=new Set(p.x.filter(Array.isArray).flat());for(let y of p.y)if(typeof y==="string"&&!inp.has(y))atoms.add(y);}for(let v of [...atoms].slice(0,16))insert(["k",v],"V",c,pairs.map(()=>v));}
 else for(let o of ops){if(stop)break;let m=lib.find(m=>m.id===o.id),l=lifts.find(m=>m.id===o.id),a=macros.find(m=>m.id===o.id),ex=extraCatalog.some(x=>x[0]===o.id);tuple(o.ins,c-1,items=>{
 if(l&&items.some(z=>z.v.some(x=>!Array.isArray(x)||x.some(v=>typeof v!==l.kind)))){meter.skippedTypes++;return;}
 let v=pairs.map((_,i)=>{let x=items.map(z=>z.v[i]);return l?liftApply(l,x):a?execLift(a.ast,x,lib,lifts):m?evalAst(m.ast,x,lib):ex?baseExtra(o.id,x):op(o.id,x);});insert([o.id,...items.map(x=>x.e)],o.out,c,v);});}
 for(let t of ["L","V","R"]){let a=bins[c][t],short=a.slice().sort((x,y)=>x.err-y.err),frags=a.slice().sort((x,y)=>y.support-x.support||x.err-y.err),keep=new Set(short.slice(0,beam/2));for(let z of frags){if(keep.size>=beam)break;keep.add(z);}bins[c][t]=[...keep];}
 }
 return {program:solution,meter,wall_ms:Date.now()-t0,stop:solution?"SOURCE_FIT":meter.evaluated>=limit?"BUDGET":"EXHAUSTED"};
}
function portfolio(p,lib,macros){
 if(p.status!=="READY")return {index:p.index,status:p.status,arms:{}};
 let lifts=compileLifts(),q=synthLift(p.source,lib,"lift",6,30000,64),strong=synthLift(p.source,lib,"lift",6,60000,64);
 function save(z,defs=[]){return {...z,outputs:z.program?p.target.map(x=>decode(execExtended(z.program,x,lib,lifts,defs),p.ot)):null};}
 let arms={original:save(q),strong:save(strong)};
 for(let [name,defs] of [["indexed",[]],["library",macros]]){let v=q.program?{program:q.program,meter:{evaluated:0,joinChecks:0,skippedTypes:0},wall_ms:0,stop:"ORIGINAL_SOURCE_FIT"}:indexedSynth(p.source,lib,defs);
 arms[name]={...save(v,defs),totalEvaluated:q.meter.evaluated+v.meter.evaluated,totalWall:q.wall_ms+v.wall_ms,usedMacro:!!v.program&&JSON.stringify(v.program).includes('"learn')};}
 return {index:p.index,status:p.status,sourceCount:p.source.length,arms};
}
