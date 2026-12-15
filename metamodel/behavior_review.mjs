/** Informative behavior review: no product or vehicle control. */
const MAX = Number.MAX_SAFE_INTEGER;
const uint = x => Number.isSafeInteger(x) && x >= 0;
const token = x => typeof x === "string" && x.length > 0 && x.length <= 64 && /^[A-Za-z]/.test(x) && !/[^A-Za-z0-9._-]/.test(x);
function edgeAllowed(model, from, to) {
  return model.edges.some(([a,b]) => a === from && b === to);
}
function serviceStart(model, descriptors) {
  if (!Array.isArray(descriptors) || !descriptors.length) throw Error("descriptors");
  const ids = new Set(descriptors.map(d=>d.id));
  if (ids.size !== descriptors.length || descriptors.some(d=>!token(d.id) ||
      !Array.isArray(d.dependencies) || new Set(d.dependencies).size !== d.dependencies.length ||
      d.dependencies.some(x=>!ids.has(x)||x===d.id) || !uint(d.deadline_ms)||d.deadline_ms===0))
    throw Error("invalid descriptor");
  const resolved = new Set();
  while (resolved.size < ids.size) {
    const ready = descriptors.filter(d=>!resolved.has(d.id)&&d.dependencies.every(x=>resolved.has(x)));
    if (!ready.length) throw Error("dependency cycle");
    ready.forEach(d=>resolved.add(d.id));
  }
  return {states:Object.fromEntries(descriptors.map(d=>[d.id,model.initial])), completed:null, events:[]};
}
function requestService(model, descriptors, old, r) {
  const governed = model.refusal === "SCOPED";
  const fail = status => ({status: governed ? status : "REFUSED", next:old});
  if (!token(r.configuration)||!token(r.service)||typeof r.target!=="string"||
      !uint(r.start)||!uint(r.completion)||typeof r.preconditions!=="boolean"||
      r.completion<r.start||(governed&&old.completed!==null&&r.completion<old.completed)) return fail("INVALID");
  if (r.configuration!=="config.a") return fail("INCOMPATIBLE");
  const d=descriptors.find(x=>x.id===r.service);
  if (!d) return fail("UNKNOWN_SERVICE");
  if (!r.preconditions) return fail("PRECONDITION");
  if (r.completion-r.start>d.deadline_ms) return fail("DEADLINE");
  if (!edgeAllowed(model,old.states[r.service],r.target)) return fail("TRANSITION");
  if (r.target==="READY"&&d.dependencies.some(x=>old.states[x]!=="READY")) return fail("DEPENDENCY");
  const states={...old.states,[r.service]:r.target};
  for (;;) {
    const invalid=descriptors.filter(x=>states[x.id]==="READY"&&x.dependencies.some(y=>states[y]!=="READY"));
    if (!invalid.length) break;
    invalid.forEach(x=>states[x.id]="DEGRADED");
  }
  const changes=Object.keys(states).sort().filter(k=>old.states[k]!==states[k]).map(k=>[k,old.states[k],states[k]]);
  return {status:"OK",next:{states,completed:governed?r.completion:null,
    events:governed?[...old.events,{service:r.service,start:r.start,completion:r.completion,changes}]:[]}};
}
function sequenceStep(old, action) {
  // Normalized fragment model, not an observation validator or persistent store.
  const fail=status=>({status,next:old});
  if (!token(action.epoch)||!uint(action.sequence)||
      !(action.timestamp===null||uint(action.timestamp))) return fail("INVALID");
  if (action.kind==="replace") {
    if (action.epoch===old.epoch||old.retired.includes(action.epoch)) return fail("REFUSED");
    return {status:"OK",next:{epoch:action.epoch,retired:[...old.retired,old.epoch].sort(),sequence:null,timestamp:null}};
  }
  if (action.kind!=="consume") return fail("INVALID");
  if (action.epoch!==old.epoch) return fail("INCOMPATIBLE");
  if (old.sequence!==null&&action.sequence<=old.sequence ||
      action.timestamp!==null&&old.timestamp!==null&&action.timestamp<old.timestamp) return fail("OUT_OF_ORDER");
  return {status:"OK",next:{...old,sequence:action.sequence,timestamp:action.timestamp===null?old.timestamp:action.timestamp}};
}
function verify(model, fixture) {
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  let edgeChecks=0,serviceSteps=0,sequenceSteps=0,registryRefusals=0;
  for (const test of fixture.edges) {
    if(edgeAllowed(model.service[test.model],test.from,test.to)!==test.allowed) throw Error(test.id);
    edgeChecks++;
  }
  for(const test of fixture.registries) {
    let refused=false;
    try{serviceStart(model.service[1],test.descriptors)}catch{refused=true}
    if(!refused)throw Error(test.id);registryRefusals++;
  }
  for(const test of fixture.services) {
    const m=model.service[test.model];
    let state=serviceStart(m,test.descriptors);
    for(const step of test.steps) {
      const before=JSON.stringify(state);
      const result=requestService(m,test.descriptors,state,step.request);
      if(result.status!==step.status||!equal(result.next.states,step.states)||JSON.stringify(state)!==before||
        (result.status!=="OK"&&result.next!==state))throw Error(test.id+":"+serviceSteps);
      state=result.next;
      if(step.events!==undefined&&state.events.length!==step.events)throw Error("events");
      if(step.changes!==undefined&&!equal(state.events.at(-1)?.changes,step.changes))throw Error("changes");
      serviceSteps++;
    }
  }
  for(const test of fixture.sequences) {
    let state=test.initial;
    for(const step of test.steps) {
      const before=JSON.stringify(state);
      const result=sequenceStep(state,step.action);
      if(result.status!==step.status||!equal(result.next,step.state)||JSON.stringify(state)!==before||
        (result.status!=="OK"&&result.next!==state))throw Error(test.id+":"+sequenceSteps);
      state=result.next;sequenceSteps++;
    }
  }
  return {edgeChecks,serviceSteps,sequenceSteps,registryRefusals};
}
export { edgeAllowed, serviceStart, requestService, sequenceStep, verify };
