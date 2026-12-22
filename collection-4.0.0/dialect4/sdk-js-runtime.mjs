// Exact offline value checking for the emitted declaration (not a transport binding).
function need(ok, detail) { if (!ok) throw new Error(detail); }
function gcd(a,b) { a = a < 0n ? -a : a; while (b) { const r=a%b; a=b; b=r; } return a; }
function numeric(v,t) {
  need(typeof v === "string" && v.length <= 80 && /^(?:0|-?[1-9][0-9]*)(?:\/[1-9][0-9]*)?$(?![\s\S])/.test(v), "invalid number");
  const parts=v.split("/"), n=BigInt(parts[0]), d=parts.length===2?BigInt(parts[1]):1n;
  need(parts.length===1 || (d>1n && gcd(n,d)===1n), "noncanonical number");
  if (t === "uint32" || t === "uint64") need(d===1n && n>=0n && n<(1n<<BigInt(t.slice(4))), "integer bound");
  if (t === "int32" || t === "int64") {const b=1n<<BigInt(Number(t.slice(3))-1);need(d===1n && n>=-b && n<b,"signed integer bound");}
  return [n,d];
}
function leq(a,b) { return a[0]*b[1] <= b[0]*a[1]; }
function object(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }
function owns(v,k) { return Object.hasOwn(v,k); }
export function validateValue(t,v) {
  if (t === "bool") need(typeof v === "boolean","boolean required");
  else if (["uint32","uint64","int32","int64","rational"].includes(t)) numeric(v,t);
  else {
    need(owns(declaration.types,t),"unresolved type"); const d=declaration.types[t];
    switch (d.form) {
      case "text": {
        need(typeof v==="string", "text required");
        const bytes=new TextEncoder().encode(v).length, chars=[...v].length;
        need(bytes>=(d.min_length??0) && bytes<=d.limit, "text bound");
        need(chars>=(d.min_chars??0) && chars<=(d.max_chars??d.limit), "text character bound"); break;
      }
      case "octets": need(typeof v==="string" && v.length%2===0 && /^[a-f0-9]*$(?![\s\S])/.test(v) && v.length/2<=d.limit,"octet bound"); break;
      case "enum": need(typeof v==="string" && owns(d.symbols,v),"enum"); break;
      case "number": { const x=numeric(v,d.representation); need(leq(numeric(d.bounds[0],d.representation),x)&&leq(x,numeric(d.bounds[1],d.representation)),"range"); break; }
      case "list": need(Array.isArray(v)&&v.length>=(d.min_length??0)&&v.length<=d.limit,"list bound"); v.forEach(x=>validateValue(d.element,x)); break;
      case "array": need(Array.isArray(v)&&v.length===d.length,"array length"); v.forEach(x=>validateValue(d.element,x)); break;
      case "nullable": if(v!==null) validateValue(d.element,v);break;
      case "map": need(object(v)&&Object.keys(v).length<=d.limit,"map bound"); for(const [k,x] of Object.entries(v)) { const length=new TextEncoder().encode(k).length; need(length>0&&length<=d.key_limit,"map key bound"); validateValue(d.element,x); } break;
      case "struct": need(object(v),"record required"); for(const k of Object.keys(v)) { need(owns(d.fields,k),"unknown field");validateValue(d.fields[k].type,v[k]); } for(const [k,f] of Object.entries(d.fields)) need(f.presence!=="required"||owns(v,k),"missing field"); break;
      case "choice": need(object(v)&&Object.keys(v).length===2&&owns(v,"tag")&&owns(v,"value")&&typeof v.tag==="string"&&owns(d.alternatives,v.tag),"choice");validateValue(d.alternatives[v.tag],v.value);break;
      default: throw new Error("unknown form");
    }
  }
  return v;
}
export function validateObservation(name,value) {
  const d=interaction(name);need(["observation","notification"].includes(d.interaction),"not observation");return validateValue(d.value,value);
}
export function validateRequest(name,value) {
  const d=interaction(name);need(d.interaction==="calculation","not calculation");return validateValue(d.request,value);
}
export function validateResult(name,value) {
  const d=interaction(name);need(d.interaction==="calculation","not calculation");return validateValue(d.result,value);
}

export function validateActionValue(name,phase,value) {
 const d=interaction(name);need(d.interaction==="local_action" && ["goal","feedback","result"].includes(phase),"invalid action phase");return validateValue(d[phase],value);
}
export function validateSeriesSample(name,value) {
 const d=interaction(name);need(d.interaction==="sample_series","not series");return validateValue(d.sample,value);
}
