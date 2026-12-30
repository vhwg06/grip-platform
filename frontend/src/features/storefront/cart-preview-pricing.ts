import type {CartLine} from '../commerce/domain';
import type {Pricing} from '../commerce/checkout-state';

type Line=Pick<CartLine,'key'|'id'|'variantId'|'quantity'|'price'>;
type QuoteLine=NonNullable<Pricing['lines']>[number];
export type CartPreviewPricing={requestKey:string;pricing:Pricing;byKey:ReadonlyMap<string,QuoteLine>};

export function cartPreviewPricingKey(lines:readonly Line[],coupon:string):string{
 return JSON.stringify([coupon,lines.map(l=>[l.key,l.id,l.variantId??null,l.quantity,l.price])]);
}
const money=(amount:unknown):amount is number=>typeof amount==='number'&&Number.isSafeInteger(amount)&&amount>=0;

/** The pricing endpoint emits one row in request order. Bind each response row to its
 * exact local cart-line key, never reuse a first match for repeated SKU/quantity rows. */
export function bindCartPreviewPricing(lines:readonly Line[],coupon:string,pricing:Pricing):CartPreviewPricing|undefined{
 if(!lines.length||!pricing||!Array.isArray(pricing.lines)||pricing.lines.length!==lines.length)return;
 const byKey=new Map<string,QuoteLine>();let regular=0,automatic=0,coupons=0;
 for(let i=0;i<lines.length;i++){
  const requested=lines[i],quoted=pricing.lines[i];
  if(!requested.key||byKey.has(requested.key)||!requested.variantId||!Number.isSafeInteger(requested.quantity)||requested.quantity<1||
     !quoted||quoted.product_id!==requested.id||quoted.variant_id!==requested.variantId||quoted.quantity!==requested.quantity||
     !money(quoted.base_unit_vnd)||!money(quoted.effective_unit_vnd)||quoted.effective_unit_vnd>quoted.base_unit_vnd)return;
  const lineBase=quoted.base_unit_vnd*quoted.quantity,lineEffective=quoted.effective_unit_vnd*quoted.quantity,couponAmount=quoted.coupon_vnd??0;
  if(!money(lineBase)||!money(lineEffective)||!money(couponAmount)||couponAmount>lineEffective)return;
  regular+=lineBase;automatic+=lineBase-lineEffective;coupons+=couponAmount;
  if(!money(regular)||!money(automatic)||!money(coupons))return;
  byKey.set(requested.key,quoted);
 }
 if(regular!==pricing.regular_merchandise_vnd||automatic!==pricing.automatic_discount_vnd||coupons!==pricing.coupon_discount_vnd)return;
 return {requestKey:cartPreviewPricingKey(lines,coupon),pricing,byKey};
}
