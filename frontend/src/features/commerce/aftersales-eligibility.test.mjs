import assert from 'node:assert/strict';
import test from 'node:test';
import {aftersalesEligibility,aftersalesQuantityLimit,aftersalesReasonMinimum,aftersalesReasonValid} from './aftersales-eligibility.ts';

const base={live:true,intent:'missing',orderStatus:'confirmed',canReturn:false,
 item:{line_id:'fixture-line',quantity:4},remaining:0,fulfillmentKnown:true,hasActiveFulfillment:false};

test('cancelled order cannot offer missing-item escalation even without active groups',()=>{
 for(const status of ['cancelled','canceled']){
  assert.deepEqual(aftersalesEligibility({...base,orderStatus:status}),{allowed:false,reason:'cancelled'});
  assert.deepEqual(aftersalesEligibility({...base,orderStatus:status,intent:'return',canReturn:true,remaining:2}),{allowed:false,reason:'cancelled'});
 }
});

test('missing item uses actual fulfillment result and only the supported active-group exclusion',()=>{
 assert.deepEqual(aftersalesEligibility({...base,fulfillmentKnown:false}),{allowed:false,reason:'fulfillment-unknown'});
 assert.deepEqual(aftersalesEligibility({...base,hasActiveFulfillment:true}),{allowed:false,reason:'active-fulfillment'});
 // The implemented backend permits a noncancelled order with no active
 // affected group; a completed-group prerequisite is not invented.
 assert.deepEqual(aftersalesEligibility(base),{allowed:true,reason:null});
 assert.deepEqual(aftersalesEligibility({...base,orderStatus:'delivered'}),{allowed:true,reason:null});
});

test('live new case requires identifiable purchased line while demo return remains supported',()=>{
 assert.deepEqual(aftersalesEligibility({...base,item:{quantity:4}}),{allowed:false,reason:'missing-line'});
 assert.deepEqual(aftersalesEligibility({...base,live:false,intent:'return',item:{quantity:4},orderStatus:'delivered',canReturn:true,remaining:2}),{allowed:true,reason:null});
 assert.deepEqual(aftersalesEligibility({...base,item:undefined}),{allowed:false,reason:'missing-item'});
});

test('other supported product issue intents require delivered order and unknown intent is unavailable',()=>{
 for(const intent of ['damaged','part','quality','warranty']){
  assert.deepEqual(aftersalesEligibility({...base,intent}),{allowed:false,reason:'not-delivered'});
  assert.deepEqual(aftersalesEligibility({...base,intent,orderStatus:'delivered'}),{allowed:true,reason:null});
 }
 assert.deepEqual(aftersalesEligibility({...base,intent:'unknown',orderStatus:'delivered'}),{allowed:false,reason:'unsupported'});
});

test('return eligibility follows authoritative order flag and remaining quantity; live request limit is 99',()=>{
 assert.deepEqual(aftersalesEligibility({...base,intent:'return',orderStatus:'delivered',canReturn:false,remaining:2}),{allowed:false,reason:'return-unavailable'});
 assert.deepEqual(aftersalesEligibility({...base,intent:'return',orderStatus:'delivered',canReturn:true,remaining:0}),{allowed:false,reason:'return-unavailable'});
 assert.deepEqual(aftersalesEligibility({...base,intent:'return',orderStatus:'delivered',canReturn:true,remaining:2}),{allowed:true,reason:null});
 assert.equal(aftersalesQuantityLimit('return',120,150,true),99);
 assert.equal(aftersalesQuantityLimit('return',2,4,true),2);
 assert.equal(aftersalesQuantityLimit('return',120,150,false),120);
 assert.equal(aftersalesQuantityLimit('missing',0,4,true),4);
});

test('live reason minimum uses trimmed Unicode codepoint count; demo retains one-character return',()=>{
 assert.equal(aftersalesReasonMinimum('return',true),2);
 assert.equal(aftersalesReasonMinimum('return',false),1);
 assert.equal(aftersalesReasonValid('x','return',true),false);
 assert.equal(aftersalesReasonValid(' 😀 ','return',true),false);
 assert.equal(aftersalesReasonValid(' 😀x ','return',true),true);
 assert.equal(aftersalesReasonValid('  ab  ','missing',true),true);
 assert.equal(aftersalesReasonValid('a\0b','return',true),false);
 assert.equal(aftersalesReasonValid('a'.repeat(1001),'return',true),false);
 assert.equal(aftersalesReasonValid('x','return',false),true);
});
