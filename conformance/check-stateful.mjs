// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {anchor,project,beginSequence,observe,serviceRegistry,transition,negotiate} from './stateful.mjs';
const load=name=>JSON.parse(readFileSync(new URL('../test-vectors/'+name,import.meta.url),'utf8'));
const f=load('draft-stateful-v1.json');
const observation=load('draft-observation-v1.json').vectors[0].record;
for(const c of f.clock){
  let state=anchor(...c.anchor);
  for(const step of c.steps){
    let result;[state,result]=project(state,...step.input);assert.deepEqual(result,step.expected,c.id);
  }
}
for(const c of f.sequence){
  let state=beginSequence(observation.producer,observation.epoch,observation.clock_domain);
  for(const step of c.steps){
    const before=state;let result;[state,result]=observe(state,{...observation,...step.changes});
    assert.equal(result,step.expected,c.id);
    if(result!=='OK')assert.equal(state,before);
  }
}
for(const c of f.service){
  let states=serviceRegistry(c.dependencies);
  for(const step of c.steps){
    const before=states;let result;[states,result]=transition(c.dependencies,states,...step.input);
    assert.equal(result,step.expected,c.id);assert.deepEqual(states,step.states,c.id);
    if(result!=='OK')assert.equal(states,before);
  }
}
for(const c of f.compatibility)assert.deepEqual(negotiate(c.left,c.right),c.expected,c.id);
for(const section of ['clock','sequence','service','compatibility'])console.log('JavaScript '+section+' stateful vectors passed: '+f[section].length);
