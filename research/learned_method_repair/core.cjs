// Shared typed executable repair policy. No new executable semantics.
// Contextual production probabilities and edit transitions learned on source-certified traces.
function methodRng(seed){let s=seed>>>0||1;return n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)%n;};}
function methodGrammar(lib,lifts){return catalog.concat(extraCatalog).map(([id,ins,out])=>({id,ins:[...ins],out})).concat(lib.map(x=>({id:x.id,ins:x.ins,out:x.out})),lifts.map(x=>({id:x.id,ins:x.ins,out:x.out})));}
function methodSize(e){return e[0]==="a"||e[0]==="k"?1:1+e.slice(1).reduce((s,x)=>s+methodSize(x),0);}
function methodContext(pairs){let p=pairs[0],sample=p.x.flat(1).find(x=>x!==undefined);return p.x.map(signature).join("")+":"+signature(p.y)+":"+typeof sample;}
function methodNodes(e,grammar,types,path=[],parent="root",slot=0,expected=null){
 let t=e[0]==="a"?types[e[1]]:e[0]==="k"?"V":grammar.find(o=>o.id===e[0])?.out;
 if(!t)return [];
 let nodes=[{e,t,path,parent,slot,expected:expected??t}];let o=grammar.find(o=>o.id===e[0]);
 if(o)for(let i=0;i<o.ins.length;i++)nodes.push(...methodNodes(e[i+1],grammar,types,path.concat(i+1),e[0],i,o.ins[i]));
 return nodes;
}
function methodReplace(e,path,z){if(!path.length)return z;let a=e.slice();a[path[0]]=methodReplace(a[path[0]],path.slice(1),z);return a;}
function methodValid(e,g,types,wanted){if(e[0]==="a")return types[e[1]]===wanted;if(e[0]==="k")return wanted==="V";let op=g.find(o=>o.id===e[0]);return !!op&&op.out===wanted&&op.ins.length===e.length-1&&op.ins.every((t,i)=>methodValid(e[i+1],g,types,t));}
function methodEval(e,pairs,lib,lifts){let vals=pairs.map(p=>{try{return execLift(e,p.x,lib,lifts);}catch{return null;}});let err=vals.reduce((s,x,i)=>s+distance(x,pairs[i].y),0)/pairs.length;
 let residual=vals.some(x=>x===null||x===undefined)?"invalid":vals.some((x,i)=>Array.isArray(x)&&Array.isArray(pairs[i].y)&&x.length!==pairs[i].y.length)?"shape":err===0?"exact":"value";
 return {err,residual,exact:vals.every((x,i)=>eq(x,pairs[i].y))};}
function methodLearn(episodes,lib){
 let lifts=compileLifts(),g=methodGrammar(lib,lifts),prod={},edits={},memory=[],seen=new Set(),receipts=[],nRep=0,checks=0;
 function inc(table,k,v){let x=table[k]??(table[k]={});x[v]=(x[v]||0)+1;}
 for(let ep of episodes){let e=ep.program,pairs=ep.source.concat(ep.check),types=ep.source[0].x.map(signature),out=signature(ep.source[0].y),ctx=methodContext(ep.source);
  if(!methodValid(e,g,types,out)){receipts.push({id:ep.id,status:"TYPE_FAIL"});continue;}
  checks++;if(!methodEval(e,pairs,lib,lifts).exact){receipts.push({id:ep.id,status:"CHECK_FAIL"});continue;}
  let k=JSON.stringify(e);if(!seen.has(k)){seen.add(k);memory.push({program:e,types,out});}
  let nodes=methodNodes(e,g,types),rep=0;
  for(let n of nodes){let id=n.e[0];inc(prod,ctx+"|"+n.t+"|"+n.parent+"|"+n.slot,id);inc(prod,ctx+"|"+n.t,id);inc(prod,n.t,id);
   let o=g.find(x=>x.id===id);if(!o)continue;
   let alternatives=g.filter(x=>x.out===o.out&&eq(x.ins,o.ins)&&x.id!==id);
   // Deterministically sample every structural position and at most 12 alternative operators.
   let rand=methodRng(7919+nodes.length*13+n.path.reduce((s,v)=>s*7+v,0));
   for(let j=0;j<12&&alternatives.length;j++){let i=rand(alternatives.length),z=alternatives.splice(i,1)[0],bad=methodReplace(e,n.path,[z.id,...n.e.slice(1)]);checks++;let v=methodEval(bad,pairs,lib,lifts);
    if(v.exact)continue;
    inc(edits,ctx+"|"+v.residual+"|"+z.id,id);inc(edits,v.residual+"|"+z.id,id);inc(edits,v.residual+"|"+n.t,id);rep++;nRep++;
   }
  }
  receipts.push({id:ep.id,status:"VERIFIED",program:e,repairPairs:rep});
 }
 return {prod,edits,memory,receipts,repairPairs:nRep,verificationCalls:checks};
}
function methodSearch(pairs,lib,model,arm,limit=4096,seed=739183){
 let t=Date.now(),g=methodGrammar(lib,compileLifts()),lifts=compileLifts(),types=pairs[0].x.map(signature),out=signature(pairs[0].y),ctx=methodContext(pairs),rand=methodRng(seed),seen=new Set(),pop=[],meter={eval:0,attempts:0,invalid:0,duplicate:0,learnedProposals:0,acceptedLearned:0,improvements:0},found=null;
 let constants=[-2,-1,0,1,2,3,4,5,10,true,false];let extra=new Set();for(let p of pairs)if(Array.isArray(p.y))for(let y of p.y)if(typeof y==="string")extra.add(y);constants.push(...[...extra].slice(0,16));
 function terminals(t){return types.flatMap((v,i)=>v===t?[["a",i]]:[]).concat(t==="V"?constants.map(v=>["k",v]):[]);}
 function pick(xs,weights){if(!xs.length)return null;if(!weights)return xs[rand(xs.length)];let sum=weights.reduce((a,b)=>a+b,0),u=(rand(1000000)/1000000)*sum;for(let i=0;i<xs.length;i++){u-=weights[i];if(u<0)return xs[i];}return xs.at(-1);}
 function prob(id,t,parent,slot){return 1+(model.prod[ctx+"|"+t+"|"+parent+"|"+slot]?.[id]||0)*12+(model.prod[ctx+"|"+t]?.[id]||0)*4+(model.prod[t]?.[id]||0);}
 function construct(t,depth,parent="root",slot=0){
  let ts=terminals(t),ops=depth>0?g.filter(o=>o.out===t):[],choices=ts.map(e=>({e,id:e[0]})).concat(ops.map(o=>({o,id:o.id})));
  let z=pick(choices,arm==="C"?choices.map(x=>prob(x.id,t,parent,slot)):null);if(!z)return null;if(z.e)return z.e;
  let a=z.o.ins.map((v,i)=>construct(v,depth-1,z.o.id,i));return a.some(x=>!x)?null:[z.o.id,...a];
 }
 function offer(e,origin){meter.attempts++;if(!e||methodSize(e)>14||!methodValid(e,g,types,out)){meter.invalid++;return;}let k=JSON.stringify(e);if(seen.has(k)){meter.duplicate++;return;}seen.add(k);if(meter.eval>=limit)return;meter.eval++;
  let q=methodEval(e,pairs,lib,lifts),row={e,origin,...q,cost:methodSize(e)};
  if(q.exact){found=row;return;}
  if(!pop.length||q.err<pop[0].err){meter.improvements++;if(origin==="learned")meter.acceptedLearned++;}
  pop.push(row);pop.sort((a,b)=>a.err-b.err||a.cost-b.cost);if(pop.length>32)pop.length=32;
 }
 for(let e of terminals(out)){offer(e,"terminal");if(found)break;}
 if(!found&&arm!=="A")for(let m of model.memory){if(methodValid(m.program,g,types,out)){offer(m.program,"memory");if(found)break;}}
 while(!found&&meter.eval<limit&&meter.attempts<limit*12){
  let e=null,learned=arm==="C";if(learned)meter.learnedProposals++;
  if(!pop.length||rand(4)===0)e=construct(out,1+rand(4));
  else{
   let root=pop[rand(Math.min(pop.length,12))],nodes=methodNodes(root.e,g,types),n=nodes[rand(nodes.length)],old=g.find(o=>o.id===n.e[0]),z=null;
   if(old&&rand(2)===0){let opts=g.filter(o=>o.out===old.out&&eq(o.ins,old.ins)&&o.id!==old.id);
    let weights=learned?opts.map(o=>prob(o.id,n.t,n.parent,n.slot)+20*(model.edits[ctx+"|"+root.residual+"|"+old.id]?.[o.id]||0)+6*(model.edits[root.residual+"|"+old.id]?.[o.id]||0)+(model.edits[root.residual+"|"+n.t]?.[o.id]||0)):null;
    let p=pick(opts,weights);if(p)z=[p.id,...n.e.slice(1)];
   }
   if(!z)z=construct(n.t,rand(3),n.parent,n.slot);
   if(z)e=methodReplace(root.e,n.path,z);
  }
  offer(e,learned?"learned":"uniform");
 }
 return {program:found?.e??null,origin:found?.origin??null,meter,wall_ms:Date.now()-t,newProgram:!!found&&!model.memory.some(m=>eq(m.program,found.e))};
}
function methodPortfolio(p,lib,model){
 if(p.status!=="READY")return {index:p.index,status:p.status,arms:{}};
 let lifts=compileLifts(),a=synthLift(p.source,lib,"lift",6,60000,64),s=a.program?null:spanSynth(p.source,lib),prior=a.program?{kind:"ast",program:a.program}:s?.program?{kind:"span",program:s.program}:null;
 let execute=(prog,x)=>prog.kind==="ast"?execLift(prog.program,x,lib,lifts):runSpan(prog.program,x,lib,lifts);
 let predict=prog=>prog?p.target.map(x=>decode(execute(prog,x),p.ot)):null;
 let old={program:prior,outputs:predict(prior),meter:{ast:a.meter,span:s?.meter??null},wall_ms:a.wall_ms+(s?.wall_ms||0)},arms={prior:old};
 for(let k of ["A","B","C"]){let q=methodSearch(p.source,lib,model,k),prog=q.program?{kind:"ast",program:q.program}:null;arms[k]={...q,outputs:predict(prog),portfolioOutputs:prior?old.outputs:predict(prog),portfolioRoute:prior?"prior":q.origin};}
 return {index:p.index,status:p.status,arms};
}
