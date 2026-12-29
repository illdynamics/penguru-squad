import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
let cancelled, seen;
const nodes = {select:{},button:{},p:{}};
const context = {document:{getElementById:()=>({prepend(){}}),createElement:()=>({querySelector:k=>nodes[k]})},
  localStorage:{getItem:()=> 'small'},setInterval(){},routeFor:()=> 'CHAT'};
vm.runInNewContext(readFileSync('android/local/inference.js','utf8'),context);
const engine = context.withGguf({call:async()=>({rules:true})},{enabled:true},{
  available:()=>true, details:()=>'', start:(id,route,text,tiny)=>{seen=[route,text,tiny];return ''},
  poll:()=>JSON.stringify({status:'generating',output:'A'}),cancel:id=>{cancelled=id}
});
assert.ok((await engine.call('submit',{text:'battery',route_override:'SYSTEM'})).rules);
const first = await engine.call('submit',{text:'example',route_override:'CODE'});
assert.deepEqual(seen,['CODE','example',true]);
assert.equal((await engine.call('get',first)).request.output,'A');
assert.equal((await engine.call('submit',{text:'other'})).error,'busy');
await engine.call('cancel',first);
assert.equal(cancelled,first.request_id);
await engine.call('clear_all');
nodes.select.value='rules';
assert.ok((await engine.call('submit',{text:'hi'})).rules);
console.log('Android offline engine selection, streaming, cancellation and rule preservation PASS');
