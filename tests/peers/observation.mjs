// Independent Node.js test peer for the synthetic uint32 binding profiles.
// No vehicle endpoints, external dependencies, or Python adapter imports.
import {get, request} from 'node:http';
import {createConnection} from 'node:net';
import assert from 'node:assert/strict';
const [command, profile, arg, ...ctx] = process.argv.slice(2);
const uint32 = v => {
  assert(Number.isInteger(v) && v >= 0 && v <= 0xffffffff, 'uint32');
  return v;
};
const exactNumber = s => {
  assert(/^(0|[1-9][0-9]{0,9})$/.test(s));
  return uint32(Number(s));
};
const event = (n,c) => {
  assert.equal(c.length,4);
  return {specversion:'1.0', id:c[0], source:c[1], type:c[2],
          datacontenttype:'application/json', dataschema:c[3], data:n};
};
function ube(prefix, n, size) {
  const b=Buffer.alloc(prefix.length+size);
  Buffer.from(prefix).copy(b);
  b.writeUIntBE(n,prefix.length,size);
  return b;
}
function encode(p,n,c) {
  uint32(n);
  switch(p) {
    case 'json_u32': case 'http_openapi_u32': return Buffer.from(JSON.stringify(n));
    case 'xml_u32': return Buffer.from('<value>'+n+'</value>');
    case 'protobuf_u32': {
      let x=BigInt(n), b=[8];
      while(x>127n) {b.push(Number((x & 127n)|128n));x >>= 7n;}
      b.push(Number(x)); return Buffer.from(b);
    }
    case 'can_payload_u32_le': {
      const b=Buffer.alloc(4);b.writeUInt32LE(n);return b;
    }
    case 'modbus_read_u32': return ube([3,4],n,4);
    case 'cbor_u32':
      if(n<24)return Buffer.from([n]);
      if(n<=255)return ube([24],n,1);
      if(n<=65535)return ube([25],n,2);
      return ube([26],n,4);
    case 'msgpack_u32':
      if(n<128)return Buffer.from([n]);
      if(n<=255)return ube([204],n,1);
      if(n<=65535)return ube([205],n,2);
      return ube([206],n,4);
    case 'cloudevents_u32': return Buffer.from(JSON.stringify(event(n,c)));
    default: throw new Error('unknown profile');
  }
}
function decode(p,b,c) {
  let n;
  switch(p) {
    case 'json_u32': case 'http_openapi_u32': n=JSON.parse(b.toString('utf8'));break;
    case 'xml_u32': {
      const m=/^<value>([0-9]+)<\/value>$/.exec(b.toString('utf8'));
      assert(m);n=exactNumber(m[1]);break;
    }
    case 'protobuf_u32': {
      assert(b.length>=2 && b.length<=6 && b[0]===8);
      let x=0n;
      for(let i=1;i<b.length;i++){
        assert.equal(Boolean(b[i]&128), i!==b.length-1);
        x+=BigInt(b[i]&127) << BigInt((i-1)*7);
      }
      n=Number(x);break;
    }
    case 'can_payload_u32_le': assert.equal(b.length,4);n=b.readUInt32LE();break;
    case 'modbus_read_u32': assert(b.length===6 && b[0]===3 && b[1]===4);n=b.readUInt32BE(2);break;
    case 'cbor_u32': case 'msgpack_u32':
      if(b.length===1)n=b[0];
      else {assert([2,3,5].includes(b.length));n=b.readUIntBE(1,b.length-1);}
      break;
    case 'cloudevents_u32': {
      const obj=JSON.parse(b.toString('utf8'));
      uint32(obj.data);assert.deepEqual(obj,event(obj.data,c));return obj.data;
    }
    default: throw new Error('unknown profile');
  }
  uint32(n);
  assert(b.equals(encode(p,n,c)),'canonical bytes');
  return n;
}
if(command==='encode')process.stdout.write(encode(profile,exactNumber(arg),ctx).toString('hex'));
else if(command==='decode')process.stdout.write(String(decode(profile,Buffer.from(arg,'hex'),ctx)));
else if(command==='http'){
  const url=new URL(arg);
  assert(url.protocol==='http:' && url.hostname==='127.0.0.1');
  const req=get(url,{timeout:3000},res=>{
    assert.equal(res.httpVersion,'1.1');assert.equal(res.statusCode,200);assert.equal(res.headers['content-type'],'application/json');
    const chunks=[];let total=0;
    res.on('data',chunk=>{total+=chunk.length;assert(total<=2048);chunks.push(chunk);});
    res.on('end',()=>process.stdout.write(String(decode('http_openapi_u32',Buffer.concat(chunks),[]))));
  });
  req.on('timeout',()=>req.destroy(new Error('timeout')));
  req.on('error',e=>{throw e;});
} else if(command==='post-event') {
  const url=new URL(arg);
  assert(url.protocol==='http:' && url.hostname==='127.0.0.1');
  const body=encode('cloudevents_u32',4294967295,ctx);
  const req=request(url,{method:'POST',timeout:3000,headers:{
    'Content-Type':'application/cloudevents+json','Content-Length':body.length
  }},res=>{
    assert.equal(res.httpVersion,'1.1');assert.equal(res.statusCode,204);
    res.resume();res.on('end',()=>process.stdout.write('accepted'));
  });
  req.on('timeout',()=>req.destroy(new Error('timeout')));
  req.on('error',e=>{throw e;});
  req.end(body);
} else if(command==='modbus-loopback') {
  // One fixed synthetic read request; no scanning, writes, or remote host option.
  const port=Number(arg);
  assert(Number.isInteger(port) && port>0 && port<=65535);
  const socket=createConnection({host:'127.0.0.1',port});
  const chunks=[];let total=0;
  socket.setTimeout(3000);
  socket.on('connect',()=>socket.write(Buffer.from('000100000006010300000002','hex')));
  socket.on('data',chunk=>{
    total+=chunk.length;assert(total<=13);chunks.push(chunk);
  });
  socket.on('end',()=>{
    const b=Buffer.concat(chunks);
    assert.equal(b.length,13);
    assert.equal(b.subarray(0,7).toString('hex'),'00010000000701');
    process.stdout.write(String(decode('modbus_read_u32',b.subarray(7),[])));
  });
  socket.on('timeout',()=>socket.destroy(new Error('timeout')));
  socket.on('error',e=>{throw e;});
} else throw new Error('unknown peer command');
