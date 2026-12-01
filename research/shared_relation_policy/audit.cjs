// Source-only necessary-condition witness for the existing ordered-multiset hypothesis class.
// Does not generate new answers or inspect evaluation labels.
function audit(pairs){
 const counts=a=>{let m=new Map();for(let v of a)m.set(v,(m.get(v)||0)+1);return m;};
 const sameCounts=(x,y,k)=>{let a=counts(x),b=counts(y);return a.size===b.size&&[...a].every(([v,n])=>b.get(v)===k*n);};
 let possible=null,rows=[];
 for(let [index,p] of pairs.entries()){
   const x=p.input.flat(),y=p.output.flat(),cnt=counts(x);
   const bg=[...cnt].sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:a[0]>b[0]?1:0))[0]?.[0];
   const views={all:x,fg:x.filter(v=>v!==bg)},layouts=[];
   let h=p.output.length,w=p.output[0]?.length??0;
   if(h===1)layouts.push("row");if(w===1)layouts.push("col");
   if(h===p.input.length&&w===p.input[0].length)layouts.push("shape");
   let conservation=[],compatible=[];
   for(let [kind,z] of Object.entries(views)){
     let k=y.length/z.length;
     if(z.length&&Number.isInteger(k)&&k>=1&&k<=4&&sameCounts(z,y,k)){
       conservation.push(kind+":"+k);
       for(let layout of layouts)compatible.push(kind+":"+k+":"+layout);
     }
   }
   possible=possible===null?compatible:possible.filter(k=>compatible.includes(k));
   rows.push({index,inputShape:[p.input.length,p.input[0].length],outputShape:[h,w],inputCount:x.length,outputCount:y.length,conservation,layouts,compatible});
 }
 let category=rows.some(r=>!r.conservation.length)?"multiplicity/value conservation contradicted":rows.some(r=>!r.layouts.length)?"output layout not expressible":!possible.length?"no shared view/multiplicity/layout across demonstrations":"necessary conditions satisfied";
 return {category,shared:possible,rows};
}
if(typeof module!=="undefined")module.exports={audit};
