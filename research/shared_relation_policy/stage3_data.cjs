// Port of stage3/e_tasks.py benchmark raw generator laws, alternate deterministic RNG.
// Not a byte-identical replay of the official Python random stream. Solver sees only grid pairs.
const names=["modular_arithmetic","parity_check","even_pairs","cycle_navigation","modular_arithmetic_brackets","reverse_string","stack_manipulation","solve_equation","missing_duplicate_string","compute_sqrt","duplicate_string","odds_first","binary_addition","binary_multiplication","bucket_sort"];
function data(name,seed,lo,hi,N){
 let s=seed>>>0||1;function word(){s^=s<<13;s^=s>>>17;s^=s<<5;return s>>>0;}
 function rnd(n){return Math.floor((word()*2097152+(word()>>>11))/9007199254740992*n);}
 function range(a,b){return a+rnd(b-a+1);}
 const bits=(n,v=2)=>Array.from({length:n},()=>rnd(v));
 const mod=x=>((x%5)+5)%5;
 const binary=(n,len=0,little=true)=>{let a=n.toString(2).padStart(len,"0").split("").map(Number);return little?a.reverse():a;};
 function mab(n,mult){
  if(n===1){let v=rnd(5);return [String(v),v];}
  if(n===2){let v=rnd(5);return ["-"+v,mod(-v)];}
  if(n===3){let v=rnd(5);return ["("+v+")",v];}
  if(n===4){let v=rnd(5);return ["(-"+v+")",mod(-v)];}
  let l=range(1,n-4),[a,u]=mab(l,mult),[b,v]=mab(n-l-3,mult),op=rnd(mult?3:2);
  return ["("+a+["+", "-", "*"][op]+b+")",mod(op===0?u+v:op===1?u-v:u*v)];
 }
 function draw(n){
  let x,y;
  switch(name){
   case "modular_arithmetic": {
    let l=n%2?n:n-1;x=[rnd(5)];let sum=0,cur=x[0];for(let i=1;i<l;i+=2){let op=[5,7,6][rnd(3)],v=rnd(5);x.push(op,v);if(op===7)cur=mod(cur*v);else{sum=mod(sum+cur);cur=op===6?-v:v;}}y=[mod(sum+cur)];break;
   }
   case "parity_check":x=bits(n);y=[x.reduce((a,b)=>a+b,0)%2];break;
   case "even_pairs":x=bits(n);y=[x.slice(1).filter((v,i)=>v!==x[i]).length%2];break;
   case "cycle_navigation":x=bits(n,3);y=[mod(x.reduce((a,b)=>a+b-1,0))];break;
   case "modular_arithmetic_brackets": {let [a,v]=mab(n,true);x=[...a];y=[v];break;}
   case "reverse_string":x=bits(n);y=x.slice().reverse();break;
   case "stack_manipulation":{
    if(n===1){x=bits(1);y=x.slice();break;}
    let l=range(1,n-1),a=bits(l),acts=Array.from({length:n-l},()=>range(2,4));x=a.concat(acts);let q=a.slice();
    for(let t of acts){if(t===2)q.pop();else q.push(t-3);}y=q.reverse();break;
   }
   case "solve_equation":{
    if(n<3){x=Array(n).fill(0);y=[0];break;}
    let [a,v]=mab(n-2,false),i=rnd(a.length);while(!/[0-4]/.test(a[i]))i=(i+1)%a.length;
    y=[Number(a[i])];x=[...(a.slice(0,i)+"x"+a.slice(i+1)+"="+v)];break;
   }
   case "missing_duplicate_string":{
    if(n===1){x=[1];y=[1];break;}let a=bits(Math.floor(n/2));x=a.concat(a);let i=rnd(x.length);y=[x[i]];x[i]=2;if(n%2)x.push(3);break;
   }
   case "compute_sqrt":{let v=range(1,2**n-1);x=binary(v,n,false);y=binary(Math.floor(Math.sqrt(v)),Math.ceil(n/2),false);break;}
   case "duplicate_string":x=bits(n);y=x.concat(x);break;
   case "odds_first":x=bits(n);y=x.filter((_,i)=>i%2).concat(x.filter((_,i)=>!(i%2)));break;
   case "binary_addition":
   case "binary_multiplication":{
    let mul=name==="binary_multiplication";
    if(n<=2){let v=rnd(2**n-1);x=binary(v,n);y=mul?Array(n-1).fill(0):binary(v);break;}
    let l=range(1,n-2),m=n-1-l,a=range(1,2**l-1),b=range(1,2**m-1);
    x=binary(a,l).concat([2],binary(b,m));y=binary(mul?a*b:a+b);break;
   }
   case "bucket_sort":x=bits(n,5);y=x.slice().sort((a,b)=>a-b);break;
   default:throw Error("unknown benchmark generator");
  }
  // Stage3 encode_symbols normalizes away termination token and trailing padding.
  // Digits/commands retained in raw representation; strings vs integers are consistent per benchmark except original degenerate inputs.
  return {input:[x],output:[y],n};
 }
 return Array.from({length:N},()=>draw(range(lo,hi)));
}
if(typeof module!=="undefined")module.exports={names,data};
