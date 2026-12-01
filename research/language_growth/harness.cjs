// Only input/output formatting; no target semantics beyond original operator delimiter metadata.
function benchmark(gen,i){
 let name=gen.names[i],convert=p=>{
  let seq=p.input[0],args=[seq];
  if(name==="binary_addition"||name==="binary_multiplication"){let j=seq.indexOf(2);if(j<0)throw Error("operator missing in length>=8");args=[seq.slice(0,j),seq.slice(j+1)];}
  return {x:args,y:p.output[0]};
 };
 let source=gen.data(name,20261271+100*i,8,10,24).map(convert);
 let test=[0,1,2].flatMap(j=>gen.data(name,20261272+100*i+j,11+10*j,20+10*j,120).map(convert));
 return {name,source,test};
}
function predict(core,source,testInputs,lib,arm){
 let found=core.synth(source,arm==="empty"?[]:lib,arm,6,80000);
 let program=found.program;
 return {...found,expandedCost:program?core.expanded(program,lib):null,outputs:program?testInputs.map(x=>core.execute(program,x,lib)):null};
}
if(typeof module!=="undefined")module.exports={benchmark,predict};
