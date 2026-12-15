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
    ["oaif.portable-types-review/1","oaif.portable-types-review/2"].includes(model.format) && model.status==="REVIEW_ONLY" &&
    model.normative_admission===false && Array.isArray(model.types) &&
    model.types.length>=1 && model.types.length<=32);
  const extended=model.format==="oaif.portable-types-review/2";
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
      case "text":
        require(extended&&keys(d,[...base,"max_length"])&&bounded(d.max_length,0,4096));break;
      case "bytes":
        require(extended&&keys(d,[...base,"max_bytes"])&&bounded(d.max_bytes,0,4096));break;
      case "nullable":
        require(extended&&keys(d,[...base,"item"])&&token(d.item));break;
      case "array":
        require(extended&&keys(d,[...base,"item","length"])&&token(d.item)&&bounded(d.length,0,64));break;
      case "map":
        require(extended&&keys(d,[...base,"item","max_entries","max_key_length"])&&token(d.item)&&
          bounded(d.max_entries,0,64)&&bounded(d.max_key_length,1,64));break;
      case "bitfield": {
        require(extended&&keys(d,[...base,"width","fields"])&&bounded(d.width,1,64)&&
          Array.isArray(d.fields)&&d.fields.length<=32&&d.fields.every(f=>keys(f,["name","offset","width"])&&
          token(f.name)&&bounded(f.offset,0,d.width-1)&&bounded(f.width,1,d.width-f.offset))&&unique(d.fields.map(f=>f.name)));
        let used=0n;
        for(const f of d.fields){
          const mask=((1n<<BigInt(f.width))-1n)<<BigInt(f.offset);
          require((used&mask)===0n);used|=mask;
        }
        break;
      }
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
    const deps=d.kind==="record"?d.fields.map(f=>f.type):["sequence","array","map","nullable"].includes(d.kind)?[d.item]:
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
        case "text":return typeof v==="string"&&v.length<=d.max_length&&
          Array.from(v).every(c=>c.charCodeAt(0)>=32&&c.charCodeAt(0)<=126);
        case "bytes":return typeof v==="string"&&v.length<=2*d.max_bytes&&v.length%2===0&&
          !/[^0-9a-f]/.test(v);
        case "nullable":return v===null||check(d.item,v);
        case "array":return Array.isArray(v)&&v.length===d.length&&
          Array.from({length:v.length},(_,i)=>own(v,i)&&check(d.item,v[i])).every(Boolean);
        case "map":return object(v)&&Object.keys(v).length<=d.max_entries&&
          Object.keys(v).every(k=>token(k)&&k.length<=d.max_key_length&&check(d.item,v[k]));
        case "bitfield":{
          if(!decimal(v)||BigInt(v)<0n||BigInt(v)>=(1n<<BigInt(d.width)))return false;
          let mask=0n;
          for(const f of d.fields)mask|=((1n<<BigInt(f.width))-1n)<<BigInt(f.offset);
          return (BigInt(v)&~mask)===0n;
        }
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
  // Restricted canonical JSON representation of admitted version-2 values.
  // Sort ASCII object keys explicitly, not via JS property enumeration order.
  function canonical(v){
    if(v===null||typeof v==="string"||typeof v==="boolean")return JSON.stringify(v);
    if(Array.isArray(v))return "["+v.map(canonical).join(",")+"]";
    return "{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
  }
  function encode(id,value){
    if(!extended||!admit(id,value))throw new TypeError("invalid review value");
    const raw=canonical(value);
    if(raw.length>65536)throw new TypeError("review representation limit");
    return raw;
  }
  function decode(id,raw){
    if(!extended||typeof raw!=="string"||raw.length>65536||/[^\x20-\x7e]/.test(raw))
      throw new TypeError("invalid review representation");
    let v;
    try{v=JSON.parse(raw);}catch{throw new TypeError("invalid review JSON");}
    if(encode(id,v)!==raw)throw new TypeError("noncanonical review representation");
    return v;
  }
  return Object.freeze(extended?{admit,encode,decode}:{admit});
}

export function assessCompatibility(writer,writerId,reader,readerId,compile=compilePortableTypes){
  // Conservative structural inclusion, not semantic equivalence or wire negotiation.
  compile(writer);compile(reader);
  if(writer.format!==reader.format)return "NOT_PROVEN";
  const a=new Map(writer.types.map(t=>[t.id,t])),b=new Map(reader.types.map(t=>[t.id,t]));
  const memo=new Map(),own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  function subset(x,y){
    const k=x+"\0"+y;if(memo.has(k))return memo.get(k);
    const w=a.get(x),r=b.get(y);let ok=false;
    // IDs must match at each referenced node: no implicit meaning rename.
    if(!w||!r||x!==y||w.kind!==r.kind)return false;
    switch(w.kind){
      case "boolean":ok=true;break;
      case "integer":ok=BigInt(w.min)>=BigInt(r.min)&&BigInt(w.max)<=BigInt(r.max);break;
      case "rational":ok=BigInt(w.max_numerator_magnitude)<=BigInt(r.max_numerator_magnitude)&&BigInt(w.max_denominator)<=BigInt(r.max_denominator);break;
      case "identifier":case "text":ok=w.max_length<=r.max_length;break;
      case "bytes":ok=w.max_bytes<=r.max_bytes;break;
      case "enum":ok=w.members.every(m=>r.members.includes(m));break;
      case "nullable":ok=subset(w.item,r.item);break;
      case "array":ok=w.length===r.length&&subset(w.item,r.item);break;
      case "sequence":ok=w.max_items<=r.max_items&&subset(w.item,r.item);break;
      case "map":ok=w.max_entries<=r.max_entries&&w.max_key_length<=r.max_key_length&&subset(w.item,r.item);break;
      case "record":{
        const wf=new Map(w.fields.map(f=>[f.name,f])),rf=new Map(r.fields.map(f=>[f.name,f]));
        ok=w.fields.every(f=>rf.has(f.name)&&subset(f.type,rf.get(f.name).type))&&
          r.fields.every(f=>!f.required||(wf.has(f.name)&&wf.get(f.name).required));
        break;
      }
      case "union":{
        const rv=new Map(r.variants.map(v=>[v.tag,v]));
        ok=w.variants.every(v=>{const target=rv.get(v.tag);return target&&own(v,"type")===own(target,"type")&&(!own(v,"type")||subset(v.type,target.type));});
        break;
      }
      case "bitfield":{
        const rf=new Map(r.fields.map(f=>[f.name,f]));
        ok=w.width===r.width&&w.fields.length===r.fields.length&&w.fields.every(f=>{const g=rf.get(f.name);return g&&f.offset===g.offset&&f.width===g.width;});
        break;
      }
    }
    memo.set(k,Boolean(ok));return Boolean(ok);
  }
  return subset(writerId,readerId)?"STRUCTURAL_SUBSET":"NOT_PROVEN";
}
