// Post-hoc source-only necessary condition for the unchanged typed AST interpreter.
// Numeric grids have no string atoms. With numeric/scalar literals only, no string runs are
// reachable. All nested array-valued elements are copied except pairs from enum/zip (length 2).
// Selecting/slicing/flattening a top-level list never re-embeds the new list as an element:
// wrap accepts scalar V only; every V-returning primitive has scalar output.
// Therefore every output row of length >2 must equal a nested input array.
// This applies to typed ASTs only, not span constants/row substitutions.
function rowWitness(task){
 return task.train.map((p,i)=>{
  let arrays=new Set();function visit(x){if(!Array.isArray(x))return;for(let z of x)if(Array.isArray(z)){arrays.add(JSON.stringify(z));visit(z);}}visit(p.input);
  let misses=p.output.map((row,j)=>({row,j})).filter(x=>Array.isArray(x.row)&&x.row.length>2&&!arrays.has(JSON.stringify(x.row)));
  return {source:i,inputShape:[p.input.length,p.input[0].length],outputShape:[p.output.length,p.output[0].length],novelLongRows:misses.length,example:misses[0]??null};
 });
}
