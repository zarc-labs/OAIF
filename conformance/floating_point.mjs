// Review-only bit-pattern semantics; no native ABI or production claims.
export function makeFloatingPoint(model){
  const formats=[{id:"binary16",exponent_bits:5,fraction_bits:10,bias:15},{id:"binary32",exponent_bits:8,fraction_bits:23,bias:127},{id:"binary64",exponent_bits:11,fraction_bits:52,bias:1023}];
  const modes=["exact","nearest-even","nearest-away","toward-zero","toward-positive","toward-negative"];
  const obj=o=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&(Object.getPrototypeOf(o)===Object.prototype||Object.getPrototypeOf(o)===null);
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const keys=(o,ks)=>obj(o)&&Object.keys(o).length===ks.length&&ks.every(k=>own(o,k));
  if(!keys(model,["format","status","normative_admission","formats","rounding_modes"])||
    model.format!=="oaif.floating-point-review/1"||model.status!=="REVIEW_ONLY"||model.normative_admission!==false||
    !Array.isArray(model.formats)||model.formats.length!==3||!model.formats.every((f,i)=>keys(f,Object.keys(formats[i]))&&Object.keys(formats[i]).every(k=>f[k]===formats[i][k]))||
    !Array.isArray(model.rounding_modes)||model.rounding_modes.length!==modes.length||!model.rounding_modes.every((m,i)=>m===modes[i]))
    throw new TypeError("invalid floating-point review model");
  const table=new Map(formats.map(f=>[f.id,f]));
  const invalid=()=>({status:"INVALID"});
  const decimal=(s,signed=false)=>typeof s==="string"&&s.length<=400&&!/\s/.test(s)&&(signed?/^(?:0|-?[1-9][0-9]*)$/:/^(?:0|[1-9][0-9]*)$/).test(s);
  const gcd=(a,b)=>{while(b){[a,b]=[b,a%b];}return a;};
  const normalize=(n,d)=>{const g=gcd(n,d);return [n/g,d/g];};
  const shift=(n,d,p)=>p>=0?[n<<BigInt(p),d]:[n,d<<BigInt(-p)];
  const width=f=>1+f.exponent_bits+f.fraction_bits;
  const pow2=n=>1n<<BigInt(n);
  const encodeBits=(f,negative,e,frac)=>((negative?pow2(width(f)-1):0n)|(BigInt(e)<<BigInt(f.fraction_bits))|frac).toString(16).padStart(width(f)/4,"0");
  function decoded(format,bits){
    const f=table.get(format);
    if(!f||typeof bits!=="string"||bits.length!==width(f)/4||!/^[0-9a-f]+$/.test(bits)||/\s/.test(bits))return null;
    const raw=BigInt("0x"+bits),negative=Boolean(raw&pow2(width(f)-1));
    const maxE=2**f.exponent_bits-1, e=Number((raw>>BigInt(f.fraction_bits))&BigInt(maxE));
    const frac=raw&(pow2(f.fraction_bits)-1n);
    if(e===maxE)return {negative,kind:frac===0n?"infinity":(frac&pow2(f.fraction_bits-1))?"quiet-nan":"signaling-nan",fraction:frac};
    if(e===0&&frac===0n)return {negative,kind:"zero",n:0n,d:1n};
    const [n,d]=normalize(...shift(e===0?frac:pow2(f.fraction_bits)+frac,1n,(e===0?1-f.bias:e-f.bias)-f.fraction_bits));
    return {negative,kind:e===0?"subnormal":"normal",n,d};
  }
  function inspect(format,bits){
    const v=decoded(format,bits);
    if(!v)return invalid();
    const base={status:"OK",kind:v.kind,negative:v.negative};
    return v.n!==undefined?{...base,numerator:String(v.n),denominator:String(v.d)}:
      v.kind==="infinity"?base:{...base,fraction:String(v.fraction)};
  }
  function round(n,d,negative,mode){
    let q=n/d;const r=n%d;
    if(r===0n)return {q,inexact:false};
    if(mode==="exact")return null;
    const up=mode==="toward-positive"?!negative:mode==="toward-negative"?negative:
      mode==="nearest-away"?2n*r>=d:mode==="nearest-even"?(2n*r>d||(2n*r===d&&q%2n===1n)):false;
    return {q:q+(up?1n:0n),inexact:true};
  }
  function quantize(f,negative,n,d,mode){
    if(n===0n)return {status:"OK",bits:encodeBits(f,negative,0,0n),inexact:false,underflow:false};
    const p=f.fraction_bits,emin=1-f.bias,emax=f.bias,hidden=pow2(p);
    const [maxN,maxD]=shift(2n*hidden-1n,1n,emax-p);
    // This review contract refuses out-of-domain magnitudes instead of emitting infinity or clamping.
    if(n*maxD>maxN*d)return {status:"OVERFLOW"};
    let e=n.toString(2).length-d.toString(2).length;
    const [en,ed]=shift(1n,1n,e);
    if(n*ed<en*d)e--;
    const normal=e>=emin,unitPower=(normal?e:emin)-p;
    const rounded=round(...shift(n,d,-unitPower),negative,mode);
    if(!rounded)return {status:"INEXACT"};
    let q=rounded.q,encodedE=0,frac;
    if(normal){
      if(q===2n*hidden){q=hidden;e++;}
      if(e>emax)return {status:"OVERFLOW"};
      encodedE=e+f.bias;frac=q-hidden;
    }else if(q===hidden){encodedE=1;frac=0n;}
    else frac=q;
    return {status:"OK",bits:encodeBits(f,negative,encodedE,frac),inexact:rounded.inexact,underflow:rounded.inexact&&encodedE===0};
  }
  function fromRational(format,value,mode){
    const f=table.get(format);
    if(!f||!modes.includes(mode)||!keys(value,["negative","numerator","denominator"])||typeof value.negative!=="boolean"||
      !decimal(value.numerator)||!decimal(value.denominator))return invalid();
    const n=BigInt(value.numerator),d=BigInt(value.denominator);
    if(d===0n||gcd(n,d)!==1n)return invalid();
    return quantize(f,value.negative,n,d,mode);
  }
  function convert(source,bits,target,mode){
    const v=decoded(source,bits),f=table.get(target);
    if(!v||!f||!modes.includes(mode))return invalid();
    if(v.n===undefined)return {status:"NONFINITE"};
    return quantize(f,v.negative,v.n,v.d,mode);
  }
  function toInteger(format,bits,output){
    const v=decoded(format,bits);
    if(!v||!keys(output,["min","max","rounding"])||!decimal(output.min,true)||!decimal(output.max,true)||!modes.includes(output.rounding))return invalid();
    const min=BigInt(output.min),max=BigInt(output.max);
    if(min>max)return invalid();
    if(v.n===undefined)return {status:"NONFINITE"};
    const r=round(v.n,v.d,v.negative,output.rounding);
    if(!r)return {status:"INEXACT"};
    const q=v.negative?-r.q:r.q;
    return q<min||q>max?{status:"OVERFLOW"}:{status:"OK",value:String(q),inexact:r.inexact};
  }
  return Object.freeze({inspect,fromRational,convert,toInteger});
}
