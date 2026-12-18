import {readFileSync} from 'node:fs';
import {makeFloatingPoint} from './conformance/floating_point.mjs';
const model=JSON.parse(readFileSync('./idl/draft-floating-point-model-v1.json','utf8'));
const fx=JSON.parse(readFileSync('./test-vectors/draft-floating-point-model-v1.json','utf8'));
const e=makeFloatingPoint(model);
const out=[];
for(const v of fx.vectors) out.push([v.id, JSON.stringify(e[v.operation](...v.args))]);
// deterministic sweep: every binary16 pattern widened/narrowed, plus random binary64->binary32
for(let i=0;i<65536;i++){const b=i.toString(16).padStart(4,'0');
  out.push(['w'+b, JSON.stringify(e.convert('binary16',b,'binary64','exact'))]);
  out.push(['i'+b, JSON.stringify(e.inspect('binary16',b))]);}
let st=20261218>>>0; const next=()=>{st=(Math.imul(st,1664525)+1013904223)>>>0;return st;};
for(let i=0;i<1200;i++){const hi=next(),lo=next();
  const b=hi.toString(16).padStart(8,'0')+lo.toString(16).padStart(8,'0');
  out.push(['c'+b, JSON.stringify(e.convert('binary64',b,'binary32','nearest-even'))]);
  out.push(['a'+b, JSON.stringify(e.convert('binary64',b,'binary16','nearest-away'))]);
  out.push(['t'+b, JSON.stringify(e.toInteger('binary64',b,{min:'-9223372036854775808',max:'9223372036854775807',rounding:'toward-zero'}))]);}
for(let d=1;d<=120;d++){for(let n=0;n<40;n+=7){
  out.push(['r'+n+'_'+d, JSON.stringify(e.fromRational('binary32',{negative:n%2===1,numerator:String(n*7919),denominator:String(d)},'nearest-even'))]);
  out.push(['x'+n+'_'+d, JSON.stringify(e.fromRational('binary16',{negative:false,numerator:String(n*13+1),denominator:String(d)},'exact'))]);}}
console.log(JSON.stringify(out));
