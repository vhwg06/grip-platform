import assert from 'node:assert/strict';
import test from 'node:test';
import {buyerContinuationFingerprint,createQuoteContinuationScope,matchesBuyerContinuation} from './quote-continuation.ts';

const buyer=Object.freeze({customer_name:'Fixture Buyer',email:'fixture@example.test',phone:'0123456789',
 delivery_address:'Fixture address',recipient:'Fixture Recipient',note:'Fixture note',accepted:false});

test('same reviewed draft and current route permit continuation',()=>{
 const scope=createQuoteContinuationScope(),attempt=scope.start('/checkout',buyerContinuationFingerprint(buyer,false));
 assert.equal(scope.current(attempt,'/checkout'),true);
 assert.equal(matchesBuyerContinuation(attempt,buyerContinuationFingerprint({...buyer},false)),true);
});

test('all buyer decisions are checked, not just commercial address inputs',()=>{
 const scope=createQuoteContinuationScope(),attempt=scope.start('/checkout',buyerContinuationFingerprint(buyer,false));
 for(const changes of [{customer_name:''},{email:'changed@example.test'},{phone:''},
  {delivery_address:'changed address'},{recipient:'changed recipient'},{note:'changed'},{accepted:true}]){
  assert.equal(matchesBuyerContinuation(attempt,buyerContinuationFingerprint({...buyer,...changes},false)),false);
 }
});

test('new unresolved saved-address offer invalidates draft continuation even without field change',()=>{
 const scope=createQuoteContinuationScope(),attempt=scope.start('/checkout',buyerContinuationFingerprint(buyer,false));
 assert.equal(matchesBuyerContinuation(attempt,buyerContinuationFingerprint(buyer,true)),false);
 assert.equal(matchesBuyerContinuation(attempt,buyerContinuationFingerprint(buyer,false)),true);
});

test('leaving and returning to same route cannot reuse an invalidated quote read visit',()=>{
 const scope=createQuoteContinuationScope(),key=buyerContinuationFingerprint(buyer,false);
 const attempt=scope.start('/checkout',key);
 assert.equal(scope.current(attempt,'/cart'),false);
 scope.invalidate();
 assert.equal(scope.current(attempt,'/checkout'),false);
 const revisit=scope.start('/checkout',key);
 assert.equal(scope.current(attempt,'/checkout'),false);
 assert.equal(scope.current(revisit,'/checkout'),true);
});

test('new attempt supersedes prior read even without buyer draft change',()=>{
 const scope=createQuoteContinuationScope(),key=buyerContinuationFingerprint(buyer,false);
 const first=scope.start('/checkout/payment',key),second=scope.start('/checkout/payment',key);
 assert.equal(scope.current(first,'/checkout/payment'),false);
 assert.equal(scope.current(second,'/checkout/payment'),true);
});
