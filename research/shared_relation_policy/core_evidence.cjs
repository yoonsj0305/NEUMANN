// Task-agnostic ordered multiset hypothesis learner. One interpreter for sequence and grid records.
// No task IDs, labels of task families, target gold, or target-specific dispatch.
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const cmp=(a,b)=>a<b?-1:a>b?1:0;
function view(g,kind){
 const H=g.length,W=g[0].length,all=g.flatMap((row,r)=>row.map((v,c)=>({v,r,c,i:r*W+c})));
 const count=new Map();for(let p of all)count.set(p.v,(count.get(p.v)||0)+1);
 const bg=[...count].sort((a,b)=>b[1]-a[1]||cmp(a[0],b[0]))[0][0];
 let p=kind==="all"?all:all.filter(q=>q.v!==bg);
 if(!p.length)return null;
 const coords=new Map(p.map(q=>[q.i,q]));
 for(let q of p){
  q.deg=0;for(let [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]){let r=q.r+dr,c=q.c+dc;if(r>=0&&r<H&&c>=0&&c<W&&coords.has(r*W+c))q.deg++;}
 }
 const ends=p.filter(q=>q.deg===1);
 if(p.length===1)ends.push(p[0],p[0]);
 if(ends.length===2&&p.every(q=>q.deg<=2)){
  for(let axis of ["r","c"]){
   let e=ends.slice().sort((a,b)=>a[axis]-b[axis]||a.i-b.i)[0],seen=new Set(),list=[];
   while(e&&!seen.has(e.i)){
    seen.add(e.i);list.push(e);
    let n=[];for(let [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]){let r=e.r+dr,c=e.c+dc;if(r>=0&&r<H&&c>=0&&c<W){let q=coords.get(r*W+c);if(q&&!seen.has(q.i))n.push(q);}}
    e=n[0];
   }
   if(list.length===p.length)list.forEach((q,j)=>q["path"+axis]=j);
  }
 }
 // Intrinsic row, column, index, token rank, degree, modular coordinates, path distances.
 // Relation definitions are fixed inductive biases, not autonomously invented operators.
 p.forEach((q,j)=>{q.j=j;for(let k of ["r","c","i","j"])for(let m of [2,3,4])q[k+"%"+m]=q[k]%m;});
 return p;
}
const KEYS=["i","j","r","c","v","deg","pathr","pathc",...["i","j","r","c"].flatMap(k=>[2,3,4].map(m=>k+"%"+m))];
const SPECS=KEYS.flatMap(k=>[1,-1].map(d=>({k,d})));
function makeCandidates(first,meter){
 const result=[];
 for(let kind of ["all","fg"]){
  let p=view(first.input,kind);if(!p)continue;
  let y=first.output.flat(),repeat=y.length/p.length;
  if(!Number.isInteger(repeat)||repeat<1||repeat>4)continue;
  let c=new Map();for(let q of p)c.set(q.v,(c.get(q.v)||0)+repeat);
  for(let v of y)c.set(v,(c.get(v)||0)-1);
  if([...c.values()].some(x=>x!==0))continue;
  // Match observed output type: flat row/column or rectangular shape preserved by cardinality.
  let h=first.output.length,w=first.output[0].length;
  const layouts=[];if(h===1)layouts.push("row");if(w===1)layouts.push("col");
  if(h===first.input.length&&w===first.input[0].length)layouts.push("shape");
  if(!layouts.length)continue;
  let usable=SPECS.filter(s=>p.every(q=>q[s.k]!==undefined));
  let keys=[[],...usable.map(a=>[a]),...usable.flatMap(a=>usable.filter(b=>a.k!==b.k).map(b=>[a,b]))];
  // All candidates screened by the same first source example. No test data in construction.
  for(let k of keys){
   let q=p.slice().sort((a,b)=>{for(let s of k){let v=cmp(a[s.k],b[s.k])*s.d;if(v)return v;}return a.i-b.i;});
   let vals=Array.from({length:repeat},()=>q.map(x=>x.v)).flat();
   meter.screened++;
   if(!equal(vals,y))continue;
   for(let layout of layouts)result.push({kind,repeat,keys:k,layout});
  }
 }
 return result;
}
function exec(g,pr){
 let p=view(g,pr.kind);if(!p||pr.keys.some(s=>p.some(q=>q[s.k]===undefined)))return null;
 let q=p.slice().sort((a,b)=>{for(let s of pr.keys){let v=cmp(a[s.k],b[s.k])*s.d;if(v)return v;}return a.i-b.i;});
 let a=Array.from({length:pr.repeat},()=>q.map(x=>x.v)).flat();
 if(pr.layout==="row")return [a];if(pr.layout==="col")return a.map(x=>[x]);
 if(a.length!==g.length*g[0].length)return null;
 return g.map((row,i)=>a.slice(i*row.length,(i+1)*row.length));
}
function id(p){return JSON.stringify(p);}
function family(k){return k.includes("%")?"mod":k.startsWith("path")?"path":k==="v"?"value":k==="deg"?"degree":"position";}
function features(pr,first){
 const p=view(first.input,pr.kind),n=p.length;
 const a=[1,pr.kind==="fg"?1:0,pr.repeat-1,pr.keys.length,pr.layout==="shape"?1:0];
 for(let j=0;j<2;j++){
  let s=pr.keys[j];let fam=s?family(s.k):"none";
  for(let k of ["none","mod","path","value","degree","position"])a.push(+(fam===k));
  a.push(s?.d===-1?1:0);
  a.push(s?new Set(p.map(q=>q[s.k])).size/n:0);
  a.push(s?+(p.every((q,i)=>i===0||cmp(p[i-1][s.k],q[s.k])*s.d<=0)):0);
 }
 // Learned features of the evidence, not named target family.
 a.push(first.input.length>1&&first.input[0].length>1?1:0);
 a.push(new Set(p.map(q=>q.v)).size/n);
 const grid=first.input.length>1&&first.input[0].length>1?1:0;
 for(let j=0;j<2;j++){let f=pr.keys[j]?family(pr.keys[j].k):'none';for(let k of ['none','mod','path','value','degree','position'])a.push(grid*+(f===k));}
 const ordered=p.slice().sort((a,b)=>{for(let s of pr.keys){let v=cmp(a[s.k],b[s.k])*s.d;if(v)return v;}return a.i-b.i;});
 const continuity=ordered.slice(1).filter((q,i)=>Math.abs(q.r-ordered[i].r)+Math.abs(q.c-ordered[i].c)===1).length/Math.max(1,n-1);
 a.push(continuity,grid*continuity);
 return a;
}
function staticOrder(a,b){return a.keys.length-b.keys.length||a.repeat-b.repeat||id(a).localeCompare(id(b));}
function train(episodes){
 const meter={screened:0,verified:0},rows=[],memory={};
 for(let ep of episodes){
  const first=ep[0],cs=makeCandidates(first,meter);
  for(let p of cs){
   let ok=ep.slice(1).every(x=>{meter.verified++;return equal(exec(x.input,p),x.output);});
   rows.push({f:features(p,first),y:+ok});
   if(ok)memory[id(p)]=(memory[id(p)]||0)+1;
  }
 }
 if(!rows.length)throw Error("no training rows");
 const d=rows[0].f.length,w=Array(d).fill(0);let pos=rows.filter(x=>x.y).length,neg=rows.length-pos;
 // Weighted binary logistic objective, deterministic full batch gradient.
 for(let epoch=0;epoch<80;epoch++){
  let grad=Array(d).fill(0);
  for(let row of rows){let z=w.reduce((s,v,i)=>s+v*row.f[i],0),pred=1/(1+Math.exp(-Math.max(-30,Math.min(30,z))));
   let e=(pred-row.y)/(row.y?Math.max(1,pos):Math.max(1,neg));
   for(let j=0;j<d;j++)grad[j]+=e*row.f[j];
  }
  for(let j=0;j<d;j++)w[j]-=.35*(grad[j]+.01*w[j]);
 }
 const loss=weights=>rows.reduce((s,row)=>{let z=weights.reduce((a,v,i)=>a+v*row.f[i],0);return s+Math.max(z,0)-row.y*z+Math.log1p(Math.exp(-Math.abs(z)));},0)/rows.length;
 return {w,memory,meter,rows:rows.length,positives:pos,negatives:neg,loss_before:loss(Array(d).fill(0)),loss_after:loss(w)};
}
function solve(trainPairs,testInputs,policy,arm,cap=8){
 let meter={screened:0,verified:0,attempts:0,observations_screened:0},first=trainPairs[0],cs=null,idx=0;
 // Choose the source observation with smallest consistent program version space. No target evidence.
 for(let i=0;i<trainPairs.length;i++){let c=makeCandidates(trainPairs[i],meter);meter.observations_screened++;if(cs===null||c.length<cs.length){cs=c;idx=i;first=trainPairs[i];}if(!cs.length)break;}
 let remaining=trainPairs.filter((_,i)=>i!==idx);
 const scores=new Map(); const score=p=>{if(!scores.has(p)){const f=features(p,first);scores.set(p,policy.w.reduce((s,v,i)=>s+v*f[i],0));}return scores.get(p);};
 if(arm==="learned")cs.sort((a,b)=>score(b)-score(a)||staticOrder(a,b));
 else if(arm==="memory")cs.sort((a,b)=>(policy.memory[id(b)]||0)-(policy.memory[id(a)]||0)||staticOrder(a,b));
 else cs.sort(staticOrder);
 let chosen=null,limit=arm==="exhaustive"?cs.length:Math.min(cap,cs.length);
 for(let p of cs.slice(0,limit)){meter.attempts++;if(remaining.every(x=>{meter.verified++;return equal(exec(x.input,p),x.output);})&&testInputs.every(x=>exec(x,p)!==null)){chosen=p;break;}}
 return {chosen,outputs:chosen?testInputs.map(x=>exec(x,chosen)):null,meter,candidates:cs.length,source_index:idx};
}
if(typeof module!=="undefined")module.exports={train,solve,exec};
