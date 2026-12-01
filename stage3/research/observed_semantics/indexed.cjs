// Standalone Node.js reproduction of the connector-executed diagnostic.
// Usage: node prefix_constraints.cjs PATH_TO_ADD2_MODULE_JSON PATH_TO_MUL1_JSON
const fs=require('node:fs');
function experiment(modules) {
  function decoder(m) {
    const table=new Map(m.table.keys.map((k,i)=>[JSON.stringify(k),m.table.out[i]]));
    return function(args) {
      if(args.length!==m.format.arity||args.some(x=>typeof x!=="string"||!x.length||x.length>200||!/^[01]+$/.test(x)))return null;
      let X=[...(m.format.bos?["<bos>"]:[]),...args[0],m.format.op,...args[1],"="], plen=X.length, max=2*plen+8;
      const G=[], P=m.routing.map(()=>[]), F=m.routing.map(()=>[]), h=m.routing.map(()=>0);
      let t0=-1,firstEnd=false;
      const sep=x=>["+","=","|","-","*","^"].includes(x), candSep=x=>["+","=","|","-","*","^"].includes(x);
      for(let t=0;t<X.length;t++){
        const tok=X[t], c=firstEnd?5:/^[0-9]$/.test(tok)?0:["+","-","*","^"].includes(tok)?1:tok==="="?2:tok==="|"?3:6;
        G[t]=(t?G[t-1]:0)+(sep(tok)?1:0);if(tok==="="||tok==="|")firstEnd=true;if(t0<0&&tok==="=")t0=t;
        for(let k=0;k<h.length;k++){
          let p=h[k],fail=0,mv=m.routing[k][c];
          if(mv===1)p=Math.min(p+1,t);else if(mv===2)p=Math.max(p-1,0);
          else if(mv===3){for(let j=p+1;j<=t;j++){if(candSep(X[j])){p=j;break;}}}
          else if(mv===4)p=0;else if(mv===5){for(let j=p;j<t;j++){if(X[j]===tok){p=j+1;break;}}}
          else if(mv===6)p=Math.min(p+2,t);else if(mv===7)p=Math.max(p-2,0);
          else if(mv===8||mv===9){let found=false;for(let j=p+(mv===8?1:-1);j>=0&&j<=t;j+=mv===8?1:-1){if(X[j]===tok&&G[j]===G[p]){p=j;found=true;break;}}fail=found?0:1;}
          h[k]=p;P[k][t]=p;F[k][t]=fail;
        }
        if(t>=plen-1){
          const key=m.comps.map(z=>{if(z==="x")return tok;let [k,l]=z.slice(1).split("_").map(Number),tt=t-l,p=P[k][tt];return tt>=0&&G[p]===G[P[k][t0]]&&!F[k][tt]?X[p]:"∅";});
          const y=table.get(JSON.stringify(key));if(y===undefined||t+1-plen>=max)return null;
          if(y==="<eos>"){let s=X.slice(plen).join("");if(m.rstrip)while(s.length>1&&s.endsWith(m.rstrip))s=s.slice(0,-1);return s;}
          X.push(y);
        }
      }
      return null;
    };
  }
  const dec=modules.map(decoder), rev=x=>[...x].reverse().join(""), val=x=>BigInt("0b"+rev(x)), bits=x=>rev(x.toString(2)), oracle=(a,b)=>bits(val(a)*val(b));
  let seed=72651; const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
  const shuffle=a=>{for(let i=a.length-1;i>0;i--){let j=Math.floor(rand()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
  // Reproduce stage3/e_tasks.py binary_multiplication's nondegenerate draw law.
  // Different RNG and sample counts; not the official EXT-1 split. No extra oracle.
  function draw(lo,hi){
    const n=lo+Math.floor(rand()*(hi-lo+1)), an=1+Math.floor(rand()*(n-2)), bn=n-1-an;
    function operand(k){
      // Uniform integer in [1, 2^k-1], rejection-sampled to support arbitrary widths.
      let a; do {a=Array.from({length:k},()=>rand()<.5?"0":"1").join("");}while(!a.includes("1"));
      return a;
    }
    const a=operand(an),b=operand(bn);
    return {a,b,y:oracle(a,b),bin:lo};
  }
  const sourceRaw=Array.from({length:7000},()=>draw(3,7));
  const train=shuffle([...new Map(sourceRaw.map(o=>[o.a+"|"+o.b,o])).values()]);
  const selection=Array.from({length:3000},()=>draw(8,10));
  const observed=new Map(train.map(o=>[o.a+"|"+o.b,o.y]));
  const leaves=["a","acc","e","0","1"],ops=["concat","m0","m1"];
  const small=[...leaves];for(let op of ops)for(let a of leaves)for(let b of leaves)small.push([op,a,b]);
  const size=e=>typeof e==="string"?1:1+size(e[1])+size(e[2]);
  const support=e=>typeof e==="string"?({a:1,acc:2,e:4}[e]||0):support(e[1])|support(e[2]);
  function makeExpressions(needs=null){
    const start=Date.now(),allowed=m=>needs===null||needs.some(n=>(m&n)===n);
    const masks=small.map(support), result=small.filter((_,i)=>allowed(masks[i]));
    let pair_visits=0,index_visits=0;
    const byMask=Array.from({length:8},(_,m)=>small.filter((_,j)=>{index_visits++;return allowed(m|masks[j]);}));
    for(let op of ops)for(let i=0;i<small.length;i++){
      const a=small[i];
      for(let b of (needs===null?small:byMask[masks[i]])){
        pair_visits++;
        if(Array.isArray(a)||Array.isArray(b))result.push([op,a,b]);
      }
    }
    result.sort((a,b)=>size(a)-size(b));
    return {result,materialized:result.length,pair_visits,index_visits,wall_ms:Date.now()-start};
  }
  const variants=[{dir:0,init:"0"},{dir:0,init:"1"},{dir:1,init:"0"},{dir:1,init:"1"}];
  const transitions=variants.map(v=>train.map(o=>{let e=v.dir?o.b[0]:o.b.at(-1),p=v.dir?o.b.slice(1):o.b.slice(0,-1);return {a:o.a,e,acc:p?observed.get(o.a+"|"+p):v.init,y:o.y};}).filter(o=>o.acc!==undefined));
  function engine(){
    const memo=[new Map(),new Map()],stats={nodes:0,primitive_calls:0,uncached_module_calls:0,missing_or_invalid_module_calls:0,candidates:0};
    function evalE(t,e){
      stats.nodes++;
      if(typeof t==="string")return e[t]??t;
      const a=evalE(t[1],e),b=evalE(t[2],e);
      if(a===null||b===null)return null;
      if(t[0]==="concat")return a.length+b.length<=200?a+b:null;
      const j=Number(t[0].slice(1)),key=a+"|"+b;stats.primitive_calls++;
      if(!memo[j].has(key)){stats.uncached_module_calls++;memo[j].set(key,dec[j]([a,b]));}
      const r=memo[j].get(key);if(r===null)stats.missing_or_invalid_module_calls++;return r;
    }
    function fold(t,v,o){let acc=v.init;for(let e of (v.dir?rev(o.b):o.b)){acc=evalE(t,{a:o.a,acc,e});if(acc===null)return null;}return acc;}
    return {stats,evalE,fold};
  }
  function search(constrained,adaptive=false,noModules=false,indexed=false){
    const E=engine();let chosen=null;const start=Date.now();
    const meta={rows:0,projected_signatures:0,mask_visits:0,iterated:0,skipped_variant:0,skipped_support:0,variants:[]};
    const fields=["a","acc","e"]; const orders=transitions.map(t=>t.slice()); const containsModule=t=>Array.isArray(t)&&(t[0]!=="concat"||containsModule(t[1])||containsModule(t[2])); let transitionChecks=0, selectionChecks=0, moves=0;
    if(constrained)for(let i=0;i<variants.length;i++){
      const exact=new Map(), projected=fields.map(()=>new Map());let impossible=false,need=0;
      for(let o of transitions[i]){
        meta.rows++;
        const full=JSON.stringify(fields.map(f=>o[f]));
        if(exact.has(full)&&exact.get(full)!==o.y)impossible=true;
        exact.set(full,o.y);
        for(let j=0;j<3;j++){
          const key=JSON.stringify(fields.filter((_,k)=>k!==j).map(f=>o[f]));
          meta.projected_signatures++;
          if(projected[j].has(key)&&projected[j].get(key)!==o.y)need|=1<<j;
          projected[j].set(key,o.y);
        }
      }
      meta.variants.push({i,...variants[i],impossible,required:fields.filter((_,j)=>need&(1<<j)),need});
    }
    const cache=new Map();
    function mask(t){if(cache.has(t))return cache.get(t);meta.mask_visits++;let m=typeof t==="string"?(fields.includes(t)?1<<fields.indexOf(t):0):mask(t[1])|mask(t[2]);cache.set(t,m);return m;}
    const gen=makeExpressions(indexed?meta.variants.filter(v=>!v.impossible).map(v=>v.need):null);
    outer:for(let expr of gen.result)for(let i=0;i<variants.length;i++){
      meta.iterated++;
      if(noModules&&containsModule(expr))continue;
      if(constrained){
        const v=meta.variants[i];
        if(v.impossible){meta.skipped_variant++;continue;}
        if((mask(expr)&v.need)!==v.need){meta.skipped_support++;continue;}
      }
      E.stats.candidates++;
      if(constrained){
        let rows=orders[i],failed=-1;
        for(let j=0;j<rows.length;j++){transitionChecks++;if(E.evalE(expr,rows[j])!==rows[j].y){failed=j;break;}}
        if(failed>=0){
          if(adaptive&&failed>0){let [witness]=rows.splice(failed,1);rows.unshift(witness);moves++;}
          continue;
        }
      }
      if(train.every(o=>E.fold(expr,variants[i],o)===o.y)){
        let correct=0;for(let o of selection){selectionChecks++;if(E.fold(expr,variants[i],o)===o.y)correct++;}
        if(correct/selection.length>=0.999){chosen={expr,...variants[i],size:size(expr),selection_correct:correct};break outer;}
      }
    }
    return {chosen,stats:E.stats,preprocess:meta,generation:{materialized:gen.materialized,pair_visits:gen.pair_visits,index_visits:gen.index_visits,wall_ms:gen.wall_ms},transitionChecks,selectionChecks,moves,wall_ms:Date.now()-start};
  }
  // Freeze both selections before generating holdout inputs.
  const constrained=search(true), indexed=search(true,false,false,true);
  const holdout=[];for(let [lo,hi] of [[11,20],[21,30],[31,40]])for(let i=0;i<120;i++)holdout.push(draw(lo,hi));
  for(let r of [constrained,indexed]){
    const E=engine();r.holdout={};for(let lo of [11,21,31]){
      let group=holdout.filter(o=>o.bin===lo),correct=0,missing=0;for(let o of group){let got=r.chosen?E.fold(r.chosen.expr,r.chosen,o):null;if(got===o.y)correct++;if(got===null)missing++;}
      r.holdout[lo]={correct,n:group.length,missing};
    }r.validation_stats=E.stats;
  }
  return {source_draws:sourceRaw.length,source_unique:train.length,selection_n:selection.length,transition_rows:transitions.map(x=>x.length),variant_count:variants.length,constrained,indexed,holdout_n:holdout.length};
}
const mods=process.argv.slice(2).map(p=>JSON.parse(fs.readFileSync(p,'utf8')));
console.log(JSON.stringify(experiment(mods),null,2));
