// Independent Node.js test peer for the synthetic uint32 binding profiles.
// No vehicle endpoints, external dependencies, or Python adapter imports.
import {get, request} from 'node:http';
import {createConnection} from 'node:net';
import {createSocket} from 'node:dgram';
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
    case 'json_u32': case 'http_openapi_u32': case 'websocket_json_u32': return Buffer.from(JSON.stringify(n));
    case 'xml_u32': return Buffer.from('<value>'+n+'</value>');
    case 'protobuf_u32': case 'avro_long_u32': {
      let x=BigInt(n)*(p==='avro_long_u32'?2n:1n), b=p==='protobuf_u32'?[8]:[];
      while(x>127n) {b.push(Number((x & 127n)|128n));x >>= 7n;}
      b.push(Number(x)); return Buffer.from(b);
    }
    case 'mqtt_publish_u32': {
      const topic=Buffer.from('oaif/synthetic/'+c[0]), payload=Buffer.from(JSON.stringify(n));
      const body=Buffer.concat([ube([],topic.length,2),topic,payload]);
      assert(body.length<128);return Buffer.concat([Buffer.from([0x30,body.length]),body]);
    }
    case 'coap_read_u32': return Buffer.concat([Buffer.from('6145123401c132ff','hex'),Buffer.from(JSON.stringify(n))]);
    case 'can_payload_u32_le': {
      const b=Buffer.alloc(4);b.writeUInt32LE(n);return b;
    }
    case 'tcp_u32_be': case 'udp_u32_be': return ube([],n,4);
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
    case 'json_u32': case 'http_openapi_u32': case 'websocket_json_u32': n=JSON.parse(b.toString('utf8'));break;
    case 'xml_u32': {
      const m=/^<value>([0-9]+)<\/value>$/.exec(b.toString('utf8'));
      assert(m);n=exactNumber(m[1]);break;
    }
    case 'protobuf_u32': case 'avro_long_u32': {
      const start=p==='protobuf_u32'?1:0;
      assert(b.length>start && b.length<=start+5 && (start===0 || b[0]===8));
      let x=0n;
      for(let i=start;i<b.length;i++){
        assert.equal(Boolean(b[i]&128), i!==b.length-1);
        x+=BigInt(b[i]&127) << BigInt((i-start)*7);
      }
      if(p==='avro_long_u32'){assert.equal(x&1n,0n);x/=2n;}
      n=Number(x);break;
    }
    case 'mqtt_publish_u32':{
      const topic=Buffer.from('oaif/synthetic/'+c[0]);
      assert(b.length>=4 && b[0]===0x30 && b[1]===b.length-2 && b.readUInt16BE(2)===topic.length);
      assert(b.subarray(4,4+topic.length).equals(topic));
      n=exactNumber(b.subarray(4+topic.length).toString('ascii'));break;
    }
    case 'coap_read_u32':
      assert(b.subarray(0,8).equals(Buffer.from('6145123401c132ff','hex')));
      n=exactNumber(b.subarray(8).toString('ascii'));break;
    case 'can_payload_u32_le': assert.equal(b.length,4);n=b.readUInt32LE();break;
    case 'tcp_u32_be': case 'udp_u32_be': assert.equal(b.length,4);n=b.readUInt32BE();break;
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
 } else if(command==='tcp-loopback'){
  const port=Number(arg), n=exactNumber(ctx[0]);
  assert(Number.isInteger(port)&&port>0&&port<=65535);
  const sock=createConnection({host:'127.0.0.1',port});
  let bytes=Buffer.alloc(0);
  sock.setTimeout(3000);
  sock.on('connect',()=>{
    const b=encode(profile,n,[]);
    // Split the frame: TCP is a stream, not a datagram boundary.
    sock.write(b.subarray(0,1));sock.end(b.subarray(1));
  });
  sock.on('data',chunk=>{bytes=Buffer.concat([bytes,chunk]);assert(bytes.length<=4);});
  sock.on('end',()=>process.stdout.write(String(decode(profile,bytes,[]))));
  sock.on('error',e=>{throw e;});
  sock.on('timeout',()=>sock.destroy(new Error('timeout')));
} else if(command==='coap-loopback'){
  const port=Number(arg);assert(Number.isInteger(port)&&port>0&&port<=65535);
  const sock=createSocket('udp4');
  const timeout=setTimeout(()=>{sock.close();throw new Error('CoAP timeout');},3000);
  sock.once('error',e=>{clearTimeout(timeout);sock.close();throw e;});
  sock.once('message',(msg,peer)=>{
    assert.equal(peer.address,'127.0.0.1');assert.equal(peer.port,port);
    process.stdout.write(String(decode(profile,msg,[])));clearTimeout(timeout);sock.close();
  });
  // Fixed localhost CON GET token/message ID and synthetic path.
  sock.send(Buffer.concat([Buffer.from('4101123401bb','hex'),Buffer.from('observation')]),port,'127.0.0.1');
} else if(command==='udp-loopback'){
  const port=Number(arg), n=exactNumber(ctx[0]);
  assert(Number.isInteger(port)&&port>0&&port<=65535);
  const sock=createSocket('udp4');
  const timeout=setTimeout(()=>{sock.close();throw new Error('UDP timeout');},3000);
  sock.once('error',e=>{clearTimeout(timeout);sock.close();throw e;});
  sock.once('message',(msg,peer)=>{
    assert.equal(peer.address,'127.0.0.1');assert.equal(peer.port,port);
    process.stdout.write(String(decode(profile,msg,[])));clearTimeout(timeout);sock.close();
  });
  sock.send(encode(profile,n,[]),port,'127.0.0.1');
} else if(command==='ws-loopback'){
  const port=Number(arg), n=exactNumber(ctx[0]);
  assert(Number.isInteger(port)&&port>0&&port<=65535);
  const socket=new WebSocket('ws://127.0.0.1:'+port+'/observation');
  const timeout=setTimeout(()=>{socket.close();throw new Error('WS timeout');},3000);
  socket.addEventListener('open',()=>socket.send(encode(profile,n,[]).toString('utf8')));
  socket.addEventListener('message',e=>{
    assert.equal(typeof e.data,'string');process.stdout.write(String(decode(profile,Buffer.from(e.data),[])));
    clearTimeout(timeout);socket.close(1000);
  });
  socket.addEventListener('error',()=>{clearTimeout(timeout);throw new Error('WS peer failed');});
} else throw new Error('unknown peer command');
