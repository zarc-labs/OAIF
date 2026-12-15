// Review-only portable semantic type admission. No wire or product ABI.
export function compilePortableTypes(model) {
  const fail = () => { throw new TypeError("invalid review type model"); };
  const require = x => { if (!x) fail(); };
  const object = x => x !== null && typeof x === "object" && !Array.isArray(x) &&
    (Object.getPrototypeOf(x) === Object.prototype || Object.getPrototypeOf(x) === null);
  const own = (x,k) => Object.prototype.hasOwnProperty.call(x,k);
  const keys = (x, required, optional=[]) => object(x) &&
    required.every(k=>own(x,k)) && Object.keys(x).every(k=>required.includes(k)||optional.includes(k));
  const token = x => typeof x === "string" && /^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(x) &&
    !/[\r\n]/.test(x) && !["constructor","prototype","__proto__"].includes(x);
  const decimal = x => typeof x === "string" && x.length <= 80 &&
    /^(?:0|-?[1-9][0-9]*)$/.test(x) && !/[\r\n]/.test(x);
  const bounded = (x,min,max) => Number.isSafeInteger(x) && x>=min && x<=max;
  const unique = a => new Set(a).size===a.length;
  const gcd = (a,b) => { a=a<0n?-a:a; while(b){[a,b]=[b,a%b];} return a; };
  require(keys(model,["format","status","normative_admission","types"]) &&
    model.format==="oaif.portable-types-review/1" && model.status==="REVIEW_ONLY" &&
    model.normative_admission===false && Array.isArray(model.types) &&
    model.types.length>=1 && model.types.length<=32);
  const types=new Map();
  for(const d of model.types){
    require(object(d)&&token(d.id)&&!types.has(d.id));
    const base=["id","kind"];
    switch(d.kind){
      case "boolean": require(keys(d,base)); break;
      case "integer":
        require(keys(d,[...base,"min","max"])&&decimal(d.min)&&decimal(d.max)&&BigInt(d.min)<=BigInt(d.max));break;
      case "rational":
        require(keys(d,[...base,"max_numerator_magnitude","max_denominator"])&&
          decimal(d.max_numerator_magnitude)&&decimal(d.max_denominator)&&
          BigInt(d.max_numerator_magnitude)>=0n&&BigInt(d.max_denominator)>0n);break;
      case "identifier": require(keys(d,[...base,"max_length"])&&bounded(d.max_length,1,64));break;
      case "enum": require(keys(d,[...base,"members"])&&Array.isArray(d.members)&&
        d.members.length>=1&&d.members.length<=32&&d.members.every(token)&&unique(d.members));break;
      case "record":
        require(keys(d,[...base,"fields"])&&Array.isArray(d.fields)&&d.fields.length<=32&&
          d.fields.every(f=>keys(f,["name","type","required"])&&token(f.name)&&token(f.type)&&
            typeof f.required==="boolean")&&unique(d.fields.map(f=>f.name)));break;
      case "sequence": require(keys(d,[...base,"item","max_items"])&&token(d.item)&&bounded(d.max_items,0,64));break;
      case "union":
        require(keys(d,[...base,"variants"])&&Array.isArray(d.variants)&&d.variants.length>=1&&
          d.variants.length<=32&&d.variants.every(v=>keys(v,["tag"],["type"])&&token(v.tag)&&
            (!own(v,"type")||token(v.type)))&&unique(d.variants.map(v=>v.tag)));break;
      default: fail();
    }
    // Own the compiled definitions; later caller mutations cannot change admission.
    types.set(d.id,JSON.parse(JSON.stringify(d)));
  }
  const visiting=new Set(), heights=new Map();
  function height(id){
    require(types.has(id)&&!visiting.has(id));
    if(heights.has(id))return heights.get(id);
    visiting.add(id);
    const d=types.get(id);
    const deps=d.kind==="record"?d.fields.map(f=>f.type):d.kind==="sequence"?[d.item]:
      d.kind==="union"?d.variants.filter(v=>own(v,"type")).map(v=>v.type):[];
    const h=1+Math.max(0,...deps.map(height));
    require(h<=16);visiting.delete(id);heights.set(id,h);return h;
  }
  for(const id of types.keys())height(id);
  function admit(id,value){
    let budget=4096;
    function check(id,v){
      if(--budget<0||!types.has(id))return false;
      const d=types.get(id);
      switch(d.kind){
        case "boolean":return typeof v==="boolean";
        case "integer":return decimal(v)&&BigInt(v)>=BigInt(d.min)&&BigInt(v)<=BigInt(d.max);
        case "rational":{
          if(!keys(v,["numerator","denominator"])||!decimal(v.numerator)||!decimal(v.denominator))return false;
          const n=BigInt(v.numerator),q=BigInt(v.denominator),a=n<0n?-n:n;
          return q>0n&&q<=BigInt(d.max_denominator)&&a<=BigInt(d.max_numerator_magnitude)&&gcd(a,q)===1n;
        }
        case "identifier":return token(v)&&v.length<=d.max_length;
        case "enum":return d.members.includes(v);
        case "record":return keys(v,d.fields.filter(f=>f.required).map(f=>f.name),
          d.fields.filter(f=>!f.required).map(f=>f.name))&&d.fields.every(f=>!own(v,f.name)||check(f.type,v[f.name]));
        case "sequence":return Array.isArray(v)&&v.length<=d.max_items&&
          Array.from({length:v.length},(_,i)=>own(v,i)&&check(d.item,v[i])).every(Boolean);
        case "union":{
          if(!object(v)||!own(v,"tag"))return false;
          const variant=d.variants.find(x=>x.tag===v.tag);
          if(!variant)return false;
          return own(variant,"type")?keys(v,["tag","value"])&&check(variant.type,v.value):keys(v,["tag"]);
        }
      }
      return false;
    }
    return check(id,value);
  }
  return Object.freeze({admit});
}
