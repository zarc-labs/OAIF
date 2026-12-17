// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Synthetic typed observation review; no physical sensor or authority. */
const token=x=>typeof x==="string"&&x.length<=64&&/^[A-Za-z][A-Za-z0-9._-]*$/.test(x)&&!/[^A-Za-z0-9._-]/.test(x);
const digest=x=>typeof x==="string"&&x.length===64&&!/[^0-9a-f]/.test(x);
const exact=(x,k)=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===k.length&&k.every(y=>Object.prototype.hasOwnProperty.call(x,y));
const types=new Map([
 ["distance",["i32","mm",-2147483648n,2147483647n]],
 ["absolute_temperature",["i32","degC",-2147483648n,2147483647n]],
 ["temperature_difference",["i32","deltaC",-2147483648n,2147483647n]],
 ["information_size",["u64","B",0n,18446744073709551615n]]
]);
function admit(x){
 const invalid={status:"INVALID"};
 const common=["profile","revision","quantity","type","type_revision","unit","availability","provenance"];
 const available=x?.availability==="available";
 if(!exact(x,available?[...common,"value"]:common)||!["available","unavailable"].includes(x.availability))return invalid;
 if(![x.profile,x.quantity,x.type,x.unit].every(token)||typeof x.revision!=="string"||typeof x.type_revision!=="string")return invalid;
 if(!exact(x.provenance,["producer","configuration_sha256"])||!token(x.provenance.producer)||!digest(x.provenance.configuration_sha256))return invalid;
 const spec=types.get(x.quantity);
 if(x.profile!=="example.typed-observation"||x.revision!=="0.1.0"||x.type_revision!=="0.1.0"||!spec||x.type!==spec[0]||x.unit!==spec[1])return {status:"UNSUPPORTED_IDENTITY"};
 if(available){
   if(typeof x.value!=="string"||x.value.length>21||!/^(0|-?[1-9][0-9]*)$/.test(x.value)||/[\r\n]/.test(x.value))return invalid;
   const n=BigInt(x.value);
   if(n<spec[2]||n>spec[3])return {status:"OUT_OF_RANGE"};
 }
 return {status:"VALID_FRAGMENT",availability:x.availability};
}
export {admit};
