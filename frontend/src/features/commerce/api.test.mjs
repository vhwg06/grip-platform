import test from 'node:test';
import assert from 'node:assert/strict';
import { makeOrderApi, ServiceError } from './api.ts';

const line={key:'moc', id:'moc', name:'Ghế băng Mộc', variant:'Sage',variantId:'moc-sage', price:3190000, quantity:1};
test('order API sends cookie and server-priced lines; never posts browser prices',async()=>{
  let observed;const mock=async(url,init)=>{observed={url,init};return Response.json({id:'x'});};
  const api=makeOrderApi('/api/v1/',mock);
  await api.place([line,{...line,key:'moc-alt',variantId:'moc-walnut',quantity:2}],{customer_name:' Hien ', phone:'0900000000',delivery_address:'Demo',note:''},'quote-test');
  assert.equal(observed.url,'/api/v1/orders');assert.equal(observed.init.credentials,'include');
  const b=JSON.parse(observed.init.body);assert.deepEqual(b.items,[{product_id:'moc',variant_id:'moc-sage',quantity:1},{product_id:'moc',variant_id:'moc-walnut',quantity:2}]);assert.equal(b.customer_name,'Hien');
  assert.equal(b.payment_method,'cod');
});
test('a rejected live order is never changed into mock success',async()=>{
  const api=makeOrderApi('/api/v1',async()=>Response.json({message:'Không đủ hàng'},{status:409}));
  await assert.rejects(api.place([line],{customer_name:'Hien',phone:'0900000000',delivery_address:'Demo',note:''},'quote-test'),e=>e instanceof ServiceError&&e.status===409);
});
test('same uncertain placement reuses its idempotency key; success clears intent',async()=>{
  let attempt=0;const keys=[];
  const api=makeOrderApi('/api/v1',async(_,init)=>{keys.push(init.headers['Idempotency-Key']);if(++attempt===1)throw new Error('offline');return Response.json({id:'x'});});
  const fields={customer_name:'H',phone:'0900000000',delivery_address:'Demo',note:''};
  await assert.rejects(api.place([line],fields,'quote-test'));await api.place([line],fields,'quote-test');await api.place([line],fields,'quote-test');
  assert.equal(keys[0],keys[1]);assert.notEqual(keys[1],keys[2]);
});

test('explicit handoff acknowledgement is serialized only when affirmed',async()=>{
 const requests=[];const api=makeOrderApi('/api/v1/',async(url,init)=>{requests.push(JSON.parse(init.body));return Response.json({id:'done'})});
 const fields={customer_name:'QA',phone:'0900000000',delivery_address:'QA',note:''};
 await api.place([line],fields,'reviewed','cod',undefined,true);
 await api.place([line],fields,'unreviewed','cod',undefined,false);
 assert.equal(requests[0].handoff_revalidation_accepted,true);
 assert.equal('handoff_revalidation_accepted' in requests[1],false);
});
