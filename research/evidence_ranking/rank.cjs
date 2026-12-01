// Shared ranker; fixed executable semantics, no task identifiers or test inputs.
// Training labels are source episode checks, never target task labels.
function rankProbes(pairs){
 let out=[];for(let p of pairs.slice(0,3)){for(let i=0;i<p.x.length;i++){
 let x=p.x[i],variants=Array.isArray(x)?[x.slice().reverse(),x.concat(x),x.slice(1),x.map(v=>typeof v==="number"?v+11:typeof v==="string"?v.toUpperCase():v),[]]:typeof x==="number"?[x+11,x-3,0]:[];
 for(let v of variants){let a=p.x.slice();a[i]=v;out.push(a);}
 }}return out.slice(0,30);
}
function rankExec(p,x,lib,lifts){return p.kind==="span"?runSpan(p.program,x,lib,lifts):execLift(p.program,x,lib,lifts);}
function rankFeatures(p,pairs,lib,lifts,probes){
 let s={nodes:0,depth:0,constants:0,bits:0,uses:new Set(),families:{},scalarNodes:0,rewrites:0,parts:0};
 const bump=k=>s.families[k]=(s.families[k]||0)+1;
 function walk(e,depth){s.nodes++;s.depth=Math.max(s.depth,depth);if(e[0]==="a"){s.uses.add(e[1]);return;}if(e[0]==="k"){s.constants++;s.bits+=typeof e[1]==="number"?Math.log2(2+Math.abs(e[1])):2+String(e[1]).length;return;}
 let l=lifts.find(x=>x.id===e[0]);if(l){bump(l.scheme);s.scalarNodes+=l.syntax;function atom(a){if(a[0]==="k"){s.constants++;s.bits+=Math.log2(2+Math.abs(a[1]));}else if(a[0]!=="a"){bump("atom:"+a[0]);a.slice(1).forEach(atom);}}atom(l.e);}else bump(e[0]);e.slice(1).forEach(x=>walk(x,depth+1));}
 if(p.kind==="span"){for(let part of p.program.parts){s.parts++;bump("part:"+part.kind);if(part.ast)walk(part.ast,1);if(part.kind==="constant"){s.constants+=part.v.length;s.bits+=part.v.length*4;}if(part.kind==="rewrite"){s.rewrites+=part.rules.length;s.bits+=part.rules.length*8;}if(part.kind==="span"){for(let z of [part.start,part.end]){bump("bound:"+z[0]);s.nodes++;if(z[0]==="edge")s.bits+=Math.log2(2+z[2]);else{s.bits+=3+Math.log2(2+Math.abs(z[3]));}}}}}else walk(p.program,1);
 let pv=probes.map(x=>{try{return rankExec(p,x,lib,lifts);}catch{return null;}});
 let valid=pv.filter(x=>x!==null&&x!==undefined),vary=new Set(valid.map(JSON.stringify)).size;
 let avgLen=valid.reduce((a,v)=>a+(Array.isArray(v)?v.length:1),0)/Math.max(1,valid.length);
 let sourceLen=pairs.reduce((a,v)=>a+(Array.isArray(v.y)?v.y.length:1),0)/pairs.length;
 let string=+(pairs[0].x.some(x=>Array.isArray(x)&&x.some(v=>typeof v==="string")));
 let mdl=s.nodes+s.scalarNodes*.7+s.bits*.5+s.parts+s.rewrites*2;
 const keys=["map","filter","runs","zip","scan","reduce","atom:add","atom:sub","atom:mul","atom:divT","atom:mod","atom:eqA","atom:ltA","atom:notB","atom:if","rev","sort","unique","cat","take","drop","sliceFrom","sliceTo","atAtom","atSeq","wrap","flatten","part:span","part:rewrite","part:constant","bound:edge","bound:boundary"];
 let f=[1,mdl/30,s.nodes/10,s.depth/6,s.constants/8,s.bits/40,s.uses.size/pairs[0].x.length,s.rewrites/8,s.parts/6,valid.length/Math.max(1,pv.length),vary/Math.max(1,pv.length),Math.min(4,avgLen/Math.max(1,sourceLen)),string,+Array.isArray(pairs[0].y),pairs.length/4,Math.min(1,sourceLen/30),+(p.kind==="span")];
 for(let k of keys){let v=Math.min(3,s.families[k]||0);f.push(v,v*string);}
 return {f,mdl,probeSignature:JSON.stringify(pv)};
}
function poolRank(p,lib){
 let t=Date.now(),lifts=compileLifts(),q=collectLift(p.source,lib,"lift",6,60000,64),s=spanSynth(p.source,lib),probes=rankProbes(p.source);
 let entries=q.candidates.map(program=>({kind:"ast",program}));if(s.program)entries.push({kind:"span",program:s.program});
 let seen=new Set(),rows=[];for(let e of entries){let key=JSON.stringify(e);if(seen.has(key))continue;seen.add(key);if(!p.source.every(x=>eq(rankExec(e,x.x,lib,lifts),x.y)))throw Error("source fit invalid");rows.push({...e,...rankFeatures(e,p.source,lib,lifts,probes)});}
 let prior=q.program?{kind:"ast",program:q.program}:s.program?{kind:"span",program:s.program}:null;
 return {rows,prior,meter:{ast:q.meter,span:s.meter,probes:probes.length,featureEvaluations:rows.length*probes.length},wall_ms:Date.now()-t};
}
function sourceRankEpisode(p,lib){let q=poolRank(p,lib),lifts=compileLifts(),rows=q.rows.map(v=>({f:v.f,y:+p.target.every((x,i)=>eq(rankExec(v,x,lib,lifts),p.gold[i])),mdl:v.mdl,kind:v.kind}));return {id:p.id,rows,meter:q.meter,wall_ms:q.wall_ms};}
function fitRanking(episodes){let rows=episodes.flatMap(e=>e.rows),d=rows[0]?.f.length;if(!d)throw Error("no source labels");let w=Array(d).fill(0),pos=rows.filter(x=>x.y).length,neg=rows.length-pos;
 let dot=(w,f)=>w.reduce((s,v,i)=>s+v*f[i],0);let loss=()=>rows.reduce((s,r)=>{let z=dot(w,r.f);return s+Math.max(z,0)-r.y*z+Math.log1p(Math.exp(-Math.abs(z)));},0)/rows.length;let before=loss();
 for(let e=0;e<120;e++){let g=Array(d).fill(0);for(let r of rows){let p=1/(1+Math.exp(-Math.max(-30,Math.min(30,dot(w,r.f))))),err=(p-r.y)/(r.y?Math.max(1,pos):Math.max(1,neg));for(let i=0;i<d;i++)g[i]+=err*r.f[i];}for(let i=0;i<d;i++)w[i]-=.15*(g[i]+.03*w[i]);}
 return {w,rows:rows.length,pos,neg,lossBefore:before,lossAfter:loss(),episodes:episodes.length};
}
function predictRank(p,lib,w){if(p.status!=="READY")return {index:p.index,status:p.status,arms:{}};let q=poolRank(p,lib),lifts=compileLifts(),dot=f=>w.reduce((s,v,i)=>s+v*f[i],0),mdl=q.rows.slice().sort((a,b)=>a.mdl-b.mdl),learned=q.rows.slice().sort((a,b)=>dot(b.f)-dot(a.f)||a.mdl-b.mdl);
 let choices={prior:q.prior,first:q.rows[0],mdl:mdl[0],learned:learned[0]},arms={};for(let [k,v] of Object.entries(choices))arms[k]={program:v?{kind:v.kind,program:v.program}:null,outputs:v?p.target.map(x=>decode(rankExec(v,x,lib,lifts),p.ot)):null,mdl:v?.mdl??null,score:v?.f?dot(v.f):null};
 // Candidate outputs frozen, separately scored as diagnostic oracle only, not deployable.
 let candidates=q.rows.map(v=>({kind:v.kind,program:v.program,mdl:v.mdl,score:dot(v.f),outputs:p.target.map(x=>decode(rankExec(v,x,lib,lifts),p.ot))}));
 return {index:p.index,status:p.status,sourceCount:p.source.length,arms,candidates,meter:q.meter,wall_ms:q.wall_ms};
}