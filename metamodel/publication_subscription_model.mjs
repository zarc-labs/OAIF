// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Synthetic local publication/subscription review: bounded broker, no transport. */
const token=x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(x);
const uint=x=>Number.isSafeInteger(x)&&x>=0;
const clone=x=>JSON.parse(JSON.stringify(x));

function newBroker(capacity){
  if(!uint(capacity)||capacity===0)throw Error("capacity");
  return {capacity,topics:{},subscribers:{}};
}

function pendingFor(broker,subscriber){
  const sub=broker.subscribers[subscriber];
  if(sub.state!=="ACTIVE")return 0;
  let total=0;
  for(const [topic,position] of Object.entries(sub.topics))total+=broker.topics[topic].entries.length-position;
  return total;
}

function subscribe(broker,topic,subscriber){
  if(!token(topic)||!token(subscriber))return {status:"INVALID"};
  const sub=broker.subscribers[subscriber];
  if(sub){
    if(sub.state==="CLOSED")return {status:"LIFECYCLE_VIOLATION"};
    if(topic in sub.topics)return {status:"DUPLICATE_SUBSCRIPTION"};
  }
  let log=broker.topics[topic];
  if(!log)log=broker.topics[topic]={last:null,entries:[],subscribers:[]};
  if(!broker.subscribers[subscriber])broker.subscribers[subscriber]={topics:{},state:"ACTIVE"};
  broker.subscribers[subscriber].topics[topic]=log.entries.length;
  log.subscribers.push(subscriber);
  return {status:"SUBSCRIBED"};
}

function publish(broker,topic,sequence,value){
  if(!token(topic)||!uint(sequence)||!(uint(value)||token(value)))return {status:"INVALID"};
  let log=broker.topics[topic];
  if(log&&log.last!==null&&sequence<=log.last)return {status:"DUPLICATE_PUBLICATION"};
  const delivered=(log?log.subscribers:[]).filter(n=>broker.subscribers[n].state==="ACTIVE").length;
  const pending=Object.keys(broker.subscribers).reduce((sum,n)=>sum+pendingFor(broker,n),0);
  if(pending+delivered>broker.capacity)return {status:"FULL"};
  if(!log)log=broker.topics[topic]={last:null,entries:[],subscribers:[]};
  log.entries.push({sequence,value});
  log.last=sequence;
  return {status:"PUBLISHED"};
}

function poll(broker,subscriber){
  const sub=broker.subscribers[subscriber];
  if(!sub)return {status:"UNKNOWN_SUBSCRIBER"};
  if(sub.state==="CLOSED")return {status:"SUBSCRIBER_CLOSED"};
  const messages=[];
  for(const [topic,position] of Object.entries(sub.topics)){
    const log=broker.topics[topic];
    for(const entry of log.entries.slice(position))messages.push({topic,sequence:entry.sequence,value:entry.value});
    sub.topics[topic]=log.entries.length;
  }
  return {status:"OK",messages};
}

function close(broker,subscriber){
  const sub=broker.subscribers[subscriber];
  if(!sub)return {status:"UNKNOWN_SUBSCRIBER"};
  if(sub.state==="CLOSED")return {status:"LIFECYCLE_VIOLATION"};
  const discarded=pendingFor(broker,subscriber);
  sub.state="CLOSED";
  return {status:"CLOSED",discarded};
}

const REFUSALS=new Set(["INVALID","DUPLICATE_SUBSCRIPTION","LIFECYCLE_VIOLATION","DUPLICATE_PUBLICATION","FULL","UNKNOWN_SUBSCRIBER","SUBSCRIBER_CLOSED"]);
const CALLS={
  subscribe:(b,a)=>subscribe(b,a.topic,a.subscriber),
  publish:(b,a)=>publish(b,a.topic,a.sequence,a.value),
  poll:(b,a)=>poll(b,a.subscriber),
  close:(b,a)=>close(b,a.subscriber)
};

function verify(f){
  const counts={brokers:0,steps:0,invalidInitializations:0};
  for(const c of f.brokers??[]){
    const broker=newBroker(c.capacity);
    for(const s of c.steps){
      const before=clone(broker);
      const got=CALLS[s.action.kind](broker,s.action);
      if(JSON.stringify(got)!==JSON.stringify(s.expected))throw Error(c.id+": "+JSON.stringify(got));
      if(REFUSALS.has(got.status)&&JSON.stringify(broker)!==JSON.stringify(before))throw Error(c.id+": refusal mutated broker");
      counts.steps++;
    }
    counts.brokers++;
  }
  for(const c of f.invalidInitializations??[]){
    let refused=false;
    try{newBroker(c.capacity)}catch{refused=true}
    if(!refused)throw Error(c.id);
    counts.invalidInitializations++;
  }
  return counts;
}

export {newBroker,subscribe,publish,poll,close,verify};