import test from 'node:test';
import assert from 'node:assert/strict';
import {purchaseQuantityValidity} from '../src/features/storefront/purchase-quantity.ts';

test('PDP quantity guard rejects empty, zero, negative and fractional quantities',()=>{
 for(const quantity of [undefined,NaN,0,-1,1.5]){
  assert.deepEqual(purchaseQuantityValidity(quantity,99),{invalid:true,overLimit:false});
 }
});
test('PDP quantity guard permits valid integers at both inclusive bounds and blocks excess',()=>{
 for(const quantity of [1,99]){
  assert.deepEqual(purchaseQuantityValidity(quantity,99),{invalid:false,overLimit:false});
 }
 assert.deepEqual(purchaseQuantityValidity(100,99),{invalid:false,overLimit:true});
 assert.deepEqual(purchaseQuantityValidity(1,0),{invalid:false,overLimit:true});
 assert.deepEqual(purchaseQuantityValidity(1,1),{invalid:false,overLimit:false});
});
test('PDP quantity guard preserves independent invalid and over-limit reasons',()=>{
 assert.deepEqual(purchaseQuantityValidity(99.5,99),{invalid:true,overLimit:true});
 assert.deepEqual(purchaseQuantityValidity(Infinity,99),{invalid:true,overLimit:true});
 assert.deepEqual(purchaseQuantityValidity(2,99),{invalid:false,overLimit:false});
});
