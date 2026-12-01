// Source-aligned parameter fitting in the existing scalar expression language.
// All candidates, fitted constants, and branch labels come from SOURCE observations.
function bodyCost(e){if(e[0]==="a")return 1;if(e[0]==="k")return 2+(typeof e[1]==="number"?Math.log2(2+Math.abs(e[1])):String(e[1]).length);return 1+e.slice(1).reduce((s,x)=>s+bodyCost(x),0);}
function sourceAffine(rows,n){
 if(!rows.length||!rows.every(r=>Number.isSafeInteger(r.y)&&r.x.every(Number.isSafeInteger)))return [];
 // Solve normal equations in <=3 dimensions, then accept only exact executable expressions.
 let k=n+1,A=Array.from({length:k},()=>Array(k+1).fill(0));
 for(let r of rows){let v=[...r.x,1];for(let i=0;i<k;i++){for(let j=0;j<k;j++)A[i][j]+=v[i]*v[j];A[i][k]+=v[i]*r.y;}}
 let pivot=[],r=0;for(let c=0;c<k&&r<k;c++){let p=r;for(let i=r+1;i<k;i++)if(Math.abs(A[i][c])>Math.abs(A[p][c]))p=i;if(Math.abs(A[p][c])<1e-8)continue;[A[r],A[p]]=[A[p],A[r]];let z=A[r][c];for(let j=c;j<=k;j++)A[r][j]/=z;for(let i=0;i<k;i++)if(i!==r){z=A[i][c];for(let j=c;j<=k;j++)A[i][j]-=z*A[r][j];}pivot.push(c);r++;}
 let v=Array(k).fill(0);pivot.forEach((c,i)=>v[c]=A[i][k]);if(v.some(x=>!Number.isFinite(x)||Math.abs(x)>1e7))return [];
 let out=[];for(let den=1;den<=64;den++){let a=v.map(x=>Math.round(x*den));if(a.some((x,i)=>Math.abs(x-v[i]*den)>1e-6))continue;let terms=[];for(let j=0;j<n;j++)if(a[j])terms.push(a[j]===1?["a",j]:["mul",["a",j],["k",a[j]]]);if(a[n]||!terms.length)terms.push(["k",a[n]]);let e=terms.reduce((x,y)=>["add",x,y]);if(den!==1)e=["divT",e,["k",den]];out.push(e);break;}return out;
}
function alignedSynth(pairs,lib,mode,cap=60000){
 let t=Date.now(),lifts=compileLifts(),meter={rowEvaluations:0,affineRows:0,configurations:0,sourceChecks:0,bodyCandidates:0,views:0},all=[],limit=()=>meter.rowEvaluations+meter.affineRows>=cap,scalar=!Array.isArray(pairs[0].y);
 const unary=atomLibrary(),key=e=>JSON.stringify(e),same=(x,y)=>eq(x,y);
 function evalBody(e,r){if(limit())return null;meter.rowEvaluations++;return atomEval(e,r.x);}
 function exactBody(e,rows){meter.bodyCandidates++;for(let r of rows){if(limit()||!same(evalBody(e,r),r.y))return false;}return true;}
 function bestSimple(rows,arity,kind,induce){
  if(!rows.length||limit())return null;
  let fixed=[...Array.from({length:arity},(_,i)=>["a",i]),...[-2,-1,0,1,2,3,4,5,10,true,false].map(x=>["k",x])];
  if(kind==="string")fixed.push(...unary.map.filter(z=>z.kind==="string").map(z=>z.e));else{fixed.push(...unary.map.filter(z=>z.kind==="number").map(z=>z.e));if(arity>1)fixed.push(...unary.binary.map(z=>z.e));}
  // String atom constants are the same observed source alphabet available to both arms.
  if(kind==="string")for(let z of [...new Set(rows.map(r=>r.y))].filter(x=>typeof x==="string").slice(0,16))fixed.push(["k",z]);
  let candidates=fixed.map(e=>({e,newBody:false}));
  if(induce){if(meter.rowEvaluations+meter.affineRows+rows.length<=cap){meter.affineRows+=rows.length;for(let e of sourceAffine(rows,arity))candidates.push({e,newBody:true});}if(rows.every(r=>same(r.y,rows[0].y))&&typeof rows[0].y==="number")candidates.push({e:["k",rows[0].y],newBody:true});}
  const fixedKeys=new Set(fixed.map(key));candidates.sort((a,b)=>bodyCost(a.e)-bodyCost(b.e)||Number(a.newBody)-Number(b.newBody));let seen=new Set();for(let z of candidates){if(limit())break;if(seen.has(key(z.e)))continue;seen.add(key(z.e));if(exactBody(z.e,rows))return {...z,newBody:z.newBody&&!fixedKeys.has(key(z.e)),cost:bodyCost(z.e)};}return null;
 }
 function fitBody(rows,n,kind){
  let best=bestSimple(rows,n,kind,mode==="induced");
  if(mode!=="induced"||limit())return best;
  // A conditional is a composition of existing scalar predicates and branch expressions,
  // with branch partition derived from source observations, not a named task operation.
  let preds=unary.pred.filter(z=>z.kind===kind).map(z=>z.e).sort((a,b)=>bodyCost(a)-bodyCost(b)),seen=new Set(),tries=0;
  for(let pred of preds){if(limit()||tries>=32)break;if(best&&bodyCost(pred)+3>=best.cost)continue;let left=[],right=[],valid=true;for(let r of rows){let v=evalBody(pred,r);if(typeof v!=="boolean"){valid=false;break;}(v?left:right).push(r);}if(!valid||!left.length||!right.length)continue;let sig=rows.map(r=>left.includes(r)?1:0).join("");if(seen.has(sig))continue;seen.add(sig);tries++;
   let a=bestSimple(left,n,kind,true),b=bestSimple(right,n,kind,true);if(!a||!b)continue;let e=["if",pred,a.e,b.e],cost=bodyCost(e);if((!best||cost<best.cost)&&exactBody(e,rows))best={e,cost,newBody:true};
  }return best;
 }
 let views=[],seen=new Set(),n=pairs[0].x.length;
 const base=[];for(let j=0;j<n;j++){let ast=["a",j],v=pairs.map(p=>p.x[j]);if(v.every(Array.isArray))base.push({ast,v,cost:1});}
 function view(ast,v,cost){if(v.some(x=>!Array.isArray(x)||x.length>256))return;let sig=key(v);if(seen.has(sig))return;seen.add(sig);if(!scalar&&v.every((x,i)=>x.length===pairs[i].y.length)&&v.some(x=>x.length))views.push({ast,v,cost});}
 for(let z of base)view(z.ast,z.v,z.cost);
 for(let o of ["rev","sort","unique"])for(let z of base)view([o,z.ast],z.v.map(x=>op(o,[x])),3);
 for(let l of lifts.filter(p=>p.ins.length===1&&p.out==="L"&&p.scheme!=="runs").sort((a,b)=>a.syntax-b.syntax))for(let z of base){if(views.length>=24)break;if(z.v.some(x=>x.some(y=>typeof y!==l.kind)))continue;view([l.id,z.ast],z.v.map(x=>liftApply(l,[x])),2+l.syntax*.5);}
 meter.views=views.length;
 let configs=[];for(let z of views)configs.push({scheme:"map",views:[z],cost:z.cost});
 for(let i=0;i<base.length;i++)for(let j=i+1;j<base.length;j++)if(!scalar&&base[i].v.every((x,k)=>x.length===pairs[k].y.length&&base[j].v[k].length===x.length))configs.unshift({scheme:"zip",views:[base[i],base[j]],cost:2});
 for(let z of base)if(!scalar&&z.v.every((x,i)=>x.length===pairs[i].y.length&&x.length))configs.unshift({scheme:"scan",views:[z],cost:3});
 for(let cfg of configs.slice(0,24)){
  if(limit())break;meter.configurations++;
  let rows=[],initial=[];for(let i=0;i<pairs.length;i++){let y=pairs[i].y;for(let j=0;j<y.length;j++){let x=cfg.views.map(v=>v.v[i][j]);if(cfg.scheme==="scan"){if(j===0){initial.push({x,y:y[j]});continue;}x.push(y[j-1]);}rows.push({x,y:y[j]});}}
  if(!rows.length||rows.length>200||initial.length>200)continue;
  let kind=typeof rows[0].x[0];if(!["number","string"].includes(kind)||!rows.every(r=>r.x.every(x=>typeof x===kind)))continue;
  let init=cfg.scheme==="scan"?fitBody(initial,1,kind):null;if(cfg.scheme==="scan"&&!init)continue;let body=fitBody(rows,rows[0].x.length,kind);if(!body)continue;
  let program={scheme:cfg.scheme,views:cfg.views.map(x=>x.ast),body:body.e,init:init?.e??null,newBody:body.newBody||!!init?.newBody,cost:cfg.cost+body.cost+(init?.cost||0)};
  meter.sourceChecks++;if(pairs.every(p=>same(runAligned(program,p.x,lib,lifts),p.y)))all.push(program);
 }
 all.sort((a,b)=>a.cost-b.cost||Number(a.newBody)-Number(b.newBody));return {program:all[0]??null,candidates:all,meter,wall_ms:Date.now()-t};
}
function runAligned(p,args,lib,lifts){if(!p)return null;let vs=p.views.map(x=>execLift(x,args,lib,lifts));if(vs.some(x=>!Array.isArray(x))||vs.some(x=>x.length!==vs[0].length))return null;let out=[];for(let j=0;j<vs[0].length;j++){let x=vs.map(v=>v[j]);let y=p.scheme==="scan"?(j===0?atomEval(p.init,x):atomEval(p.body,[...x,out[j-1]])):atomEval(p.body,x);if(y===null||y===undefined)return null;out.push(y);}return out;}
function alignedPortfolio(p,lib){if(p.status!=="READY")return {index:p.index,status:p.status,arms:{}};let lifts=compileLifts(),a=synthLift(p.source,lib,"lift",6,60000,64),s=a.program?null:spanSynth(p.source,lib),prior=a.program?{kind:"ast",program:a.program}:s?.program?{kind:"span",program:s.program}:null;let fixed=alignedSynth(p.source,lib,"fixed"),induced=alignedSynth(p.source,lib,"induced");
 function save(z){return {...z,outputs:z.program?p.target.map(x=>decode(runAligned(z.program,x,lib,lifts),p.ot)):null};}let old={program:prior,outputs:prior?p.target.map(x=>decode(prior.kind==="ast"?execLift(prior.program,x,lib,lifts):runSpan(prior.program,x,lib,lifts),p.ot)):null,meter:{ast:a.meter,span:s?.meter??null},wall_ms:a.wall_ms+(s?.wall_ms||0)};
 let f=save(fixed),i=save(induced);return {index:p.index,status:p.status,arms:{prior:old,fixed:f,induced:i,fallback:prior?{...old,route:"prior"}:{...i,route:"induced"}}};
}