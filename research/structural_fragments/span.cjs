// General multi-observation alignment grammar. Existing scalar/sequence semantics imported.
// Coordinate descriptors and fragment program are inferred jointly from SOURCE only.
function seqSame(a,b){return Array.isArray(a)&&Array.isArray(b)&&eq(a,b);}
function containsSeq(y,v){if(!Array.isArray(y)||!Array.isArray(v)||v.length>y.length)return false;if(!v.length)return true;for(let j=0;j<=y.length-v.length;j++)if(v.every((x,i)=>eq(x,y[j+i])))return true;return false;}
function boundPos(x,d,lifts){
 if(!Array.isArray(x))return null;
 if(d[0]==="edge"){let j=d[1]==="left"?d[2]:x.length-d[2];return j>=0&&j<=x.length?j:null;}
 let pred=d[1][0]==="literal"?v=>eq(v,d[1][1]):v=>{let p=lifts.find(z=>z.id===d[1][1]);return p&&typeof v===p.kind?atomEval(p.e,[v]):null;};
 let flags=x.map(pred);if(flags.some(v=>typeof v!=="boolean"))return null;
 let bounds=[];
 if(d[2]==="item"){for(let i=0;i<x.length;i++)if(flags[i])bounds.push([i,i+1]);}
 else {let s=-1;for(let i=0;i<=x.length;i++){if(i<x.length&&flags[i]){if(s<0)s=i;}else if(s>=0){bounds.push([s,i]);s=-1;}}}
 let k=d[3]>=0?d[3]:bounds.length+d[3];return k>=0&&k<bounds.length?bounds[k][d[4]]:null;
}
function anchors(xs,lifts,meter){
 let unique=new Map(),add=(d,cost)=>{
  meter.anchorChecks++;let v=xs.map(x=>boundPos(x,d,lifts));if(v.some(x=>x===null))return;
  let k=JSON.stringify(v),old=unique.get(k);if(!old||cost<old.cost)unique.set(k,{d,v,cost});
 };
 let n=Math.min(...xs.map(x=>x.length),32);
 for(let j=0;j<=n;j++)for(let edge of ["left","right"])add(["edge",edge,j],1+Math.log2(1+j));
 let first=xs.flat().find(v=>!Array.isArray(v)),kind=typeof first;
 let common=[...new Map(xs[0].map(v=>[JSON.stringify(v),v])).values()].filter(v=>!Array.isArray(v)&&xs.every(x=>x.some(z=>eq(z,v)))).slice(0,16);
 let preds=common.map(v=>({d:["literal",v],cost:2})).concat(lifts.filter(p=>p.scheme==="filter"&&p.kind===kind).map(p=>({d:["lift",p.id],cost:1.5+.35*p.syntax})));
 for(let p of preds){let active=xs.every(x=>x.some(v=>p.d[0]==="literal"?eq(v,p.d[1]):atomEval(lifts.find(l=>l.id===p.d[1]).e,[v])===true));if(!active)continue;
  for(let group of ["run","item"])for(let k of [0,-1,1,-2,2,-3])for(let side of [0,1])add(["boundary",p.d,group,k,side],p.cost+Math.log2(1+Math.abs(k<0?k+1:k))+(group==="item"?.3:0));}
 return [...unique.values()].sort((a,b)=>a.cost-b.cost).slice(0,96);
}
function spanExec(part,args,lib,lifts){
 if(part.kind==="constant")return part.v;
 let v=execLift(part.ast,args,lib,lifts);
 if(part.kind==="value")return v===null||v===undefined?null:part.scalar?[v]:v;
 if(!Array.isArray(v))return null;
 if(part.kind==="rewrite"){let m=new Map(part.rules.map(([a,b])=>[JSON.stringify(a),b]));return v.map(x=>m.has(JSON.stringify(x))?m.get(JSON.stringify(x)):x);}
 let i=boundPos(v,part.start,lifts),j=boundPos(v,part.end,lifts);
 if(i===null||j===null||i>j)return null;return v.slice(i,j);
}
function runSpan(program,args,lib,lifts){
 if(!program)return null;
 let vals=program.parts.map(p=>spanExec(p,args,lib,lifts));if(vals.some(v=>!Array.isArray(v)))return null;
 let x=vals.flat();return program.scalar?(x.length===1?x[0]:null):x;
}
function spanSynth(pairs,lib,limit=30000){
 const start=Date.now(),lifts=compileLifts(),scalar=!Array.isArray(pairs[0].y),ys=pairs.map(p=>scalar?[p.y]:p.y),n=pairs.length;
 let meter={work:0,vectorEvaluations:0,pairChecks:0,transitionChecks:0,anchorChecks:0,anchors:0,fragments:0,views:0,states:0},parts=new Map(),views=new Map();
 let maxGen=Math.floor(limit*.80),genOpen=()=>meter.work<maxGen,charge=k=>{if(meter.work>=limit)return false;meter.work++;meter[k]++;return true;};
 function add(part,v,cost){if(!genOpen()||!charge("vectorEvaluations"))return;if(!v.every((x,i)=>Array.isArray(x)&&x.length<=256&&containsSeq(ys[i],x))||!v.some(x=>x.length))return;
  let key=JSON.stringify(v),old=parts.get(key);if(!old||cost<old.cost)parts.set(key,{part,v,cost});}
 function addView(ast,v,cost){
  if(!v.every(x=>Array.isArray(x)&&x.length<=256))return;
  let key=JSON.stringify(v),old=views.get(key);if(!old||cost<old.cost)views.set(key,{ast,v,cost});
  add({kind:"value",ast,scalar:false},v,cost);
 }
 const args=[];
 for(let j=0;j<pairs[0].x.length;j++){
  let v=pairs.map(p=>p.x[j]),ast=["a",j];
  if(v.every(Array.isArray)){let x={ast,v,cost:1};args.push(x);addView(ast,v,1);}else if(scalar)add({kind:"value",ast,scalar:true},v.map(x=>[x]),1);
 }
 // Uniform unary executable vocabulary, no target-conditioned operators.
 let unaries=catalog.concat(extraCatalog).filter(o=>o[1]==="L").map(([id,ins,out])=>({id,out,cost:1.2})).concat(lifts.filter(p=>p.ins.length===1).map(p=>({id:p.id,out:p.out,cost:1.1+.22*p.syntax,lift:p})),lib.filter(m=>m.ins.length===1&&m.ins[0]==="L").map(m=>({id:m.id,out:m.out,cost:1.5})));
 function extend(v,stageLimit){
  for(let o of unaries){if(!genOpen()||meter.work>=stageLimit)break;if(o.lift&&v.v.some(x=>x.some(z=>typeof z!==o.lift.kind)))continue;
   if(!charge("vectorEvaluations"))break;let ast=[o.id,v.ast],out=pairs.map(p=>execLift(ast,p.x,lib,lifts)),cost=v.cost+o.cost;
   if(out.some(x=>x===null||x===undefined))continue;
   if(o.out==="L"&&out.every(Array.isArray))addView(ast,out,cost);
   else if(scalar&&out.every(x=>!Array.isArray(x)))add({kind:"value",ast,scalar:true},out.map(x=>[x]),cost);
  }
 }
 for(let v of args)extend(v,Math.floor(maxGen*.22));
 // Whole-sequence candidates: compare same generic unary compositions by source semantic proximity.
 function quality(v){return v.v.reduce((s,x,i)=>s+(containsSeq(ys[i],x)?0:distance(x,ys[i]))+.05*Math.abs(x.length-ys[i].length),0)/n;}
 let firstViews=[...views.values()].sort((a,b)=>quality(a)-quality(b)||a.cost-b.cost);
 for(let v of firstViews.slice(0,16))extend(v,Math.floor(maxGen*.44));
 meter.views=views.size;
 // Learned atom substitution with explicit identity fallback, admitted only on exact aligned source.
 for(let v of args){if(scalar||!v.v.every((x,i)=>x.length===ys[i].length))continue;let rules=new Map(),ok=true;
  for(let i=0;i<n;i++)for(let j=0;j<v.v[i].length;j++){let x=v.v[i][j],y=ys[i][j],key=JSON.stringify(x);if(rules.has(key)&&!eq(rules.get(key)[1],y)){ok=false;break;}rules.set(key,[x,y]);}
  if(ok){let changed=[...rules.values()].filter(([x,y])=>!eq(x,y));if(changed.length&&changed.length<=16)add({kind:"rewrite",ast:v.ast,rules:changed},ys.map(x=>x.slice()),2+changed.length*2);}
 }
 // Constant fragments are inferred only from common observed output atoms, never from target.
 if(ys[0].length<=256)for(let i=0;i<ys[0].length&&genOpen();i++)for(let len=1;len<=Math.min(8,ys[0].length-i)&&genOpen();len++){
  let v=ys[0].slice(i,i+len);add({kind:"constant",v},ys.map(()=>v),2+len*1.5);}
 // Anchors from original and high-relevance derived views. Independent of problem names.
 let ranked=[...views.values()].sort((a,b)=>quality(a)-quality(b)||a.cost-b.cost),chosen=new Map(args.map(v=>[JSON.stringify(v.v),v]));
 for(let v of ranked.slice(0,5))if(chosen.size<7&&!chosen.has(JSON.stringify(v.v)))chosen.set(JSON.stringify(v.v),v);
 let blocks=[...chosen.values()];
 for(let vi=0;vi<blocks.length&&genOpen();vi++){
  let v=blocks[vi],as=anchors(v.v,lifts,meter);meter.anchors+=as.length;
  let share=Math.max(0,Math.floor((maxGen-meter.work)/(blocks.length-vi))),cut=Math.min(maxGen,meter.work+share);
  // Smallest coordinate descriptions first. All source spans must be observable output fragments.
  let combos=[];for(let a of as)for(let b of as)if(a.v.every((x,i)=>x<=b.v[i])&&a.v.some((x,i)=>x<b.v[i]))combos.push({a,b,c:a.cost+b.cost});
  combos.sort((a,b)=>a.c-b.c);
  for(let {a,b,c} of combos){if(meter.work>=cut||!genOpen()||!charge("pairChecks"))break;
   let z=v.v.map((x,i)=>x.slice(a.v[i],b.v[i]));
   if(z.every((x,i)=>containsSeq(ys[i],x)))add({kind:"span",ast:v.ast,start:a.d,end:b.d},z,v.cost+c+1);
  }
 }
 meter.fragments=parts.size;
 // Solve an exact common path through a vector of output offsets, not separate per-example fits.
 let byAtom=new Map(),all=[...parts.values()];
 for(let p of all){let j=p.v.findIndex(x=>x.length);if(j<0)continue;let k=j+":"+JSON.stringify(p.v[j][0]);if(!byAtom.has(k))byAtom.set(k,[]);byAtom.get(k).push(p);}
 let goal=ys.map(y=>y.length),zero=ys.map(()=>0),best=null,levels=[new Map([[JSON.stringify(zero),{pos:zero,cost:0,path:[]} ]])];
 for(let k=0;k<6&&meter.work<limit;k++){
  let next=new Map(),states=[...levels[k].values()].sort((a,b)=>a.cost-b.cost).slice(0,2000);
  for(let st of states){if(meter.work>=limit)break;meter.states++;
   let candidates=new Set();for(let i=0;i<n;i++)if(st.pos[i]<ys[i].length){let key=i+":"+JSON.stringify(ys[i][st.pos[i]]);for(let p of byAtom.get(key)||[])candidates.add(p);}
   for(let p of candidates){if(!charge("transitionChecks"))break;let cost=st.cost+p.cost+1;if(best&&cost>=best.cost)continue;
    if(!p.v.every((x,i)=>st.pos[i]+x.length<=ys[i].length&&x.every((z,j)=>eq(z,ys[i][st.pos[i]+j]))))continue;
    let pos=st.pos.map((z,i)=>z+p.v[i].length),path=st.path.concat(p.part);
    if(eq(pos,goal)){best={cost,parts:path,scalar};continue;}if(scalar)continue;
    let key=JSON.stringify(pos),old=next.get(key);if(!old||cost<old.cost)next.set(key,{pos,cost,path});}
  }
  levels.push(next);if(!next.size)break;
 }
 // Empty output is an explicitly observed constant.
 if(ys.every(y=>y.length===0))best={cost:1,parts:[{kind:"constant",v:[]}],scalar:false};
 let program=best?{parts:best.parts,scalar:best.scalar,cost:best.cost}:null;
 if(program&&!pairs.every(p=>eq(runSpan(program,p.x,lib,lifts),p.y)))throw Error("span source verification mismatch");
 return {program,meter,wall_ms:Date.now()-start,stop:program?"SOURCE_FIT":meter.work>=limit?"BUDGET":"NO_FIT"};
}
function spanPortfolio(p,lib){
 if(p.status!=="READY")return {index:p.index,status:p.status,arms:{}};
 let lifts=compileLifts(),b=synthLift(p.source,lib,"lift",6,60000,64),strong=synthLift(p.source,lib,"lift",6,90000,64),span=spanSynth(p.source,lib);
 function saved(q,kind){return {...q,outputs:q.program?p.target.map(x=>decode(kind==="span"?runSpan(q.program,x,lib,lifts):execLift(q.program,x,lib,lifts),p.ot)):null};}
 let first=saved(b,"old"),s=saved(span,"span"),arms={strong60:first,strong90:saved(strong,"old"),span:s};
 arms.hybrid=b.program?{...first,route:"strong60",totalWork:b.meter.evaluated,totalWall:b.wall_ms}:{...s,route:"span",totalWork:b.meter.evaluated+span.meter.work,totalWall:b.wall_ms+span.wall_ms};return {index:p.index,status:p.status,sourceCount:p.source.length,arms};
}
