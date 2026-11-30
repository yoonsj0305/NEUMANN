// General relation-derived grid program diagnostic; no task identifiers or gold input.
function compileAndPredict(task, mode="relational") {
  const now=Date.now(), meter={feature_rows:0,feature_values:0,split_checks:0,shape_pairs:0,models:0,exact_models:0,loo_fits:0};
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b), count=xs=>{const m=new Map();for(const x of xs)m.set(x,(m.get(x)||0)+1);return m;};
  const rank=xs=>[...count(xs)].sort((a,b)=>b[1]-a[1]||a[0]-b[0]).map(x=>x[0]);
  const shape=g=>[g.length,g[0].length], get=(g,r,c)=>g[r]?.[c]??-1, valid=(r,c,g)=>r>=0&&c>=0&&r<g.length&&c<g[0].length;
  function components(g,bg,diag=false,mono=false){
    let seen=new Set(), out=[],ds=[[-1,0],[1,0],[0,-1],[0,1],...(diag?[[-1,-1],[-1,1],[1,-1],[1,1]]:[])];
    for(let r=0;r<g.length;r++)for(let c=0;c<g[0].length;c++){
      if(g[r][c]===bg||seen.has(r*g[0].length+c))continue;
      let pts=[[r,c]],col=g[r][c];seen.add(r*g[0].length+c);
      for(let i=0;i<pts.length;i++)for(let [dr,dc] of ds){
        let y=pts[i][0]+dr,x=pts[i][1]+dc,k=y*g[0].length+x;
        if(valid(y,x,g)&&g[y][x]!==bg&&(!mono||g[y][x]===col)&&!seen.has(k)){seen.add(k);pts.push([y,x]);}
      }
      let rs=pts.map(p=>p[0]),cs=pts.map(p=>p[1]),y0=Math.min(...rs),x0=Math.min(...cs),h=Math.max(...rs)-y0+1,w=Math.max(...cs)-x0+1;
      out.push({pts,h,w,y0,x0,area:pts.length,colors:rank(pts.map(([y,x])=>g[y][x]))});
    }
    return out;
  }
  function context(g){
    const [H,W]=shape(g),pal=rank(g.flat()),bg=pal[0], summaries={}, views={};
    for(let b of [0,bg])for(let d of [false,true])for(let m of [false,true]){
      let key=`${b===0?"zero":"mode"}_${+d}_${+m}`;let co=components(g,b,d,m);views[key]=co;
      summaries[key+"_n"]=co.length;
      summaries[key+"_shapes"]=new Set(co.map(o=>o.h+"x"+o.w)).size;
      summaries[key+"_areas"]=new Set(co.map(o=>o.area)).size;
      summaries[key+"_maxarea"]=Math.max(0,...co.map(o=>o.area));
      summaries[key+"_minarea"]=co.length?Math.min(...co.map(o=>o.area)):0;
    }
    const pts=[];for(let r=0;r<H;r++)for(let c=0;c<W;c++)if(g[r][c]!==bg)pts.push([r,c]);
    let box=pts.length?[Math.min(...pts.map(p=>p[0])),Math.min(...pts.map(p=>p[1])),Math.max(...pts.map(p=>p[0])),Math.max(...pts.map(p=>p[1]))]:[0,0,H-1,W-1];
    let terms={H,W,H2:H/2,W2:W/2,H3:H/3,W3:W/3,Hm1:H-1,Wm1:W-1,Hp1:H+1,Wp1:W+1,Hm2:H-2,Wm2:W-2,boxH:box[2]-box[0]+1,boxW:box[3]-box[1]+1,colors:pal.length,colorsm1:pal.length-1,...summaries};
    return {g,H,W,pal,bg,box,terms,views};
  }
  const train=task.train.map(p=>({x:context(p.input),y:p.output})),tests=task.test.map(p=>context(p.input));
  function axisRules(axis){
    let rules=[], ys=train.map(d=>shape(d.y)[axis]); if(ys.every(v=>v===ys[0]))rules.push({name:"const:"+ys[0],cost:2,read:()=>ys[0]});
    for(let k of Object.keys(train[0].x.terms)){
      if(train.every((d,i)=>d.x.terms[k]===ys[i]))rules.push({name:k,cost:k==="H"||k==="W"?1:k.endsWith("_n")?3:2,read:d=>d.terms[k]});
    }
    return rules.sort((a,b)=>a.cost-b.cost||a.name.localeCompare(b.name));
  }
  // Deduplicate observationally equivalent dimension rules on visible inputs, not target outputs.
  const sr=[], seenShapes=new Set();for(let a of axisRules(0))for(let b of axisRules(1)){
    let dims=tests.map(t=>[a.read(t),b.read(t)]);
    if(dims.some(([h,w])=>!Number.isInteger(h)||!Number.isInteger(w)||h<1||w<1||h>30||w>30))continue;
    let key=JSON.stringify(dims);if(seenShapes.has(key))continue;seenShapes.add(key);sr.push({a,b,dims,cost:a.cost+b.cost});
  }
  sr.sort((a,b)=>a.cost-b.cost);meter.shape_pairs=sr.length;
  function featureRow(d,r,c,h,w,mode){
    const {g,H,W,pal,bg,box,views}=d, f={}, put=(k,v)=>{f[k]=String(v);};
    const role=v=>v<0?-1:pal.indexOf(v);
    put("out_r",r);put("out_c",c);put("rmod2",r%2);put("cmod2",c%2);
    put("out_top",r===0);put("out_bottom",r===h-1);put("out_left",c===0);put("out_right",c===w-1);
    let p=get(g,r,c);put("cell",p);put("cell_role",role(p));put("cell_bg",p===bg);
    if(mode==="cell")return f;
    const samples=[];
    const sample=(k,y,x)=>{let v=get(g,y,x);samples.push([k,v]);put(k,v);put(k+"_role",role(v));put(k+"_bg",v===bg);return v;};
    const rr=Math.floor(r*H/h),cc=Math.floor(c*W/w);
    sample("scaled",rr,cc);sample("reverse_r",H-1-r,c);sample("reverse_c",r,W-1-c);sample("transpose",c,r);
    sample("bbox",box[0]+r,box[1]+c);
    // Aligned tiles/panels from shape ratio, no task-specific split location.
    for(let i=0;i<Math.min(4,Math.floor(H/h));i++)for(let j=0;j<Math.min(4,Math.floor(W/w));j++)sample(`tile_${i}_${j}`,r+i*h,c+j*w);
    for(let [dy,dx] of [[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[-1,1],[1,-1],[1,1]])sample(`neighbor_${dy}_${dx}`,r+dy,c+dx);
    let tiles=samples.filter(([k])=>k.startsWith("tile_"));
    for(let i=0;i<tiles.length;i++)for(let j=i+1;j<tiles.length;j++)put(`eq_${tiles[i][0]}_${tiles[j][0]}`,tiles[i][1]===tiles[j][1]);
    let row=g[r]||[],col=g.map(a=>a[c]).filter(v=>v!==undefined);
    for(let [k,arr] of [["row",row],["col",col]]){
      put(k+"_nonbg",arr.filter(x=>x!==bg).length);put(k+"_colors",new Set(arr).size);put(k+"_has",arr.includes(p));put(k+"_mode_role",role(rank(arr)[0]??-1));
      put(k+"_allbg",arr.length>0&&arr.every(x=>x===bg));
    }
    // Relational region defined by output coordinates, not a fixed shape template.
    let region=[];for(let y=Math.floor(r*H/h);y<Math.floor((r+1)*H/h);y++)for(let x=Math.floor(c*W/w);x<Math.floor((c+1)*W/w);x++)region.push(g[y][x]);
    let rp=rank(region);for(let j=0;j<4;j++){put(`reg_rank_${j}`,rp[j]??-1);put(`reg_role_${j}`,role(rp[j]??-1));}
    put("region_colors",rp.length);put("region_nonbg",region.filter(x=>x!==bg).length);
    for(let [k,co] of Object.entries(views)){
      let obj=co.find(o=>o.pts.some(([y,x])=>y===r&&x===c));
      put(k+"_inside",!!obj);put(k+"_objarea",obj?.area??0);put(k+"_objh",obj?.h??0);put(k+"_objw",obj?.w??0);
      let indexed=co[r*w+c];
      put(k+"_idx_role",role(indexed?.colors[0]??-1));put(k+"_idx_area",indexed?.area??0);
    }
    return f;
  }
  // Output labels may be literal colors or roles relative to the input palette.
  const encode=(d,v,label)=>label==="literal"?"L"+v:d.pal.includes(v)?"R"+d.pal.indexOf(v):"L"+v;
  const decode=(d,v)=>v?.[0]==="R"?d.pal[Number(v.slice(1))]:v?.[0]==="L"?Number(v.slice(1)):undefined;
  function rows(d,lab){
    let [h,w]=shape(d.y), out=[];
    for(let r=0;r<h;r++)for(let c=0;c<w;c++){
      let f=featureRow(d.x,r,c,h,w,mode);meter.feature_rows++;meter.feature_values+=Object.keys(f).length;
      out.push({f,y:encode(d.x,d.y[r][c],lab)});
    }return out;
  }
  function majority(rows){return [...count(rows.map(r=>r.y))].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))[0]?.[0];}
  function entropy(rows){let v=0,n=rows.length;for(let c of count(rows.map(r=>r.y)).values()){let p=c/n;v-=p*Math.log2(p);}return v;}
  function fit(rows,depth=3){
    const maj=majority(rows);if(!rows.length||depth===0||rows.every(r=>r.y===maj))return {leaf:maj,n:1};
    let best=null, base=entropy(rows),keys=Object.keys(rows[0].f).filter(k=>rows.every(r=>k in r.f));
    for(let k of keys){
      const groups=new Map();for(let r of rows){let val=r.f[k];if(!groups.has(val))groups.set(val,[]);groups.get(val).push(r);}
      meter.split_checks++;if(groups.size<2||groups.size>16)continue;
      let loss=0;for(let a of groups.values())loss+=a.length/rows.length*entropy(a);
      const gain=base-loss, penalty=0.001*(groups.size-1);const score=gain-penalty;
      if(gain>1e-10&&(!best||score>best.score+1e-12))best={k,groups,score};
    }
    if(!best)return {leaf:maj,n:1};
    const branches={};let n=1;for(let [v,r] of best.groups){let sub=fit(r,depth-1);branches[v]=sub;n+=sub.n;}
    return {key:best.k,branches,fallback:maj,n};
  }
  function evalTree(t,f){while(t.key){t=t.branches[f[t.key]]??{leaf:t.fallback};}return t.leaf;}
  function predicts(d,h,w,tree,lab){
    let g=[];for(let r=0;r<h;r++){let line=[];for(let c=0;c<w;c++){let v=decode(d,evalTree(tree,featureRow(d,r,c,h,w,mode)));if(v===undefined||v<0||v>9)return null;line.push(v);}g.push(line);}return g;
  }
  let candidates=[];
  // Shape and rule estimation separated; train-only fit and leave-one-demonstration-out ranking.
  for(let lab of ["literal","palette"]){
    let groups=train.map(d=>rows(d,lab)),all=groups.flat();
    for(let dep of [1,2,3]){
      meter.models++;let tree=fit(all,dep);
      if(!all.every(o=>evalTree(tree,o.f)===o.y))continue;
      meter.exact_models++;
      let loo=0,cellCorrect=0,cellTotal=0;
      for(let i=0;i<groups.length;i++){
        let l=fit(groups.filter((_,j)=>j!==i).flat(),dep);meter.loo_fits++;
        let correct=groups[i].filter(o=>evalTree(l,o.f)===o.y).length;
        loo+=+(correct===groups[i].length);cellCorrect+=correct;cellTotal+=groups[i].length;
      }
      for(let s of sr){
        let outputs=tests.map((d,i)=>predicts(d,...s.dims[i],tree,lab));
        if(outputs.some(x=>x===null))continue;
        candidates.push({lab,dep,tree,shape:[s.a.name,s.b.name],shapeCost:s.cost,loo,cellCorrect,cellTotal,outputs});
      }
    }
  }
  candidates.sort((a,b)=>b.loo-a.loo||b.cellCorrect/b.cellTotal-a.cellCorrect/a.cellTotal||a.tree.n-b.tree.n||a.shapeCost-b.shapeCost||a.dep-b.dep||a.lab.localeCompare(b.lab));
  const chosen=candidates[0]??null;
  return {mode,chosen,candidate_count:candidates.length,meter,wall_ms:Date.now()-now};
}
if(typeof module!=='undefined')module.exports={compileAndPredict};
