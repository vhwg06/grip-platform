import assert from 'node:assert/strict';
import test from 'node:test';
import {readCheckoutAccountResource} from './checkout-account-read.ts';
const active=()=>true;

function deferred(){
 let resolve,reject;
 const promise=new Promise((ok,fail)=>{resolve=ok;reject=fail});
 return {promise,resolve,reject};
}

test('failed business context read does not hide successful reusable addresses',async()=>{
 const businesses=[],addresses=[];
 await Promise.all([
  readCheckoutAccountResource(async()=>{throw Error('business unavailable')},r=>businesses.push(r),active),
  readCheckoutAccountResource(async()=>[{id:'address-fixture',primary:true}],r=>addresses.push(r),active)
 ]);
 assert.deepEqual(businesses,[{status:'error'}]);
 assert.deepEqual(addresses,[{status:'ready',data:[{id:'address-fixture',primary:true}]}]);
});

test('failed address read does not hide available business contexts',async()=>{
 const businesses=[],addresses=[];
 await Promise.all([
  readCheckoutAccountResource(async()=>[{id:'business-fixture',status:'active'}],r=>businesses.push(r),active),
  readCheckoutAccountResource(async()=>{throw Error('addresses unavailable')},r=>addresses.push(r),active)
 ]);
 assert.deepEqual(addresses,[{status:'error'}]);
 assert.deepEqual(businesses,[{status:'ready',data:[{id:'business-fixture',status:'active'}]}]);
});

test('one slow resource does not delay the other resource publication',async()=>{
 const slow=deferred(),businesses=[],addresses=[];
 const pending=readCheckoutAccountResource(()=>slow.promise,r=>businesses.push(r),active);
 await readCheckoutAccountResource(async()=>[],r=>addresses.push(r),active);
 assert.deepEqual(addresses,[{status:'ready',data:[]}]);
 assert.deepEqual(businesses,[]);
 slow.resolve([]);
 await pending;
 assert.deepEqual(businesses,[{status:'ready',data:[]}]);
});

test('superseded resource does not publish obsolete success or failure',async()=>{
 for(const reject of [false,true]){
  const request=deferred(),results=[];
  let current=true;
  const pending=readCheckoutAccountResource(()=>request.promise,r=>results.push(r),()=>current);
  current=false;
  if(reject)request.reject(Error('late failure'));else request.resolve(['obsolete']);
  await pending;
  assert.deepEqual(results,[]);
 }
});

test('resource retry after failure can publish success without touching another resource',async()=>{
 const results=[];
 await readCheckoutAccountResource(async()=>{throw Error('unavailable')},r=>results.push(r),active);
 await readCheckoutAccountResource(async()=>['recovered'],r=>results.push(r),active);
 assert.deepEqual(results,[{status:'error'},{status:'ready',data:['recovered']}]);
});
