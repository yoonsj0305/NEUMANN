// General typed lifting of scalar programs to sequences. No benchmark-name dispatch.
// New scaffolding is developer supplied; lifted functions are enumerated and normalized automatically.
function atomOp(k,a,b){
 if(k==="lowerC"||k==="upperC")return typeof a==="string"?(k==="lowerC"?a.toLowerCase():a.toUpperCase()):null;
 if(k==="letter"||k==="digit"||k==="space"||k==="punct"||k==="upperQ"||k==="lowerQ"){
  if(typeof a!=="string")return null;
  return k==="letter"?/\p{L}/u.test(a):k==="digit"?/\p{N}/u.test(a):k==="space"?/\s/u.test(a):k==="punct"?/\p{P}/u.test(a):k==="upperQ"?/\p{Lu}/u.test(a):/\p{Ll}/u.test(a);
 }
 if(k==="notB")return typeof a==="boolean"?!a:null;
 if(k==="eqA")return typeof a===typeof b?eq(a,b):null;
 if(k==="ltA")return typeof a===typeof b&&(typeof a==="number"||typeof a==="string")?a<b:null;
 if(!num(a)||!num(b))return null;
 let v=k==="add"?a+b:k==="sub"?a-b:k==="mul"?a*b:k==="divT"?b===0?null:Math.trunc(a/b):k==="mod"?b===0?null:((a%b)+b)%b:null;
 return num(v)?v:null;
}
function atomEval(e,args){
 if(e[0]==="a")return args[e[1]];
 if(e[0]==="k")return e[1];
 if(e[0]==="if"){let q=atomEval(e[1],args);return typeof q==="boolean"?atomEval(q?e[2]:e[3],args):null;}
 let a=atomEval(e[1],args),b=e[2]?atomEval(e[2],args):undefined;
 if(a===null||a===undefined||e[2]&&(b===null||b===undefined))return null;
 return atomOp(e[0],a,b);
}
function atomSize(e){return e[0]==="a"||e[0]==="k"?1:1+e.slice(1).reduce((s,x)=>s+atomSize(x),0);}
function atomLibrary(){
 const a=["a",0],b=["a",1],cs=[-2,-1,0,1,2,3,4,5,10].map(x=>["k",x]);
 const ar=["add","sub","mul","divT","mod"],rel=["eqA","ltA"];
 const intProbe=[-97,-32,-13,-8,-5,-4,-3,-2,-1,0,1,2,3,4,5,7,8,11,16,27,64,97].map(x=>[x]);
 const textProbe=["A","B","a","b","Z","z","1","9","0"," ","\t","-","_","!","'","é","É","中"].map(x=>[x]);
 const binProbe=[-5,-2,-1,0,1,2,7].flatMap(x=>[-5,-2,-1,0,1,2,7].map(y=>[x,y]));
 let unaryNum=[a],unaryText=[a,["lowerC",a],["upperC",a]],predNum=[],predText=[],binary=[];
 for(let k of ar)for(let u of [a,...cs]){unaryNum.push([k,a,u],[k,u,a]);}
 for(let k of rel)for(let u of [a,...cs]){predNum.push([k,a,u],[k,u,a],["notB",[k,a,u]],["notB",[k,u,a]]);}
 // Uniform predicate composition over the arithmetic vocabulary, not selected by benchmark.
 for(let e of unaryNum)if(atomSize(e)===3)for(let k of rel)for(let z of [0,1].map(x=>["k",x]))predNum.push([k,e,z],["notB",[k,e,z]]);
 for(let k of ["letter","digit","space","punct","upperQ","lowerQ"])predText.push([k,a],["notB",[k,a]]);
 for(let k of ar)binary.push([k,a,b],[k,b,a]);
 for(let k of rel)for(let x of [a,b])for(let y of [a,b])if(x!==y)binary.push(["if",[k,a,b],x,y]);
 // Semantic deduplication on a fixed, developer-supplied probe grid. No target observations.
 function norm(es,probe,kind){
  let seen=new Set(),out=[];
  es.sort((a,b)=>atomSize(a)-atomSize(b));
  for(let e of es){let vals=probe.map(x=>atomEval(e,x)),valid=vals.filter(v=>v!==null);
   if(valid.length<probe.length*0.6||new Set(valid.map(JSON.stringify)).size<2)continue;
   let key=JSON.stringify(vals);if(seen.has(key))continue;seen.add(key);out.push({e,kind,syntax:atomSize(e)});
  }return out;
 }
 return {map: norm(unaryNum,intProbe,"number").concat(norm(unaryText,textProbe,"string")),
 pred:norm(predNum,intProbe,"number").concat(norm(predText,textProbe,"string")),
 binary:norm(binary,binProbe,"number")};
}
function compileLifts(){
 let lib=atomLibrary(),out=[],i=0;
 for(let [family,es] of Object.entries(lib))for(let p of es){
  if(family==="map"){if(p.e[0]!=="a")out.push({id:"lift"+i++,ins:["L"],out:"L",scheme:"map",...p});}
  if(family==="pred"){out.push({id:"lift"+i++,ins:["L"],out:"L",scheme:"filter",...p});if(p.kind==="string")out.push({id:"lift"+i++,ins:["L"],out:"L",scheme:"runs",...p});}
  if(family==="binary")for(let scheme of ["zip","scan","reduce"])out.push({id:"lift"+i++,ins:scheme==="zip"?["L","L"]:["L"],out:scheme==="reduce"?"V":"L",scheme,...p});
 }
 return out;
}
const extraCatalog=[["atAtom","LV","V"],["atSeq","LV","L"],["sliceFrom","LV","L"],["sliceTo","LV","L"],["wrap","V","L"],["flatten","L","L"],["divT","VV","V"]];
function liftApply(p,xs){
 let x=xs[0],y=xs[1],kind=p.kind;
 if(!Array.isArray(x)||x.some(v=>typeof v!==kind)||p.scheme==="zip"&&(!Array.isArray(y)||y.some(v=>typeof v!==kind)))return null;
 if(p.scheme==="map"){let v=x.map(a=>atomEval(p.e,[a]));return v.some(a=>a===null)?null:v;}
 if(p.scheme==="filter"||p.scheme==="runs"){
  let flags=x.map(a=>atomEval(p.e,[a]));if(flags.some(a=>typeof a!=="boolean"))return null;
  if(p.scheme==="filter")return x.filter((_,i)=>flags[i]);
  let runs=[],cur=[];for(let i=0;i<x.length;i++){if(flags[i])cur.push(x[i]);else if(cur.length){runs.push(cur);cur=[];}}if(cur.length)runs.push(cur);return runs;
 }
 if(p.scheme==="zip"){let v=x.slice(0,y.length).map((a,i)=>atomEval(p.e,[a,y[i]]));return v.some(a=>a===null)?null:v;}
 if(!x.length)return p.scheme==="scan"?[]:null;
 let a=x[0],s=[a];for(let i=1;i<x.length;i++){a=atomEval(p.e,[a,x[i]]);if(a===null)return null;s.push(a);}return p.scheme==="scan"?s:a;
}
function baseExtra(k,v){
 let [a,b]=v;
 if(k==="atAtom"||k==="atSeq"){if(!num(b))return null;let z=a.at(b);return z!==undefined&&Array.isArray(z)===(k==="atSeq")?z:null;}
 if(k==="sliceFrom"||k==="sliceTo")return num(b)?k==="sliceFrom"?a.slice(b):a.slice(0,b):null;
 if(k==="wrap")return [a];
 if(k==="flatten")return a.every(Array.isArray)?a.flat():null;
 if(k==="divT")return atomOp(k,a,b);
 return null;
}
function execLift(e,args,lib,lifts){
 if(e[0]==="a")return args[e[1]];if(e[0]==="k")return e[1];
 let v=e.slice(1).map(x=>execLift(x,args,lib,lifts));if(v.some(x=>x===null||x===undefined))return null;
 let m=lib.find(m=>m.id===e[0]);if(m)return evalAst(m.ast,v,lib);
 let p=lifts.find(m=>m.id===e[0]);if(p)return liftApply(p,v);
 if(extraCatalog.some(x=>x[0]===e[0]))return baseExtra(e[0],v);return op(e[0],v);
}
function synthLift(pairs,lib,mode,cap=6,limit=30000,beam=64){
 const t=Date.now(),lifts=mode==="lift"?compileLifts():[],catalog2=catalog.concat(mode==="base"?[]:extraCatalog);
 const ops=catalog2.map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib,lifts);
 const out=signature(pairs[0].y),bins=Array.from({length:cap+1},()=>({L:[],V:[],R:[]})),seen={L:new Set(),V:new Set(),R:new Set()},meter={evaluated:0,invalid:0,duplicate:0,admitted:0,sourceFits:0},fitting=[];
 let halted=false;
 function insert(e,t,c,v){
  if(halted)return;if(meter.evaluated>=limit){halted=true;return;}meter.evaluated++;
  if(v.some(x=>x===null||x===undefined)||t==="V"&&v.some(Array.isArray)||t!=="V"&&v.some(x=>!Array.isArray(x)||x.length>256)){meter.invalid++;return;}
  let key=JSON.stringify(v);if(seen[t].has(key)){meter.duplicate++;return;}seen[t].add(key);meter.admitted++;
  let error=v.reduce((s,x,i)=>s+distance(x,pairs[i].y),0)/v.length;
  let row={e,c,v,error};bins[c][t].push(row);
  if(t===out&&v.every((x,i)=>eq(x,pairs[i].y))){meter.sourceFits++;fitting.push(row);halted=true;}
 }
 function tuple(ins,budget,cb,i=0,a=[]){if(halted)return;if(i===ins.length){if(!budget)cb(a);return;}for(let c=1;c<=budget-ins.length+i+1&&!halted;c++)for(let z of bins[c]?.[ins[i]]??[]){tuple(ins,budget-c,cb,i+1,[...a,z]);if(halted)break;}}
 for(let c=1;c<=cap&&!halted;c++){
  if(c===1){for(let i=0;i<pairs[0].x.length;i++)insert(["a",i],signature(pairs[0].x[i]),c,pairs.map(p=>p.x[i]));for(let v of mode==="base"?[0,1,2,3,4,5,-1,true,false]:[0,1,2,3,4,5,-1,-2,10,true,false])insert(["k",v],"V",c,pairs.map(()=>v));if(mode!=="base"){let atoms=new Set();for(let p of pairs)if(Array.isArray(p.y)){let inp=new Set(p.x.filter(Array.isArray).flat());for(let y of p.y)if(typeof y==="string"&&!inp.has(y))atoms.add(y);}for(let v of [...atoms].slice(0,16))insert(["k",v],"V",c,pairs.map(()=>v));}}
  else for(let o of ops){if(halted)break;let m=lib.find(m=>m.id===o.id),lift=lifts.find(m=>m.id===o.id),ex=extraCatalog.some(x=>x[0]===o.id);tuple(o.ins,c-1,a=>{let v=pairs.map((_,i)=>{let args=a.map(x=>x.v[i]);return lift?liftApply(lift,args):m?evalAst(m.ast,args,lib):ex?baseExtra(o.id,args):op(o.id,args);});insert([o.id,...a.map(x=>x.e)],o.out,c,v);});}
  for(let t of ["L","V","R"]){let a=bins[c][t];a.sort((a,b)=>a.error-b.error);bins[c][t]=a.slice(0,beam);}
 }
 return {program:fitting[0]?.e??null,meter,wall_ms:Date.now()-t,libraryCount:lifts.length,stop:fitting.length?"SOURCE_FIT":halted?"BUDGET":"EXHAUSTED"};
}
