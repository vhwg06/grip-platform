import test from 'node:test';
import assert from 'node:assert/strict';
import {bindCartPreviewPricing,cartPreviewPricingKey} from '../src/features/storefront/cart-preview-pricing.ts';

const first={key:'pack-before',id:'model',variantId:'sku',quantity:1,price:90};
const second={...first,key:'pack-current',price:100};
const row={product_id:'model',variant_id:'sku',quantity:1,base_unit_vnd:100,effective_unit_vnd:90,coupon_vnd:1};
const pricing={regular_merchandise_vnd:200,automatic_discount_vnd:20,coupon_discount_vnd:1,shipping_vnd:0,shipping_discount_vnd:0,total_vnd:179,lines:[row,{...row,coupon_vnd:0}]};

test('Repeated exact SKU/quantity with different Pack identity consumes one ordered quote row each',()=>{
 const snapshot=bindCartPreviewPricing([first,second],'CODE',pricing);
 assert.ok(snapshot);
 assert.equal(snapshot.byKey.get(first.key).coupon_vnd,1);
 assert.equal(snapshot.byKey.get(second.key).coupon_vnd,0);
 assert.equal(snapshot.byKey.get(first.key).base_unit_vnd,100,'current quoted base can differ from old cart base');
 assert.equal([second,first].map(l=>snapshot.byKey.get(l.key)).reduce((sum,v)=>sum+v.effective_unit_vnd*v.quantity-v.coupon_vnd,0),179);
 assert.equal(snapshot.requestKey,cartPreviewPricingKey([first,second],'CODE'));
});

test('Current preview snapshot identity changes with cart keys, order, quantity, price or coupon',()=>{
 const key=cartPreviewPricingKey([first,second],'CODE');
 for(const [rows,coupon] of [
  [[second,first],'CODE'],
  [[{...first,key:'different-pack'},second],'CODE'],
  [[{...first,quantity:2},second],'CODE'],
  [[{...first,price:99},second],'CODE'],
  [[first,second],'OTHER']
 ])assert.notEqual(cartPreviewPricingKey(rows,coupon),key);
});

test('Incomplete, mismatched or duplicate local identity is never presented as confirmed pricing',()=>{
 assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,lines:[row]}),undefined);
 assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,lines:[{...row,variant_id:'other'},pricing.lines[1]]}),undefined);
 assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,lines:[{...row,product_id:'other'},pricing.lines[1]]}),undefined);
 assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,lines:[{...row,quantity:2},pricing.lines[1]]}),undefined);
 assert.equal(bindCartPreviewPricing([first,{...second,key:first.key}],'CODE',pricing),undefined);
 assert.equal(bindCartPreviewPricing([{...first,variantId:undefined},second],'CODE',pricing),undefined);
 assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,lines:undefined}),undefined);
});

test('Invalid line arithmetic or aggregate cannot displace regular Cart fallback',()=>{
 for(const patch of [{effective_unit_vnd:110},{coupon_vnd:91},{base_unit_vnd:Infinity},{coupon_vnd:-1},{effective_unit_vnd:90.5}]){
  assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,lines:[{...row,...patch},pricing.lines[1]]}),undefined);
 }
 for(const patch of [{regular_merchandise_vnd:199},{automatic_discount_vnd:21},{coupon_discount_vnd:2}]){
  assert.equal(bindCartPreviewPricing([first,second],'CODE',{...pricing,...patch}),undefined);
 }
});
