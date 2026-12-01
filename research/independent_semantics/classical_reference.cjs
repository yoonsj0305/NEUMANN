// Retrospective full-spec classical comparator, NOT part of NEUMANN.
// Explicit problem dispatch here is intentionally confined to the reference arm.
// Never execute canonical input strings as source code.
function same(a,b){if(a===b)return true;if(!a||!b||typeof a!=="object"||typeof b!=="object"||Array.isArray(a)!==Array.isArray(b))return false;let ka=Object.keys(a).sort(),kb=Object.keys(b).sort();return ka.length===kb.length&&ka.every((k,i)=>k===kb[i]&&same(a[k],b[k]));}
function graphemes(s){return Array.from(new Intl.Segmenter("und",{granularity:"grapheme"}).segment(s),x=>x.segment);}
function calc(task,property,i){switch(task){
case "hamming":return [...i.strand1].filter((v,j)=>v!==[...i.strand2][j]).length;
case "rna-transcription":return [...i.dna].map(v=>({G:"C",C:"G",T:"A",A:"U"})[v]).join("");
case "reverse-string":return graphemes(i.value).reverse().join("");
case "isogram":{let a=[...i.phrase.toLowerCase()].filter(c=>/\p{L}/u.test(c));return a.length===new Set(a).size;}
case "list-ops":{
if(property==="append")return i.list1.concat(i.list2);
if(property==="reverse")return i.list.slice().reverse();
if(property==="foldl"||property==="foldr"){
let m=i.function.match(/^\((\w+),\s*(\w+)\)\s*->\s*(\w+)\s*([+*/])\s*(\w+)$/);
if(!m)return null;
let [_,v1,v2,l,op,r]=m;
function apply(a,b){let e={[v1]:a,[v2]:b},x=e[l],y=e[r];return op==="+"?x+y:op==="*"?x*y:Math.trunc(x/y);}
return property==="foldl"?i.list.reduce((a,x)=>apply(a,x),i.initial):i.list.reduceRight((a,x)=>apply(x,a),i.initial);
}return null;}
case "high-scores":return i.scores.slice().sort((a,b)=>b-a).slice(0,3);
case "binary-search":{let a=i.array,l=0,h=a.length-1;while(l<=h){let m=(l+h)>>1;if(a[m]===i.value)return m;if(a[m]<i.value)l=m+1;else h=m-1;}return null;}
case "sublist":{let a=i.listOne,b=i.listTwo;function sub(x,y){for(let j=0;j<=y.length-x.length;j++)if(same(x,y.slice(j,j+x.length)))return true;return false;}return same(a,b)?"equal":sub(a,b)?"sublist":sub(b,a)?"superlist":"unequal";}
case "anagram":{let s=i.subject.toLowerCase(),key=v=>[...v.toLowerCase()].sort().join("");return i.candidates.filter(v=>v.toLowerCase()!==s&&key(v)===key(s));}
case "pangram":return new Set((i.sentence.toLowerCase().match(/[a-z]/g)||[])).size===26;
case "acronym":return (i.phrase.match(/\p{L}+(?:['’]\p{L}+)*/gu)||[]).map(s=>[...s][0].toUpperCase()).join("");
case "word-count":{let o=Object.create(null);for(let s of i.sentence.toLowerCase().match(/[\p{L}\p{N}]+(?:'[\p{L}\p{N}]+)*/gu)||[])o[s]=(o[s]||0)+1;return o;}
case "triangle":{let a=i.sides.slice().sort((a,b)=>a-b);if(a[0]<=0||a[0]+a[1]<=a[2])return false;let n=new Set(a).size;return property==="equilateral"?n===1:property==="isosceles"?n<=2:n===3;}
case "collatz-conjecture":{let n=BigInt(i.number),s=0;if(n<1n)return null;while(n!==1n&&s<1000000){n=n%2n===0n?n/2n:3n*n+1n;s++;}return n===1n?s:null;}
case "grains":return property==="square"?Number(1n<<BigInt(i.square-1)):null;
default:return null;
}}
function referenceGroups(task,doc){let all=[];function walk(x){if(x.cases)x.cases.forEach(walk);else if(x.input&&Object.hasOwn(x,"expected"))all.push(x);}walk(doc);let groups=new Map();for(let c of all){if(c.expected&&typeof c.expected==="object"&&!Array.isArray(c.expected)&&Object.hasOwn(c.expected,"error"))continue;let k=c.property+"|"+Object.keys(c.input).sort().join(",");if(!groups.has(k))groups.set(k,[]);groups.get(k).push(c);}
return [...groups].filter(([k,v])=>v.length>=4).map(([id,v])=>{let t=v.slice(Math.ceil(v.length/2)),out=t.map(c=>{try{return calc(task,c.property,c.input);}catch{return null;}});return {id,total:t.length,correct:out.filter((x,j)=>same(x,t[j].expected)).length,outputs:out,caseIds:t.map(c=>c.uuid)};});}
