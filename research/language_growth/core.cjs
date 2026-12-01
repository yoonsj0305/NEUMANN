// Typed bounded program synthesis, with learned executable definitions.
// No task identifier, desired latent representation, or target answer in synthesis.
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const valid=n=>Number.isSafeInteger(n)&&Math.abs(n)<=2**48;
const ops=["+","-","*","div","mod"];
function ar(op,a,b){let z;if(!valid(a)||!valid(b))return null;
 if(op==="+")z=a+b;else if(op==="-")z=a-b;else if(op==="*")z=a*b;else if(op==="div"){if(!b)return null;z=Math.floor(a/b);}else if(op==="mod"){if(!b)return null;z=((a%b)+b)%b;}return valid(z)?z:null;}
function scalar(e,s,x){if(typeof e==="number")return e;if(e==="s")return s;if(e==="x")return x;return ar(e[0],scalar(e[1],s,x),scalar(e[2],s,x));}
function size(e){return Array.isArray(e)?1+e.slice(1).reduce((a,b)=>a+size(b),0):1;}
function expressions(vars,cap=5){
 const bins=[[],[...vars,0,1,2,3,4,5,10]];
 for(let n=2;n<=cap;n++){let out=[];for(let a=1;a<n-1;a++){let b=n-a-1;for(let x of bins[a]||[])for(let y of bins[b]||[])for(let op of ops){
  if((op==="+"||op==="*")&&JSON.stringify(x)>JSON.stringify(y))continue;
  if(typeof x==="number"&&typeof y==="number")continue;
  if((op==="+"||op==="-")&&y===0||op==="*"&&y===1||op==="div"&&y===1)continue;
  out.push([op,x,y]);
 }}bins[n]=out;}
 return bins.flat();
}
function runDef(p,a){
 if(p.kind==="fold"){if(!Array.isArray(a))return null;let s=p.init;for(let x of p.reverse?a.slice().reverse():a){s=scalar(p.step,s,x);if(s===null)return null;}return s;}
 if(p.kind==="unfold"){if(!valid(a))return null;let s=a,out=[];for(let i=0;i<80;i++){let y=scalar(p.emit,s,0);if(y===null)return null;out.push(y);let next=scalar(p.step,s,0);if(next===null)return null;if(next===0)return p.reverse?out.reverse():out;s=next;}return null;}
 return null;
}
function discover(pairs){
 const t=Date.now(),meter={steps:0,programs:0,emitChecks:0},inType=Array.isArray(pairs[0].x)?"L":"N",outType=Array.isArray(pairs[0].y)?"L":"N";
 let found=null;
 if(inType==="L"&&outType==="N"){
  for(let e of expressions(["s","x"])){
   for(let init of [0,1])for(let reverse of [false,true]){
    let p={kind:"fold",init,reverse,step:e};meter.programs++;
    if(pairs.every(a=>{meter.steps++;return eq(runDef(p,a.x),a.y);})){found=p;break;}
   }
   if(found)break;
  }
 }
 if(inType==="N"&&outType==="L"){
  let es=expressions(["s"]),best=Infinity;
  for(let e of es){
   if(size(e)+1>=best)break;
   let traces=[],ok=true;
   for(let a of pairs){let s=a.x,trace=[];for(let j=0;j<a.y.length;j++){trace.push(s);s=scalar(e,s,0);meter.steps++;if(s===null||s===0&&j<a.y.length-1){ok=false;break;}}
    if(!ok||s!==0){ok=false;break;}traces.push(trace);
   }
   if(!ok)continue;
   for(let emit of es){let cost=size(e)+size(emit);if(cost>=best)break;
    for(let reverse of [false,true]){
     meter.programs++;
     if(pairs.every((a,i)=>traces[i].every((s,j)=>{meter.emitChecks++;return scalar(emit,s,0)===a.y[reverse?a.y.length-1-j:j];}))){found={kind:"unfold",reverse,step:e,emit};best=cost;break;}
    }
   }
  }
 }
 return {definition:found,inputType:inType,outputType:outType,meter,wall_ms:Date.now()-t};
}
function defCost(p){return p.kind==="fold"?3+size(p.step):3+size(p.step)+size(p.emit);}
function train(episodes){
 let lib=[],records=[];
 for(let ep of episodes){
  let q=discover(ep.fit),p=q.definition;
  let selection=p?ep.select.filter(a=>eq(runDef(p,a.x),a.y)).length:0;
  let id=null;if(p&&selection===ep.select.length){id="m"+lib.length;lib.push({id,definition:p,inputType:q.inputType,outputType:q.outputType,expandedCost:defCost(p)});}
  records.push({id,...q,selection,total:ep.select.length});
 }
 return {lib,records};
}
function execute(e,args,lib){
 if(e[0]==="arg")return args[e[1]];
 if(e[0]==="n")return e[1];
 let a=execute(e[1],args,lib);if(a===null)return null;
 if(e[0]==="len")return Array.isArray(a)?a.length:null;
 if(e[0]==="rev")return Array.isArray(a)?a.slice().reverse():null;
 if(e[0]==="wrap")return valid(a)?[a]:null;
 if(e[0]==="call"){let m=lib.find(m=>m.id===e[2]);return m?runDef(m.definition,a):null;}
 let b=execute(e[2],args,lib);if(b===null)return null;
 if(e[0]==="cat")return Array.isArray(a)&&Array.isArray(b)&&a.length+b.length<=160?a.concat(b):null;
 return ar(e[0],a,b);
}
function synth(pairs,lib,arm,cap=6,limit=80000){
 const start=Date.now(),meter={candidates:0,duplicate:0,invalid:0,admitted:0,maxCost:0},outType=Array.isArray(pairs[0].y)?"L":"N";
 const bins=Array.from({length:cap+1},()=>({L:[],N:[]})),seen={L:new Set(),N:new Set()};
 let solution=null,stop=false;
 const insert=(e,type,cost)=>{
  if(stop)return;meter.candidates++;if(meter.candidates>limit){stop=true;return;}
  let v=pairs.map(p=>execute(e,p.x,lib));if(v.some(x=>x===null)){meter.invalid++;return;}
  let k=JSON.stringify(v);if(seen[type].has(k)){meter.duplicate++;return;}
  seen[type].add(k);bins[cost][type].push(e);meter.admitted++;
  if(type===outType&&pairs.every((p,i)=>eq(p.y,v[i]))){solution=e;stop=true;}
 };
 for(let cost=1;cost<=cap&&!stop;cost++){
  meter.maxCost=cost;
  if(cost===1){for(let i=0;i<pairs[0].x.length;i++)insert(["arg",i],Array.isArray(pairs[0].x[i])?"L":"N",1);for(let n of [0,1,2,3,4,5,10])insert(["n",n],"N",1);continue;}
  for(let [op,a,b] of [["len","L","N"],["rev","L","L"],["wrap","N","L"]])for(let e of bins[cost-1][a])insert([op,e],b,cost);
  for(let m of lib){let c=arm==="macro"?1:m.expandedCost-1;let j=cost-c;if(j<1)continue;for(let e of bins[j][m.inputType])insert(["call",e,m.id],m.outputType,cost);}
  for(let j=1;j<cost-1&&!stop;j++){let k=cost-j-1;
   for(let a of bins[j].N)for(let b of bins[k].N)for(let op of ops)insert([op,a,b],"N",cost);
   for(let a of bins[j].L)for(let b of bins[k].L)insert(["cat",a,b],"L",cost);
  }
 }
 return {program:solution,meter,wall_ms:Date.now()-start,cap,arm};
}
function expanded(e,lib){if(e[0]==="arg"||e[0]==="n")return 1;if(e[0]==="call")return expanded(e[1],lib)+lib.find(m=>m.id===e[2]).expandedCost-1;return 1+e.slice(1).reduce((a,x)=>a+expanded(x,lib),0);}
if(typeof module!=="undefined")module.exports={discover,train,synth,execute,runDef,expanded};
