// Second synthetic curriculum: no original target examples. Graph paths with rotated output orientations,
// reverse traversal or triple repetition, never forward single-copy column target as a named training rule.
function extraCurriculum(){
 let state=0x917c35b1;function rand(n){state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)%n;}
 const out=[];
 for(let ep=0;ep<48;ep++){
  let mode=ep%4,examples=[];
  for(let j=0;j<4;j++){
   let H=9+rand(5),W=9+rand(5),L=6+rand(8),p=null;
   for(let attempt=0;attempt<500;attempt++){
    let a=[[rand(H),rand(W)]],used=new Set([a[0].join(",")]);
    while(a.length<L){let [r,c]=a.at(-1),opts=[];
     for(let [dr,dc] of [[1,0],[-1,0],[0,1],[0,-1]]){let y=r+dr,x=c+dc;if(y<0||x<0||y>=H||x>=W||used.has(y+","+x))continue;
      if(a.slice(0,-1).some(q=>Math.abs(q[0]-y)+Math.abs(q[1]-x)===1))continue;opts.push([y,x]);}
     if(!opts.length)break;let q=opts[rand(opts.length)];a.push(q);used.add(q.join(","));
    }
    if(a.length===L){p=a;break;}
   }
   if(!p)throw Error("path generation failed");
   let g=Array.from({length:H},()=>Array(W).fill(0));for(let [r,c] of p)g[r][c]=1+rand(5);
   let axis=mode%2,reverse=mode<2,repeat=reverse?1:3;
   const compare=(a,b)=>a[axis]-b[axis]||a[0]-b[0]||a[1]-b[1];
   if((compare(p[0],p.at(-1))>0)!==reverse)p.reverse();
   let y=p.map(([r,c])=>g[r][c]);y=Array.from({length:repeat},()=>y).flat();
   // Reverse examples use row rendering; repeated examples may use either rendering.
   let output=reverse||j%2===0?[y]:y.map(v=>[v]);
   // Keep output layout consistent across one episode; first and later use ep parity instead.
   output=ep%2===0?[y]:y.map(v=>[v]);
   examples.push({input:g,output});
  }
  out.push(examples);
 }
 return out;
}
if(typeof module!=="undefined")module.exports={extraCurriculum};
