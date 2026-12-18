// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Provider-independent version policy review model; draft only.
 *
 * Version domain (OAIF-CL-VDM-001, OAIF-CL-VDM-002): each component is an
 * unsigned integer 0..65535 written with at most five digits and no leading
 * zero, exactly as every other evaluator in this repository applies it. The
 * machine-readable contract is idl/version-domain-v1.json. Malformed input is
 * INVALID everywhere and is never coerced.
 */
// Literal, not assembled from the constants below, so the accepted grammar is
// grep-visible and comparable against idl/version-domain-v1.json by source text.
const MAX_COMPONENT=65535;
const MAX_COMPONENT_DIGITS=5;
const VERSION=/^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$/;
const MAX_SEQUENCE=64;
function parse(value){
  if(typeof value!=="string"||!VERSION.test(value))return null;
  const parts=value.split(".").map(Number);
  return parts.every(n=>n<=MAX_COMPONENT)?parts:null;
}
function compare(before,after){
  const left=parse(before),right=parse(after);
  if(left===null||right===null)return "INVALID";
  for(let i=0;i<3;i++){
    if(left[i]<right[i])return "LESS";
    if(left[i]>right[i])return "GREATER";
  }
  return "EQUAL";
}
function classify(before,after){
  const left=parse(before),right=parse(after);
  if(left===null||right===null)return "INVALID";
  if(compare(before,after)==="EQUAL")return "UNCHANGED";
  if(compare(before,after)==="GREATER")return "NON_MONOTONIC";
  if(right[0]>left[0])return "BREAKING_MAJOR";
  if(right[1]>left[1])return "COMPATIBLE_MINOR";
  return "COMPATIBLE_PATCH";
}
function compatible(before,after){
  const left=parse(before),right=parse(after);
  if(left===null||right===null)return "INVALID";
  if(left[0]!==right[0])return "INCOMPATIBLE";
  return compare(before,after)==="GREATER"?"INCOMPATIBLE":"COMPATIBLE";
}
function admitSequence(versions){
  if(!Array.isArray(versions)||versions.length>MAX_SEQUENCE)return {status:"INVALID"};
  const parsed=[];
  for(const value of versions){
    const item=parse(value);
    if(item===null)return {status:"INVALID"};
    parsed.push(item);
  }
  for(let i=1;i<parsed.length;i++){
    if(compare(parsed[i-1].join("."),parsed[i].join("."))==="GREATER")return {status:"NON_MONOTONIC",index:i};
  }
  return {status:"OK"};
}
export { parse, compare, classify, compatible, admitSequence };