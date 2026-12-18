/** Synthetic local communication review, not a transport or normative API.
 *
 * Version domain (OAIF-CL-VDM-001/002/004, idl/version-domain-v1.json): each
 * component is an unsigned integer 0..MAX_COMPONENT with at most
 * MAX_COMPONENT_DIGITS decimal digits and no leading zero; malformed input is
 * rejected with no coercion.
 */
const MAX_COMPONENT=65535;
const MAX_COMPONENT_DIGITS=5;
const uint=x=>Number.isSafeInteger(x)&&x>=0;
const token=x=>typeof x==="string"&&x.length>0&&x.length<=64&&/^[A-Za-z]/.test(x)&&!/[^A-Za-z0-9._-]/.test(x);
const version=x=>typeof x==="string"&&x.split(".").length===3&&x.split(".").every(n=>n.length>0&&n.length<=MAX_COMPONENT_DIGITS&&!/[^0-9]/.test(n)&&(n==="0"||n[0]!=="0")&&Number(n)<=MAX_COMPONENT);
function subscription(capacity) {
  if(!uint(capacity)||capacity===0)throw Error("capacity");
  return {phase:"NEW",capacity,last:null,queue:[]};
}
function pubStep(old,a) {
  const fail=status=>({status,next:old});
  if(a.kind==="open")return old.phase==="NEW"?{status:"OK",next:{...old,phase:"ACTIVE"}}:fail("REFUSED");
  if(old.phase!=="ACTIVE")return fail("NOT_ACTIVE");
  if(a.kind==="publish"){
    if(!uint(a.sequence))return fail("INVALID");
    if(old.last!==null&&a.sequence<=old.last)return fail("OUT_OF_ORDER");
    if(old.queue.length>=old.capacity)return fail("FULL");
    return {status:"ENQUEUED",next:{...old,last:a.sequence,queue:[...old.queue,a.sequence]}};
  }
  if(a.kind==="take")return old.queue.length?{status:"TAKEN",value:old.queue[0],next:{...old,queue:old.queue.slice(1)}}:fail("EMPTY");
  if(a.kind==="close")return {status:"OK",discarded:old.queue.length,next:{...old,phase:"CLOSED",queue:[]}};
  return fail("INVALID");
}
function begin(id,start,deadline){
  if(!token(id)||!uint(start)||!uint(deadline)||deadline<start)throw Error("request");
  return {id,last:start,deadline,phase:"PENDING"};
}
function rpcStep(old,a){
  const fail=status=>({status,next:old});
  if(!token(a.id)||!uint(a.time)||!["complete","refuse","cancel","expire"].includes(a.kind))return fail("INVALID");
  if(a.id!==old.id)return fail("INCOMPATIBLE");
  if(old.phase!=="PENDING")return fail("TERMINAL");
  if(a.time<old.last)return fail("REGRESSION");
  if(a.kind==="expire"){
    if(a.time<=old.deadline)return fail("NOT_DUE");
    return {status:"OK",next:{...old,last:a.time,phase:"TIMED_OUT"}};
  }
  if(a.time>old.deadline)return fail("LATE");
  const phase={complete:"COMPLETED",refuse:"REFUSED",cancel:"CANCELLED"}[a.kind];
  return {status:"OK",next:{...old,last:a.time,phase}};
}
function discover(rows,q){
  if(!Array.isArray(rows)||!q||!token(q.service)||!token(q.contract)||!version(q.revision))return {status:"INVALID"};
  const seen=new Set();
  for(const r of rows){
    if(!r||!token(r.service)||!token(r.contract)||!version(r.revision)||typeof r.available!=="boolean")return {status:"INVALID"};
    const key=JSON.stringify([r.service,r.contract,r.revision]);
    if(seen.has(key))return {status:"INVALID"};seen.add(key);
  }
  if(!rows.some(r=>r.service===q.service))return {status:"UNKNOWN_SERVICE"};
  const found=rows.find(r=>r.service===q.service&&r.contract===q.contract&&r.revision===q.revision);
  if(!found)return {status:"UNSUPPORTED_REVISION"};
  return {status:found.available?"AVAILABLE":"UNAVAILABLE",identity:{service:found.service,contract:found.contract,revision:found.revision}};
}
function verify(f){
  const counts={subscriptionSteps:0,requestSteps:0,discoveryCases:0,invalidInitializations:0};
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  for(const c of f.subscriptions){
    let state=subscription(c.capacity);
    for(const s of c.steps){
      const before=JSON.stringify(state),got=pubStep(state,s.action);
      if(!equal(got,s.expected)||JSON.stringify(state)!==before)throw Error(c.id+":"+JSON.stringify(got));
      if(!["OK","ENQUEUED","TAKEN"].includes(got.status)&&got.next!==state)throw Error("refusal mutation");
      state=got.next;counts.subscriptionSteps++;
    }
  }
  for(const c of f.requests){
    let state=begin(...c.initial);
    for(const s of c.steps){
      const before=JSON.stringify(state),got=rpcStep(state,s.action);
      if(!equal(got,s.expected)||JSON.stringify(state)!==before)throw Error(c.id+":"+JSON.stringify(got));
      if(got.status!=="OK"&&got.next!==state)throw Error("refusal mutation");
      state=got.next;counts.requestSteps++;
    }
  }
  for(const c of f.discovery){
    const before=JSON.stringify(c);
    if(!equal(discover(c.rows,c.query),c.expected)||JSON.stringify(c)!==before)throw Error(c.id);
    counts.discoveryCases++;
  }
  for(const c of f.invalidInitializations){
    let refused=false;try{c.kind==="subscription"?subscription(c.input):begin(...c.input)}catch{refused=true}
    if(!refused)throw Error(c.id);counts.invalidInitializations++;
  }
  return counts;
}
export { subscription, pubStep, begin, rpcStep, discover, verify };
