import assert from 'node:assert/strict';
import test from 'node:test';
import {checkoutShippingDiscountPresentation} from './checkout-shipping-discount.ts';

const pricing=Object.freeze({shipping_vnd:30000,shipping_discount_vnd:30000,coupon:Object.freeze({name:'Free shipping',code:'SHIP',effect:'free_shipping'}),coupon_error:null});
const presentation=(p,code='SHIP')=>checkoutShippingDiscountPresentation(true,true,p,code);
const generic='Ưu đãi giao nhận';

test('accepted exact free-shipping quote shows the original fee and separate coupon discount',()=>{
 const rows=presentation(pricing);
 assert.deepEqual(rows,{gross:30000,discount:30000,label:'Mã miễn phí vận chuyển: SHIP'});
 assert.equal(rows.gross-rows.discount,0);
 assert.equal(pricing.shipping_vnd,30000);
 assert.equal(pricing.shipping_discount_vnd,30000);
});

test('valid partial shipping reduction is shown without inventing a free-shipping coupon source',()=>{
 const p={...pricing,shipping_discount_vnd:10000};
 assert.deepEqual(presentation(p),{gross:30000,discount:10000,label:generic});
 assert.equal(presentation(p).gross-presentation(p).discount,20000);
});

test('unknown, mismatched or not-confirmed coupon attribution stays generic',()=>{
 for(const [candidate,code] of [
  [{...pricing,coupon:null},'SHIP'],
  [{...pricing,coupon:{...pricing.coupon,effect:'fixed'}},'SHIP'],
  [pricing,'OTHER'],
  [pricing,''],
  [{...pricing,coupon:{...pricing.coupon,code:' ship '}},' ship '],
  [{...pricing,coupon_error:'MINIMUM_NOT_MET'},'SHIP'],
  [{...pricing,coupon_error:undefined},'SHIP'],
  [{...pricing,coupon:{...pricing.coupon,code:42}},'SHIP'],
 ])
  assert.deepEqual(presentation(candidate,code),{gross:30000,discount:30000,label:generic});
});

test('zero, malformed, negative and excessive discount amounts never produce a breakdown',()=>{
 for(const [gross,discount] of [[30000,0],[0,0],[0,1],[-1,1],[1,-1],[30000,30001],[30000,1.5],[1.5,1],[30000,NaN],[Infinity,1],[30000,'1'],['30000',1],[30000,null],[undefined,1],[Number.MAX_SAFE_INTEGER+1,1]])
  assert.equal(presentation({...pricing,shipping_vnd:gross,shipping_discount_vnd:discount}),undefined);
});

test('pending, unbound, absent or demo quote cannot add accepted shipping discount rows',()=>{
 assert.equal(checkoutShippingDiscountPresentation(true,false,pricing,'SHIP'),undefined);
 assert.equal(checkoutShippingDiscountPresentation(true,true,undefined,'SHIP'),undefined);
 assert.equal(checkoutShippingDiscountPresentation(true,true,null,'SHIP'),undefined);
 assert.equal(checkoutShippingDiscountPresentation(false,true,pricing,'SHIP'),undefined);
 assert.equal(checkoutShippingDiscountPresentation(false,false,pricing,'SHIP'),undefined);
});
