// Shared finite relation algebra. Fit whole-program identity from source examples.
// No task IDs or target output are used. This is a fixed-bias development core, not open-ended invention.
function solve(task,mode="relations"){
 const start=Date.now(),meter={views:0,programs:0,relation_checks:0,source_exact:0};
 const key=g=>JSON.stringify(g),same=(a,b)=>key(a)===key(b),bbox=p=>{let a=p.map(x=>x[0]),b=p.map(x=>x[1]);return [Math.min(...a),Math.min(...b),Math.max(...a),Math.max(...b)];};
 function views(g){
  const H=g.length,W=g[0].length,all=g.flatMap((row,r)=>row.map((v,c)=>[r,c,v])),counts=Array(10).fill(0);
  for(let p of all)counts[p[2]]++;
  const colors=Array.from({length:10},(_,i)=>i).filter(i=>counts[i]).sort((a,b)=>counts[b]-counts[a]||a-b),bg=colors[0],out=new Map();
  const put=(name,p,read=(r,c)=>g[r]?.[c])=>{if(p.length)out.set(name,{p,read});};
  const connected=(p,diag)=>{let m=new Map(p.map(a=>[a[0]*W+a[1],a])),groups=[];for(let a of p){let k=a[0]*W+a[1];if(!m.has(k))continue;let group=[a];m.delete(k);for(let i=0;i<group.length;i++){let [r,c]=group[i];for(let dr=-1;dr<=1;dr++)for(let dc=-1;dc<=1;dc++){if(!dr&&!dc||!diag&&Math.abs(dr)+Math.abs(dc)!==1)continue;let y=r+dr,x=c+dc;if(y<0||x<0||y>=H||x>=W)continue;let z=y*W+x;if(m.has(z)){group.push(m.get(z));m.delete(z);}}}groups.push(group);}return groups;};
  const order=(p,q,kind)=>{let a=bbox(p),b=bbox(q);if(kind==="row")return a[0]-b[0]||a[1]-b[1];if(kind==="col")return a[1]-b[1]||a[0]-b[0];if(kind==="large")return q.length-p.length||a[0]-b[0]||a[1]-b[1];if(kind==="small")return p.length-q.length||a[0]-b[0]||a[1]-b[1];if(kind==="colorful")return new Set(q.map(x=>x[2])).size-new Set(p.map(x=>x[2])).size||q.length-p.length;if(kind==="plain")return new Set(p.map(x=>x[2])).size-new Set(q.map(x=>x[2])).size||q.length-p.length;return 0;};
  const collections=new Map();
  function addGroups(name,groups,read){groups=groups.filter(p=>p.length);if(!groups.length)return;collections.set(name,groups);for(let sort of ["row","col","large","small","colorful","plain"]){let s=groups.slice().sort((a,b)=>order(a,b,sort));put(name+":"+sort+":first",s[0],read);put(name+":"+sort+":last",s.at(-1),read);}put(name+":union",groups.flat(),read);}
  put("all",all);let fg=all.filter(x=>x[2]!==bg);put("foreground",fg);
  const bycolor=colors.filter(c=>c!==bg).map(c=>all.filter(x=>x[2]===c));addGroups("color",bycolor);
  for(let d of [false,true]){addGroups("component"+d,connected(fg,d));addGroups("monochrome"+d,bycolor.flatMap(p=>connected(p,d)));}
  if(mode==="relations"||mode==="topology"){
   // Infer the strongest non-identity spatial involution of each generic affine class.
   // Score by matching overlap, penalizing uncovered and contradictory cells; no output-dependent choice.
   const specs=[
    ["r",(r,c,k)=>[k-r,c],H],["c",(r,c,k)=>[r,k-c],W],
    ["d",(r,c,k)=>[c+k,r-k],Math.max(H,W)],["a",(r,c,k)=>[k-c,k-r],Math.max(H,W)],
   ];
   for(let [tag,f,dim] of specs){
    let best=null;
    for(let k=-(dim-1);k<=2*(dim-1);k++){
     let sameN=0,overlap=0,informative=0;
     for(let [r,c,v] of all){let [y,x]=f(r,c,k);if(y<0||x<0||y>=H||x>=W||y===r&&x===c)continue;overlap++;let u=g[y][x];sameN+=+(v===u);informative+=+(v!==bg||u!==bg);meter.relation_checks++;}
     if(overlap<.55*H*W||!informative)continue;
     let score=(2*sameN-overlap)-.15*(H*W-overlap);
     if(!best||score>best.score)best={k,score,sameN,overlap};
    }
    if(!best||best.sameN/best.overlap<.55)continue;
    const pair=(r,c)=>f(r,c,best.k),read=(r,c)=>{let [y,x]=pair(r,c);return g[y]?.[x];};
    let p=all.filter(([r,c,v])=>read(r,c)!==undefined&&read(r,c)!==v);
    if(!p.length)continue;
    const sides=[p.filter(([r,c])=>{let [y,x]=pair(r,c);return r<y||r===y&&c<x;}),p.filter(([r,c])=>{let [y,x]=pair(r,c);return r>y||r===y&&c>x;})];
    for(let readMode of ["self","pair"]){let rd=readMode==="self"?(r,c)=>g[r]?.[c]:read;
     const prefix="res:"+tag+":"+readMode;
     addGroups(prefix+":side",sides,rd);
     addGroups(prefix+":cc4",connected(p,false),rd);addGroups(prefix+":cc8",connected(p,true),rd);
     // View properties are measured on the original cells; candidate render may read a related view.
     for(let i=0;i<2;i++)put(prefix+":side"+i,sides[i],rd);
    }
   }
  }
  // Infer an intrinsic one-dimensional coordinate if the observed adjacency graph is a path.
  // A path representation is valid only when all foreground vertices have degree <=2,
  // exactly two endpoints (or a single vertex), and traversal covers every vertex.
  const paths=new Map();
  if(mode==="topology"){
    for(let diag of [false,true]){
      let graph=new Map(fg.map(p=>[p[0]*W+p[1],{p,adj:[]}]));
      for(let [k,v] of graph){let [r,c]=v.p;for(let dr=-1;dr<=1;dr++)for(let dc=-1;dc<=1;dc++){
        if(!dr&&!dc||!diag&&Math.abs(dr)+Math.abs(dc)!==1)continue;
        let y=r+dr,x=c+dc;if(y<0||x<0||y>=H||x>=W)continue;
        let q=y*W+x;if(graph.has(q))v.adj.push(q);
      }}
      if(!graph.size||[...graph.values()].some(v=>v.adj.length>2))continue;
      let ends=[...graph].filter(([k,v])=>v.adj.length===1).map(([k])=>k);
      if(graph.size===1)ends=[...graph.keys(),...graph.keys()];
      if(ends.length!==2)continue;
      for(let sort of ["row","col"]){
        let E=ends.slice().sort((a,b)=>sort==="row"?a-b:(a%W-b%W)||a-b);
        for(let flip of [false,true]){
          let visited=new Set(),p=[],cur=E[+flip];
          while(cur!==undefined&&!visited.has(cur)){visited.add(cur);let v=graph.get(cur);p.push(v.p);cur=v.adj.find(q=>!visited.has(q));}
          if(p.length===graph.size)paths.set("path"+(diag?8:4)+":"+sort+(flip?"rev":""),p);
        }
      }
    }
  }
  return {g,H,W,bg,out,collections,order,paths};
 }
 function render(v){
  const outputs=new Map(),set=(k,g)=>{if(g?.length&&g[0]?.length&&g.length<=30&&g[0].length<=30&&g.every(r=>r.length===g[0].length&&r.every(x=>Number.isInteger(x)&&x>=0&&x<=9)))outputs.set(k,g);};
  for(let [name,{p,read}] of v.out){
   meter.views++;
   let [r0,c0,r1,c1]=bbox(p);
   let crop=Array.from({length:r1-r0+1},(_,i)=>Array.from({length:c1-c0+1},(_,j)=>read(r0+i,c0+j)));
   let mask=new Set(p.map(x=>x[0]*v.W+x[1]));
   let sparse=crop.map((row,i)=>row.map((x,j)=>mask.has((r0+i)*v.W+c0+j)?x:v.bg));
   for(let [tag,g] of [["crop",crop],["mask",sparse]]){set(name+":"+tag,g);set(name+":"+tag+":tr",g[0].map((_,i)=>g.map(r=>r[i])));}
   let erase=v.g.map(row=>row.slice()),keep=v.g.map(row=>row.map(()=>v.bg)),replace=v.g.map(row=>row.slice());
   for(let [r,c] of p){erase[r][c]=v.bg;keep[r][c]=read(r,c);replace[r][c]=read(r,c);}
   set(name+":erase",erase);set(name+":keep",keep);set(name+":replace",replace);
  }
  for(let [name,groups] of v.collections){
   // Ordered aggregation: one token per member or per entity, using only measured member values.
   for(let sort of ["row","col","large","small"]){
    let G=groups.slice().sort((a,b)=>v.order(a,b,sort));
    for(let reduce of ["all","mode","first"]){
     let vals=G.flatMap(p=>{let q=p.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]);if(reduce==="all")return q.map(x=>x[2]);if(reduce==="first")return [q[0][2]];let C=Array(10).fill(0);for(let x of q)C[x[2]]++;return [C.indexOf(Math.max(...C))];});
     set(name+":"+sort+":"+reduce+":row",[vals]);set(name+":"+sort+":"+reduce+":col",vals.map(x=>[x]));
    }
   }
  }
  for(let [name,p] of v.paths){
   let vals=p.map(x=>x[2]);
   set(name+":row",[vals]);set(name+":col",vals.map(x=>[x]));
  }
  meter.programs+=outputs.size;return outputs;
 }
 const source=task.train.map(p=>render(views(p.input))),gold=task.train.map(p=>p.output);
 // Programs are named only by generic algebraic operations, not task identity.
 const candidates=[...source[0].keys()].filter(k=>source.every((m,i)=>m.has(k)&&same(m.get(k),gold[i])));
 meter.source_exact=candidates.length;
 const complexity=k=>k.split(":").length;
 candidates.sort((a,b)=>complexity(a)-complexity(b)||a.localeCompare(b));
 let loo=0,looRows=[];
 for(let i=0;i<source.length;i++){
   let other=source.filter((_,j)=>j!==i),ys=gold.filter((_,j)=>j!==i);
   if(!other.length)continue;
   let cs=[...other[0].keys()].filter(k=>other.every((m,j)=>m.has(k)&&same(m.get(k),ys[j]))).sort((a,b)=>complexity(a)-complexity(b)||a.localeCompare(b));
   let k=cs[0],ok=!!k&&source[i].has(k)&&same(source[i].get(k),gold[i]);loo+=+ok;looRows.push({candidate:k??null,exact:ok,n:cs.length});
 }
 const test=task.test.map(p=>render(views(p.input)));
 let chosen=candidates.find(k=>test.every(m=>m.has(k)))??null;
 return {mode,chosen,outputs:chosen?test.map(m=>m.get(chosen)):null,candidates,loo,looRows,meter,wall_ms:Date.now()-start};
}
if(typeof module!=="undefined")module.exports={solve};
