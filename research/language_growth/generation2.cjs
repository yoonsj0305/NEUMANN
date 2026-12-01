// Independently seeded composition episodes; generator only. No candidate programs or labels supplied to core.
function generation2(){
 let rand=rng(23967453);
 const array=()=>Array.from({length:1+rand(12)},()=>rand(5)),sum=a=>a.reduce((s,x)=>s+x,0);
 function draw(kind,N,max){
  return Array.from({length:N},()=>{
   let a=rand(max),b=rand(max),c=rand(max);
   if(kind==="sum2")return {x:[digits(a,2),digits(b,2)],y:digits(a+b,2)};
   if(kind==="prod2")return {x:[digits(a,2),digits(b,2)],y:digits(a*b,2)};
   if(kind==="difference2"){b=rand(a+1);return {x:[digits(a,3),digits(b,3)],y:digits(a-b,3)};}
   if(kind==="bag_difference2"){let x=array(),z=array();return {x:[x,z],y:[sum(x)-sum(z)]};}
   if(kind==="sum3")return {x:[digits(a,2),digits(b,2),digits(c,2)],y:digits(a+b+c,2)};
   if(kind==="prod_plus")return {x:[digits(a,2),digits(b,2),digits(c,2)],y:digits(a*b+c,2)};
   if(kind==="difference3"){b=rand(a+1);c=rand(a-b+1);return {x:[digits(a,3),digits(b,3),digits(c,3)],y:digits(a-b-c,3)};}
   if(kind==="bag_difference3"){let x=array(),z=array(),w=array();return {x:[x,z,w],y:[sum(x)-sum(z)-sum(w)]};}
   throw Error("unknown");
  });
 }
 let source=["sum2","prod2","difference2","bag_difference2"].map(label=>({label,fit:draw(label,24,128),select:draw(label,80,512),check:draw(label,120,4096)}));
 let targets=["sum3","prod_plus","difference3","bag_difference3"].map(label=>({label,fit:draw(label,24,128),test:draw(label,120,4096)}));
 return {source,targets};
}
