// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {serviceStart,requestService} from "./behavior_review.mjs";
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),"utf8"));
const f=read("./branching-service-review-01/vectors.json");
const model=read("./behavior-review-01/models.json").service[1];
function effective(descriptors,states){
  const found=new Set();
  for(let i=0;i<descriptors.length;i++)
    for(const d of descriptors)
      if(states[d.id]==="READY"&&d.dependencies.every(x=>found.has(x)))found.add(d.id);
  return [...found].sort();
}
let steps=0;
for(const trace of f.traces){
  let old=serviceStart(model,trace.descriptors);
  for(const s of trace.steps){
    const before=JSON.stringify(old);
    const result=requestService(model,trace.descriptors,old,s.request);
    assert.equal(result.status,s.status,s.id);
    assert.deepEqual(result.next,s.expected,s.id);
    assert.deepEqual(effective(trace.descriptors,result.next.states),s.effective_ready,s.id);
    assert.equal(JSON.stringify(old),before,s.id);
    if(s.status!=="OK")assert.equal(result.next,old,s.id);
    old=result.next;steps++;
  }
}
for(const g of f.invalid_graphs)assert.throws(()=>serviceStart(model,g.descriptors),g.id);
for(const s of f.readiness_snapshots)assert.deepEqual(effective(f.traces[0].descriptors,s.states),s.effective_ready,s.id);
console.log(JSON.stringify({traces:f.traces.length,steps,invalid_graphs:f.invalid_graphs.length,readiness_snapshots:f.readiness_snapshots.length}));
