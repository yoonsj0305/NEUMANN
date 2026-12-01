// Source-only curriculum. Heldout target rules are not included as named training tasks.
// Synthetic source episodes deliberately vary relation keys, lengths, alphabets and repetition.
function curriculum(){
 let seed=1732012;
 const rnd=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
 const episodes=[];
 for(let e=0;e<48;e++){
   let mode=e%8;
   let ep=[];
   for(let j=0;j<4;j++){
     let n=5+rnd(8),x=Array.from({length:n},()=>rnd(5)),a=x.map((v,i)=>({v,i}));
     const compare=(a,b)=>{
       if(mode===0)return b.i-a.i;
       if(mode===1)return b.v-a.v||a.i-b.i;
       if(mode===2)return a.i%3-b.i%3||a.i-b.i;
       if(mode===3)return b.i%4-a.i%4||b.i-a.i;
       if(mode===4)return b.v-a.v||b.i-a.i;
       if(mode===5)return a.i%4-b.i%4||b.v-a.v||a.i-b.i;
       if(mode===6)return b.i%3-a.i%3||a.v-b.v||a.i-b.i;
       return b.i-a.i;
     };
     a.sort(compare);
     let y=a.map(q=>q.v),repeat=mode===7?3:1;y=Array.from({length:repeat},()=>y).flat();
     ep.push({input:[x],output:[y]});
   }
   episodes.push(ep);
 }
 return episodes;
}
if(typeof module!=="undefined")module.exports={curriculum};
