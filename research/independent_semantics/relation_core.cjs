// Typed, task-agnostic relational interpreter. No task names, expected-result types from TARGET,
// external reference code, or per-task dispatch. A new substrate, not a patch to PR874.
// Strings are grapheme sequences, lists preserve arbitrary nested values. No eval.
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const num=x=>Number.isSafeInteger(x);
const graphemes=s=>Array.from(new Intl.Segmenter("und",{granularity:"grapheme"}).segment(s),x=>x.segment);
function type(x){if(typeof x==="string")return "text";if(typeof x==="boolean")return "bool";if(num(x))return "int";if(Array.isArray(x))return "list";return "unsupported";}
function encode(x){return typeof x==="string"?graphemes(x):x;}
function decode(x,t){if(x===null||x===undefined)return null;if(t==="text")return Array.isArray(x)&&x.every(v=>typeof v==="string")?x.join(""):null;if(t==="bool")return typeof x==="boolean"?x:null;if(t==="int")return num(x)?x:null;if(t==="list")return Array.isArray(x)?x:null;return null;}
const signature=x=>Array.isArray(x)?"L":"V";
const cmp=(a,b)=>typeof a===typeof b&&(typeof a==="number"||typeof a==="string")?(a<b?-1:a>b?1:0):null;
const catalog=[
 ["len","L","V"],["lenR","R","V"],["rev","L","L"],["sort","L","L"],["unique","L","L"],["first","L","V"],["sum","L","V"],["lower","L","L"],["letters","L","L"],["enum","L","R"],
 ["col0","R","L"],["col1","R","L"],["whereEq","R","R"],["whereNe","R","R"],["not","V","V"],
 ["cat","LL","L"],["take","LV","L"],["drop","LV","L"],["zip","LL","R"],["whereKey","RV","R"],
 ["eqL","LL","V"],["eqV","VV","V"],["lt","VV","V"],["add","VV","V"],["sub","VV","V"],["mul","VV","V"],["mod","VV","V"],
];
function op(k,a){
 let [x,y]=a;
 switch(k){
 case "len":case "lenR":return x.length;
 case "rev":return x.slice().reverse();
 case "sort":{if(x.some(v=>cmp(v,v)===null)||x.some(v=>cmp(v,x[0])===null))return null;return x.slice().sort(cmp);}
 case "unique":return [...new Map(x.map(v=>[JSON.stringify(v),v])).values()];
 case "first":return x.length&&signature(x[0])==="V"?x[0]:null;
 case "sum":{if(!x.every(num))return null;let s=x.reduce((s,v)=>s+v,0);return num(s)?s:null;}
 case "lower":return x.every(v=>typeof v==="string")?x.map(v=>v.toLowerCase()):null;
 case "letters":return x.every(v=>typeof v==="string")?x.filter(v=>/\p{L}/u.test(v)):null;
 case "enum":return x.map((v,i)=>[v,i]);
 case "zip":return x.length===y.length?x.map((v,i)=>[v,y[i]]):null;
 case "whereEq":return x.filter(p=>eq(p[0],p[1]));
 case "whereNe":return x.filter(p=>!eq(p[0],p[1]));
 case "whereKey":return x.filter(p=>eq(p[0],y));
 case "col0":return x.map(p=>p[0]);
 case "col1":return x.map(p=>p[1]);
 case "not":return typeof x==="boolean"?!x:null;
 case "cat":return x.length+y.length<=256?x.concat(y):null;
 case "take":return num(y)&&y>=0?x.slice(0,y):null;
 case "drop":return num(y)&&y>=0?x.slice(y):null;
 case "eqV":case "eqL":return eq(x,y);
 case "lt":{let c=cmp(x,y);return c===null?null:c<0;}
 case "add":case "sub":case "mul":case "mod":{if(!num(x)||!num(y)||k==="mod"&&y===0)return null;let v=k==="add"?x+y:k==="sub"?x-y:k==="mul"?x*y:((x%y)+y)%y;return num(v)?v:null;}
 default:return null;
 }
}
function evalAst(ast,args,lib){if(ast[0]==="a")return args[ast[1]];if(ast[0]==="k")return ast[1];let v=ast.slice(1).map(x=>evalAst(x,args,lib));if(v.some(x=>x===null||x===undefined))return null;let m=lib.find(m=>m.id===ast[0]);return m?evalAst(m.ast,v,lib):op(ast[0],v);}
function count(ast,lib){if(ast[0]==="a"||ast[0]==="k")return 1;let m=lib.find(x=>x.id===ast[0]);return (m?m.expanded-m.ins.length:1)+ast.slice(1).reduce((s,e)=>s+count(e,lib),0);}
function argUses(e,n){let a=Array(n).fill(0);function walk(x){if(x[0]==="a"){a[x[1]]++;return;}if(x[0]!=="k")x.slice(1).forEach(walk);}walk(e);return a;}
function synth(pairs,lib=[],mode="macro",cap=7,limit=60000){
 let start=Date.now(),meter={generated:0,evaluated:0,duplicates:0,invalid:0,admitted:0},seen={L:new Set(),V:new Set(),R:new Set()},bins=Array.from({length:cap+1},()=>({L:[],V:[],R:[]})),found=null,stopped=false;
 let outType=signature(pairs[0].y);let ops=catalog.map(([id,ins,out])=>({id,ins:[...ins],out,cost:1})).concat(lib.map(m=>({...m,cost:mode==="inline"?m.expanded-m.ins.length:1})));
 function insert(e,t,c,vals){if(stopped)return;meter.generated++;if(meter.evaluated>=limit){stopped=true;return;}meter.evaluated++;
 if(vals.some(v=>v===null||v===undefined)){meter.invalid++;return;}if(t==="V"&&vals.some(Array.isArray)||t!=="V"&&vals.some(v=>!Array.isArray(v)||v.length>256)){meter.invalid++;return;}
 let key=JSON.stringify(vals);if(seen[t].has(key)){meter.duplicates++;return;}seen[t].add(key);bins[c][t].push({e,vals});meter.admitted++;
 if(t===outType&&vals.every((v,i)=>eq(v,pairs[i].y))){found={ast:e,cost:c,expanded:count(e,lib)};stopped=true;}}
 function tuple(ins,budget,cb,i=0,a=[]){if(stopped)return;if(i===ins.length){if(budget===0)cb(a);return;}for(let c=1;c<=budget-ins.length+i+1&&!stopped;c++)for(let z of bins[c]?.[ins[i]]??[]){tuple(ins,budget-c,cb,i+1,[...a,z]);if(stopped)break;}}
 for(let c=1;c<=cap&&!stopped;c++){
 if(c===1){for(let i=0;i<pairs[0].x.length;i++)insert(["a",i],signature(pairs[0].x[i]),c,pairs.map(p=>p.x[i]));for(let v of [0,1,2,3,4,5,-1,true,false])insert(["k",v],"V",c,pairs.map(()=>v));continue;}
 for(let o of ops){if(stopped)break;let m=lib.find(m=>m.id===o.id);tuple(o.ins,c-o.cost,a=>{let vals=pairs.map((p,i)=>{let v=a.map(z=>z.vals[i]);return m?evalAst(m.ast,v,lib):op(o.id,v);});insert([o.id,...a.map(z=>z.e)],o.out,c,vals);});}
 }
 return {program:found,meter,wall_ms:Date.now()-start,stop:found?"SOURCE_FIT":stopped?"BUDGET":"EXHAUSTED"};
}
// Independent synthetic source observations. The oracle defines outputs only, never gives ASTs.
function episodes(){let seed=313711;function rand(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;}function seq(n=1+rand(9)){return Array.from({length:n},()=>rand(11)-5);}
 const laws=[
 {id:"e0",draw:()=>{let a=seq(),b=seq(a.length);return {x:[a,b],y:a.filter((v,i)=>v!==b[i]).length};}},
 {id:"e1",draw:()=>{let a=seq(4+rand(6)),v=a[rand(a.length)];return {x:[a,v],y:a.findIndex(x=>x===v)};}},
 {id:"e2",draw:()=>{let a=seq(),n=rand(a.length+2);return {x:[a,n],y:a.slice().sort((a,b)=>b-a).slice(0,n)};}},
 {id:"e3",draw:()=>{let a=seq();return {x:[a],y:new Set(a).size===a.length};}},
 {id:"e4",draw:()=>{let a=seq(),b=seq();return {x:[a,b],y:a.concat(b).slice().reverse()};}}
 ];
 return laws.map(l=>({id:l.id,fit:Array.from({length:24},l.draw),select:Array.from({length:48},l.draw),check:Array.from({length:96},l.draw)}));}
function train(es){let lib=[],records=[];for(let e of es){let q=synth(e.fit,lib,"macro",8,100000),p=q.program,select=p?e.select.filter(t=>eq(evalAst(p.ast,t.x,lib),t.y)).length:0,linear=p&&argUses(p.ast,e.fit[0].x.length).every(v=>v===1);let id=null,check=0;if(p&&linear&&select===e.select.length){id="m"+lib.length;let m={id,ast:p.ast,ins:e.fit[0].x.map(signature),out:signature(e.fit[0].y),expanded:p.expanded};lib.push(m);check=e.check.filter(t=>eq(evalAst(m.ast,t.x,lib),t.y)).length;}records.push({episode:e.id,id,program:p,select,totalSelect:e.select.length,check,totalCheck:e.check.length,linear,meter:q.meter,wall_ms:q.wall_ms});}return {lib,records};}
