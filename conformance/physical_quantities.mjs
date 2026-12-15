// Exact rational physical quantity review evaluator. No product ABI or wire authority.
export function compileQuantities(model) {
  const fail=()=>{throw new TypeError("invalid physical quantity model");};
  const require=ok=>{if(!ok)fail();};
  const obj=v=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&(Object.getPrototypeOf(v)===Object.prototype||Object.getPrototypeOf(v)===null);
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const keys=(o,req,opt=[])=>obj(o)&&req.every(k=>own(o,k))&&Object.keys(o).every(k=>req.includes(k)||opt.includes(k));
  const token=v=>typeof v==="string"&&/^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(v)&&!/\s/.test(v);
  const decimal=v=>typeof v==="string"&&v.length<=80&&/^(?:0|-?[1-9][0-9]*)$/.test(v)&&!/\s/.test(v);
  const abs=n=>n<0n?-n:n;
  const gcd=(a,b)=>{a=abs(a);while(b){[a,b]=[b,a%b];}return a;};
  const fraction=(n,d)=>{if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return [n/g,d/g];};
  const parse=v=>{
    if(!keys(v,["numerator","denominator"])||!decimal(v.numerator)||!decimal(v.denominator))return null;
    const n=BigInt(v.numerator),d=BigInt(v.denominator);
    return d>0n&&gcd(n,d)===1n?[n,d]:null;
  };
  const add=(a,b)=>fraction(a[0]*b[1]+b[0]*a[1],a[1]*b[1]);
  const sub=(a,b)=>add(a,[-b[0],b[1]]);
  const mul=(a,b)=>fraction(a[0]*b[0],a[1]*b[1]);
  const div=(a,b)=>fraction(a[0]*b[1],a[1]*b[0]);
  const cmp=(a,b)=>{const n=a[0]*b[1]-b[0]*a[1];return n<0n?-1:n>0n?1:0;};
  const zero=[0n,1n],one=[1n,1n];
  const dimensions=["length","mass","time","electric_current","temperature","amount","luminous_intensity"];
  require(keys(model,["format","status","normative_admission","dimension_order","quantities","units"])&&
    model.format==="oaif.physical-quantity-review/1"&&model.status==="REVIEW_ONLY"&&model.normative_admission===false&&
    Array.isArray(model.dimension_order)&&model.dimension_order.length===7&&model.dimension_order.every((x,i)=>x===dimensions[i])&&
    Array.isArray(model.quantities)&&model.quantities.length>=1&&model.quantities.length<=64&&
    Array.isArray(model.units)&&model.units.length>=1&&model.units.length<=256);
  const kinds=new Map(),units=new Map();
  for(const q of model.quantities){
    require(keys(q,["id","dimensions","affine","reference_unit"],["reference_min"])&&token(q.id)&&!kinds.has(q.id)&&
      Array.isArray(q.dimensions)&&q.dimensions.length===7&&q.dimensions.every(x=>Number.isSafeInteger(x)&&x>=-16&&x<=16)&&
      typeof q.affine==="boolean"&&token(q.reference_unit));
    const minimum=own(q,"reference_min")?parse(q.reference_min):null;
    require(!own(q,"reference_min")||minimum!==null);
    // Affine shifts are limited to absolute temperature in this review increment.
    require(!q.affine||(q.id==="absolute-temperature"&&q.dimensions.every((x,i)=>x===(i===4?1:0))&&minimum!==null&&cmp(minimum,zero)===0));
    kinds.set(q.id,{reference:q.reference_unit,affine:q.affine,minimum});
  }
  for(const u of model.units){
    require(keys(u,["id","quantity","scale","offset"])&&token(u.id)&&!units.has(u.id)&&kinds.has(u.quantity));
    const scale=parse(u.scale),offset=parse(u.offset),kind=kinds.get(u.quantity);
    require(scale!==null&&offset!==null&&cmp(scale,zero)>0&&(kind.affine||cmp(offset,zero)===0));
    units.set(u.id,{quantity:u.quantity,scale,offset});
  }
  for(const [id,q] of kinds){
    const u=units.get(q.reference);
    require(u&&u.quantity===id&&cmp(u.scale,one)===0&&cmp(u.offset,zero)===0);
  }
  function convert(request){
    const invalid=()=>({status:"INVALID"});
    if(!keys(request,["source","target","availability","output"],["value"])||
      !token(request.source)||!token(request.target)||
      !["available","unavailable"].includes(request.availability))return invalid();
    const out=request.output;
    let min,max;
    if(keys(out,["kind"])&&out.kind==="rational"){}
    else if(keys(out,["kind","min","max","rounding"])&&out.kind==="integer"&&decimal(out.min)&&decimal(out.max)&&
      ["exact","nearest-ties-away"].includes(out.rounding)){
      min=BigInt(out.min);max=BigInt(out.max);if(min>max)return invalid();
    }else return invalid();
    const value=request.availability==="available"?parse(request.value):null;
    if(request.availability==="available"?!value:own(request,"value"))return invalid();
    const a=units.get(request.source),b=units.get(request.target);
    if(!a||!b)return {status:"UNKNOWN_UNIT"};
    if(a.quantity!==b.quantity)return {status:"INCOMPATIBLE"};
    if(request.availability==="unavailable")return {status:"UNAVAILABLE"};
    const reference=add(mul(value,a.scale),a.offset);
    const kind=kinds.get(a.quantity);
    if(kind.minimum&&cmp(reference,kind.minimum)<0)return {status:"DOMAIN"};
    const result=div(sub(reference,b.offset),b.scale);
    if(out.kind==="rational"){
      const numerator=String(result[0]),denominator=String(result[1]);
      return decimal(numerator)&&decimal(denominator)?{status:"OK",value:{numerator,denominator}}:{status:"OVERFLOW"};
    }
    const [n,d]=result;
    if(out.rounding==="exact"&&n%d!==0n)return {status:"INEXACT"};
    let rounded=abs(n)/d;
    if(out.rounding==="nearest-ties-away"&&(abs(n)%d)*2n>=d)rounded++;
    if(n<0n)rounded=-rounded;
    return rounded<min||rounded>max?{status:"OVERFLOW"}:{status:"OK",value:String(rounded)};
  }
  return Object.freeze({convert});
}
