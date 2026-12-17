// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Review-only exact 64-bit sample representations. */
const ID="example.oaif.counter-sample", REV="0.1.0";
const JSON_ID="example.canonical-decimal-json", BIN_ID="example.fixed-big-endian";
const UMAX=(1n<<64n)-1n, IMIN=-(1n<<63n), IMAX=(1n<<63n)-1n;
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const exact=(x,keys)=>obj(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
function integer(s,min,max){
  if(typeof s!=="string"||s.length>21||s.length===0||/[^0-9-]/.test(s)||
      !/^(?:0|-?[1-9][0-9]*)$/.test(s))throw Error("integer");
  const n=BigInt(s);if(n<min||n>max)throw Error("range");return n;
}
function sample(x){
  if(!obj(x)||!["available","unavailable"].includes(x.status)||
      !exact(x,x.status==="available"?["sequence","status","value"]:["sequence","status"]))throw Error("shape");
  const sequence=integer(x.sequence,0n,UMAX).toString();
  return x.status==="available"?{sequence,status:x.status,value:integer(x.value,IMIN,IMAX).toString()}:{sequence,status:x.status};
}
function context(c){
  if(!exact(c,["id","revision","representation"])||c.id!==ID||c.revision!==REV||
     ![JSON_ID,BIN_ID].includes(c.representation))throw Error("context");
}
function encode(c,value){
  try{
    context(c);const x=sample(value);
    if(c.representation===JSON_ID)return {status:"OK",data:JSON.stringify(x)};
    const prefix=x.status==="available"?"01":"00";
    const seq=BigInt(x.sequence).toString(16).padStart(16,"0");
    const payload=x.status==="available"?BigInt.asUintN(64,BigInt(x.value)).toString(16).padStart(16,"0"):"";
    return {status:"OK",data:prefix+seq+payload};
  }catch{return {status:"REFUSED"}}
}
function decode(c,data){
  try{
    context(c);let value;
    if(c.representation===JSON_ID){
      if(typeof data!=="string"||data.length<1||data.length>128||/[^\x00-\x7f]/.test(data))throw Error("size or alphabet");
      value=sample(JSON.parse(data));
    }else{
      // Hex is solely a fixture/API adapter for the specified bytes.
      if(typeof data!=="string"||![18,34].includes(data.length)||/[^0-9a-f]/.test(data))throw Error("hex");
      const tag=data.slice(0,2);
      if(!((tag==="00"&&data.length===18)||(tag==="01"&&data.length===34)))throw Error("tag/length");
      const sequence=BigInt("0x"+data.slice(2,18)).toString();
      value=tag==="00"?{sequence,status:"unavailable"}:{sequence,status:"available",value:BigInt.asIntN(64,BigInt("0x"+data.slice(18))).toString()};
    }
    const canonical=encode(c,value);
    if(canonical.status!=="OK"||canonical.data!==data)throw Error("noncanonical");
    return {status:"OK",value};
  }catch{return {status:"REFUSED"}}
}
function verify(fixture){
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  let roundTrips=0,encodeRefusals=0,decodeRefusals=0;
  for(const f of fixture.roundTrips){
    const before=JSON.stringify(f);
    for(const c of f.cases){
      const encoded=encode(c.context,f.value),decoded=decode(c.context,c.data);
      if(!equal(encoded,{status:"OK",data:c.data})||!equal(decoded,{status:"OK",value:f.value}))throw Error(f.id+":"+c.context.representation);
      roundTrips++;
    }
    if(JSON.stringify(f)!==before)throw Error("mutation");
  }
  for(const f of fixture.encodeRefusals){if(encode(f.context,f.value).status!=="REFUSED")throw Error(f.id);encodeRefusals++}
  for(const f of fixture.decodeRefusals){if(decode(f.context,f.data).status!=="REFUSED")throw Error(f.id);decodeRefusals++}
  return {roundTrips,encodeRefusals,decodeRefusals};
}
export { encode, decode, verify };
