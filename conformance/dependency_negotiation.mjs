// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only dependency negotiation; exact identity, no migration or runtime authority.
export function compileDependencyResolver(catalogue){
  const require=ok=>{if(!ok)throw new TypeError("invalid dependency review input");};
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  const object=o=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&(Object.getPrototypeOf(o)===Object.prototype||Object.getPrototypeOf(o)===null);
  const keys=(o,required)=>object(o)&&Object.keys(o).length===required.length&&required.every(k=>own(o,k));
  const token=x=>typeof x==="string"&&x.length<=96&&/^[A-Za-z][A-Za-z0-9._/-]*$/.test(x)&&!/\s/.test(x);
  const digest=x=>typeof x==="string"&&x.length===64&&/^[0-9a-f]{64}$/.test(x);
  const revision=x=>typeof x==="string"&&/^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$/.test(x)&&!/\s/.test(x)&&x.split(".").every(n=>Number(n)<=65535);
  const ordered=(a,b)=>{const x=a.split(".").map(Number),y=b.split(".").map(Number);return y[0]-x[0]||y[1]-x[1]||y[2]-x[2];};
  const list=(a,test,max=32,min=0)=>Array.isArray(a)&&a.length>=min&&a.length<=max&&Array.from(a).every(test);
  const unique=(a,key=x=>x)=>new Set(a.map(key)).size===a.length;
  const tokens=a=>list(a,token)&&unique(a);
  const versions=a=>list(a,revision,32,1)&&unique(a);
  const representations=a=>list(a,r=>keys(r,["id","digest"])&&token(r.id)&&digest(r.digest),16,1)&&unique(a,r=>r.id);
  const constraint=c=>keys(c,["contract","revisions","features"])&&token(c.contract)&&versions(c.revisions)&&tokens(c.features);
  const dep=d=>keys(d,["contract","revisions","features","when_feature"])&&constraint({contract:d.contract,revisions:d.revisions,features:d.features})&&(d.when_feature===null||token(d.when_feature));
  require(keys(catalogue,["format","status","normative_admission","contracts"])&&catalogue.format==="oaif.dependency-review/1"&&catalogue.status==="REVIEW_ONLY"&&catalogue.normative_admission===false&&list(catalogue.contracts,object,32,1));
  const registry=new Map();
  for(const c of catalogue.contracts){
    require(keys(c,["id","revisions"])&&token(c.id)&&!registry.has(c.id)&&list(c.revisions,object,16,1));
    const rows=new Map();
    for(const r of c.revisions){
      require(keys(r,["revision","digest","representations","features","dependencies"])&&revision(r.revision)&&!rows.has(r.revision)&&digest(r.digest)&&representations(r.representations)&&tokens(r.features)&&list(r.dependencies,dep,32)&&unique(r.dependencies,d=>d.contract+"\0"+(d.when_feature??""))&&r.dependencies.every(d=>d.when_feature===null||r.features.includes(d.when_feature)));
      rows.set(r.revision,JSON.parse(JSON.stringify(r)));
    }
    registry.set(c.id,rows);
  }
  for(const rows of registry.values())for(const r of rows.values())for(const d of r.dependencies){
    require(registry.has(d.contract)&&d.revisions.every(v=>registry.get(d.contract).has(v)));
    require(d.revisions.every(v=>d.features.every(f=>registry.get(d.contract).get(v).features.includes(f))));
  }
  function parseEndpoint(endpoint){
    require(keys(endpoint,["contracts"])&&list(endpoint.contracts,object,32));
    const map=new Map();
    for(const c of endpoint.contracts){
      require(keys(c,["id","revisions"])&&token(c.id)&&!map.has(c.id)&&list(c.revisions,object,16,1));
      const rows=new Map();
      for(const r of c.revisions){
        require(keys(r,["revision","digest","representations","offered","required"])&&revision(r.revision)&&!rows.has(r.revision)&&digest(r.digest)&&representations(r.representations)&&tokens(r.offered)&&tokens(r.required)&&r.required.every(f=>r.offered.includes(f)));
        rows.set(r.revision,JSON.parse(JSON.stringify(r)));
      }
      map.set(c.id,rows);
    }
    return map;
  }
  function resolve(left,right,roots,maxStates=4096){
    let l,r;
    try{
      l=parseEndpoint(left);r=parseEndpoint(right);
      require(list(roots,constraint,32,1)&&Number.isSafeInteger(maxStates)&&maxStates>=1&&maxStates<=4096);
    }catch(e){if(e instanceof TypeError)return {status:"INVALID"};throw e;}
    const candidates=new Map();
    for(const [id,rows] of registry){
      const available=[];
      for(const version of [...rows.keys()].sort(ordered)){
        const pin=rows.get(version),a=l.get(id)?.get(version),b=r.get(id)?.get(version);
        if(!a||!b||a.digest!==pin.digest||b.digest!==pin.digest)continue;
        const features=pin.features.filter(f=>a.offered.includes(f)&&b.offered.includes(f)).sort();
        if(![...a.required,...b.required].every(f=>features.includes(f)))continue;
        const reps=pin.representations.filter(p=>a.representations.some(x=>x.id===p.id&&x.digest===p.digest)&&b.representations.some(x=>x.id===p.id&&x.digest===p.digest)).sort((x,y)=>x.id<y.id?-1:x.id>y.id?1:0);
        if(!reps.length)continue;
        available.push({contract:id,revision:version,digest:pin.digest,representation:{...reps[0]},features,dependencies:pin.dependencies.filter(d=>d.when_feature===null||features.includes(d.when_feature))});
      }
      candidates.set(id,available);
    }
    let states=0,limited=false;
    const matches=(a,c)=>c.revisions.includes(a.revision)&&c.features.every(f=>a.features.includes(f));
    function topo(selected){
      const order=[],visiting=new Set(),done=new Set();
      function visit(id){
        if(done.has(id))return true;
        if(visiting.has(id))return false;
        visiting.add(id);
        const row=selected.get(id);
        for(const dep of [...new Set(row.dependencies.map(d=>d.contract))].sort()){
          if(!selected.has(dep)||!visit(dep))return false;
        }
        visiting.delete(id);done.add(id);order.push(id);return true;
      }
      for(const id of [...selected.keys()].sort())if(!visit(id))return null;
      return order;
    }
    function search(selected,requirements){
      if(++states>maxStates){limited=true;return null;}
      for(const c of requirements)if(selected.has(c.contract)&&!matches(selected.get(c.contract),c))return null;
      const next=[...new Set(requirements.map(c=>c.contract))].filter(id=>!selected.has(id)).sort()[0];
      if(next===undefined){
        const order=topo(selected);
        if(!order)return null;
        return {status:"OK",plan:order.map(id=>{const x=selected.get(id);return {contract:x.contract,revision:x.revision,digest:x.digest,representation:{...x.representation},features:[...x.features],dependencies:[...new Set(x.dependencies.map(d=>d.contract))].sort()};})};
      }
      for(const candidate of candidates.get(next)??[]){
        if(!requirements.filter(c=>c.contract===next).every(c=>matches(candidate,c)))continue;
        const extended=new Map(selected);extended.set(next,candidate);
        const solution=search(extended,[...requirements,...candidate.dependencies]);
        if(solution||limited)return solution;
      }
      return null;
    }
    return search(new Map(),roots)??{status:limited?"LIMIT":"NO_SOLUTION"};
  }
  return Object.freeze({resolve});
}
