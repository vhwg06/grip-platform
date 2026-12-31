import assert from 'node:assert/strict';
import test from 'node:test';
import {makeOrderApi,ServiceError} from '../src/features/commerce/api.ts';
import {assemblyConsentKey} from '../src/features/commerce/assembly-consent.ts';

// Injected transport exclusively; these are adapter contract tests, not a
// live quote, placement, payment, download, or independent UI observation.
const line=(key,id,variantId,quantity)=>({key,id,variantId,quantity,price:999999,name:'Synthetic',variant:'choice',pack:'Pack 6',packDetails:{reference_id:'pack',name:'Pack 6',selling_unit:'pack',base_unit:'piece',quantity:6}});
const f={zone:'region',option_id:'delivery',method:'delivery',slot:'2027-01-10',assembly_lines:[],assembly_unit_fee_vnd:null,assembly_consent_key:null,alternate_collector:''};

test('promotion preview sends ordered selling-unit identity only, not local Pack or price metadata',async()=>{
 const rows=[line('old-pack','a','sku',2),line('current-pack','a','sku',2),line('other','b','sku2',1)];
 const result={lines:[{coupon_vnd:2},{coupon_vnd:1},{coupon_vnd:0}],total_vnd:100};
 const api=makeOrderApi('/mock/',async(url,init)=>{
  assert.equal(url,'/mock/promotions/quote');assert.equal(init.method,'POST');
  assert.deepEqual(JSON.parse(init.body),{items:[{product_id:'a',variant_id:'sku',quantity:2},{product_id:'a',variant_id:'sku',quantity:2},{product_id:'b',variant_id:'sku2',quantity:1}],coupon_code:'SAVE'});
  return Response.json(result);
 });
 assert.deepEqual(await api.price(rows,'SAVE'),result);
});

test('Checkout quote sends selected service and current explicit assembly consent, with no client totals',async()=>{
 const rows=[line('local-a','a','sku',3)];
 const selected={...f,assembly_lines:[{product_id:'a',variant_id:'sku',quantity:2}],assembly_unit_fee_vnd:50};
 selected.assembly_consent_key=assemblyConsentKey(selected,rows);
 assert.ok(selected.assembly_consent_key);
 const response={id:'synthetic-quote',snapshot:{total_vnd:1000}};
 const api=makeOrderApi('/mock',async(url,init)=>{
  assert.equal(url,'/mock/checkout/quote');assert.equal(init.method,'POST');
  assert.deepEqual(JSON.parse(init.body),{items:[{product_id:'a',variant_id:'sku',quantity:3}],zone:'region',option_id:'delivery',slot:'2027-01-10',assembly_lines:selected.assembly_lines,assembly_consent:true,alternate_collector:null,coupon_code:null,business_id:null,handoff_id:null});
  return Response.json(response);
 });
 assert.deepEqual(await api.quote(rows,selected,'',null),response);
});

test('a failed read exposes canonical conflict or connection error; no hidden retry or local price substitution',async()=>{
 let calls=0;
 const api=makeOrderApi('/mock',async()=>{calls++;if(calls===1)return Response.json({error:'Lịch đã thay đổi.'},{status:409});throw Error('fixture offline');});
 const rows=[line('a','a','sku',1)];
 await assert.rejects(api.quote(rows,f,'',null),e=>e instanceof ServiceError&&e.status===409&&e.message==='Lịch đã thay đổi.');
 assert.equal(calls,1);
 await assert.rejects(api.price(rows,''),e=>e instanceof ServiceError&&e.status===0);
 assert.equal(calls,2);
});

test('receipt read preserves historical transaction facts without Catalog re-resolution',async()=>{
 const historical={kind:'order_confirmation',reference:'SYNTHETIC',issued_at:'2026-12-01T00:00:00Z',currency:'VND',items:[{product_id:'a',name:'Original title',quantity:3,unit_price_vnd:100}],total_vnd:255,note:'Confirmation only'};
 const calls=[];
 const api=makeOrderApi('/mock',async(url,init)=>{calls.push([url,init.method]);return Response.json(historical)});
 assert.deepEqual(await api.receipt('order ref'),historical);
 assert.deepEqual(calls,[['/mock/orders/order%20ref/receipt','GET']]);
});
