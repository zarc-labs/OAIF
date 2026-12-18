// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Provider-independent version policy review model; draft only. */
const VERSION=/^(0|[1-9][0-9]{0,9})\.(0|[1-9][0-9]{0,9})\.(0|[1-9][0-9]{0,9})$/;
const MAX_SEQUENCE=64;
function parse(value){
  if(typeof value!=="string"||!VERSION.test(value))return null;
  return value.split(".").map(Number);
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