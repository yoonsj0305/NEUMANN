// Synthetic source observations for learning callable representations, separate from benchmark targets.
function rng(seed){let s=seed>>>0||1;return n=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)%n;};}
function digits(n,b){let x=[];do{x.push(n%b);n=Math.floor(n/b);}while(n);return x;}
function curriculum(){
 let rand=rng(7193631);
 let episodes=[];
 for(let base of [2,3]){
  for(let dir of ["encode","decode"]){
   const draw=(n,max)=>Array.from({length:n},()=>{let k=rand(max),d=digits(k,base);if(dir==="encode"){if(rand(3)===0)d.push(0);return {x:d,y:k};}return {x:k,y:d};});
   episodes.push({label:base+":"+dir,fit:draw(36,base**7),select:draw(80,base**9),check:draw(120,base**14)});
  }
 }
 for(let kind of ["sum","product"]){
  const draw=(n,len)=>Array.from({length:n},()=>{let a=Array.from({length:1+rand(len)},()=>rand(4));return {x:a,y:a.reduce((s,v)=>kind==="sum"?s+v:s*v,kind==="sum"?0:1)};});
  episodes.push({label:kind,fit:draw(36,6),select:draw(80,9),check:draw(120,14)});
 }
 return episodes;
}
function transfer(){
 // Independent generation seed, new compositions, no target-specific dispatch in the core.
 // One non-arithmetic-domain output: combine two finite bags of counts, represented as ternary digit strings.
 // This is still numeric encoding semantics, not an unrelated-family Q6 claim.
 const rand=rng(1912177);
 const mk=(kind,N,max)=>Array.from({length:N},()=>{
  if(kind==="ternary_difference"){let a=rand(max),b=rand(a+1);return {x:[digits(a,3),digits(b,3)],y:digits(a-b,3)};}
  if(kind==="binary_product"){let a=rand(max),b=rand(max);return {x:[digits(a,2),digits(b,2)],y:digits(a*b,2)};}
  if(kind==="sum_difference"){let a=Array.from({length:1+rand(10)},()=>rand(5)),b=Array.from({length:1+rand(10)},()=>rand(5));return {x:[a,b],y:[a.reduce((s,v)=>s+v,0)-b.reduce((s,v)=>s+v,0)]};}
  throw Error("unknown generator");
 });
 return ["ternary_difference","binary_product","sum_difference"].map(kind=>({kind,source:mk(kind,24,64),test:mk(kind,120,4096)}));
}
if(typeof module!=="undefined")module.exports={curriculum,transfer};
