import assert from 'node:assert/strict';
import test from 'node:test';
import {bindAcceptedCheckoutPricing} from './checkout-pricing-binding.ts';
import {bindCartPreviewPricing} from '../storefront/cart-preview-pricing.ts';

const cart=(key,id,variantId,quantity,price=100)=>({key,id,variantId,quantity,price});
const row=(product_id,variant_id,quantity,base_unit_vnd=100,effective_unit_vnd=100,coupon_vnd=0)=>({product_id,variant_id,quantity,base_unit_vnd,effective_unit_vnd,coupon_vnd});
const pricing=lines=>({lines,regular_merchandise_vnd:lines.reduce((n,l)=>n+l.quantity*l.base_unit_vnd,0),automatic_discount_vnd:lines.reduce((n,l)=>n+l.quantity*(l.base_unit_vnd-l.effective_unit_vnd),0),coupon_discount_vnd:lines.reduce((n,l)=>n+l.coupon_vnd,0)});
const snapshot=(rows,p=pricing(rows))=>({lines:rows.map(l=>({product_id:l.product_id,variant_id:l.variant_id,quantity:l.quantity,unit_price_vnd:l.base_unit_vnd})),commercial:p});

test('accepted canonical sorted projection binds exact cart keys in a different order',()=>{
 const a=row('a','sku-a',2,125,100,3),b=row('b','sku-b',1,200,200,1);
 const accepted=snapshot([a,b]);
 const result=bindAcceptedCheckoutPricing([cart('local-b','b','sku-b',1),cart('local-a','a','sku-a',2)],'SAVE',accepted);
 assert.equal(result.byKey.get('local-b'),b);assert.equal(result.byKey.get('local-a'),a);
 assert.equal(result.pricing,accepted.commercial);assert.deepEqual(result.pricing.lines,[a,b]);
 assert.equal(result.byKey.get('local-a').base_unit_vnd,125); // server reprice, not stale cart price
});

test('preview repeats one SKU by input order; each distinct pack line owns its coupon allocation',()=>{
 const first=row('a','sku-a',2,100,100,2),second=row('a','sku-a',2,100,100,1);
 const locals=[cart('pack-old','a','sku-a',2),cart('pack-current','a','sku-a',2)];
 const result=bindCartPreviewPricing(locals,'SAVE',pricing([first,second]));
 assert.equal(result.byKey.get('pack-old').coupon_vnd,2);assert.equal(result.byKey.get('pack-current').coupon_vnd,1);
 assert.equal(bindAcceptedCheckoutPricing(locals,'SAVE',snapshot([first,second])),undefined);
});

test('accepted line quantity or canonical base price mismatch cannot bind',()=>{
 const a=row('a','sku-a',2,125,100,3),local=cart('local-a','a','sku-a',2);
 assert.equal(bindAcceptedCheckoutPricing([{...local,quantity:3}],'SAVE',snapshot([a])),undefined);
 const altered=snapshot([a]);altered.lines[0].unit_price_vnd=999;
 assert.equal(bindAcceptedCheckoutPricing([local],'SAVE',altered),undefined);
});

test('accepted missing, extra, duplicate, or different product/variant rows cannot bind',()=>{
 const a=row('a','sku-a',1),b=row('b','sku-b',1),local=[cart('a','a','sku-a',1),cart('b','b','sku-b',1)];
 for(const rows of [[a],[a,a],[a,row('b','other',1)],[a,b,row('c','sku-c',1)]])assert.equal(bindAcceptedCheckoutPricing(local,'',snapshot(rows)),undefined);
 assert.equal(bindAcceptedCheckoutPricing(local,'',snapshot([a,b],pricing([a,a]))),undefined);
});

test('accepted aggregate amounts must reconcile to the exact bound line values',()=>{
 const a=row('a','sku-a',2,100,80,5),p=pricing([a]);p.coupon_discount_vnd=6;
 assert.equal(bindAcceptedCheckoutPricing([cart('a','a','sku-a',2)],'SAVE',snapshot([a],p)),undefined);
});

test('legacy single-variant cart only resolves an unambiguous accepted projection',()=>{
 const a=row('a','sku-a',1),legacy=cart('legacy','a',undefined,1);
 assert.equal(bindAcceptedCheckoutPricing([legacy],'',snapshot([a])).byKey.get('legacy'),a);
 const other=row('a','sku-other',1);
 assert.equal(bindAcceptedCheckoutPricing([legacy,cart('specific','a','sku-other',1)],'',snapshot([a,other])),undefined);
});
