import test from 'node:test';
import assert from 'node:assert/strict';
import {exactSavedCartQuantity,assertSavedCartQuantityUnchanged} from '../src/features/accountbiz/saved-cart-quantity.ts';

const lines=[{id:'p',variantId:'v',quantity:2},{id:'p',variantId:'v',quantity:3},{id:'p',variantId:'other',quantity:8},{id:'other',variantId:'v',quantity:9}];
test('saved cart validation is based on the exact ProductModel and Variant quantity',()=>{
 assert.equal(exactSavedCartQuantity(lines,'p','v'),5);
 assert.equal(exactSavedCartQuantity(lines,'p','missing'),0);
 assert.doesNotThrow(()=>assertSavedCartQuantityUnchanged(5,[...lines,{id:'p',variantId:'other',quantity:2}],'p','v'));
});
test('saved cart refuses stale quantity validation after a concurrent exact-variant change',()=>{
 assert.throws(()=>assertSavedCartQuantityUnchanged(5,[...lines,{id:'p',variantId:'v',quantity:1}],'p','v'),/Giỏ hàng đã thay đổi/);
 assert.throws(()=>assertSavedCartQuantityUnchanged(5,lines.slice(1),'p','v'),/Giỏ hàng đã thay đổi/);
});
