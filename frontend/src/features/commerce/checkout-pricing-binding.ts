import type {CartLine} from './domain';
import type {Pricing,QuoteSnapshot} from './checkout-state';
import {quotePurchaseLine} from './purchase-labels.ts';
import {bindCartPreviewPricing,cartPreviewPricingKey,type CartPreviewPricing} from '../storefront/cart-preview-pricing.ts';

type PriceLine=NonNullable<Pricing['lines']>[number];
const pair=(product:string,variant:string)=>JSON.stringify([product,variant]);

/** Preview prices follow submitted line order; accepted Checkout quotes are
 * sorted by resolved product/variant and reject duplicate SKU selections.
 * Bind that unique canonical projection to the cart keys before using the
 * same line arithmetic checks. Never reorder or replace the displayed quote. */
export function bindAcceptedCheckoutPricing(cart:readonly CartLine[],coupon:string,snapshot:QuoteSnapshot):CartPreviewPricing|undefined{
 const pricing=snapshot.commercial,quoted=snapshot.lines;
 if(!cart.length||!Array.isArray(quoted)||!Array.isArray(pricing?.lines)||quoted.length!==cart.length||pricing.lines.length!==cart.length)return;
 const prices=new Map<string,PriceLine>();
 for(const row of pricing.lines){
  if(!row?.product_id||!row.variant_id)return;
  const key=pair(row.product_id,row.variant_id);
  if(prices.has(key))return;
  prices.set(key,row);
 }
 const seen=new Set<string>(),resolved:CartLine[]=[],matched:PriceLine[]=[];
 for(const local of cart){
  // The existing quote contract may resolve a legacy single-variant cart;
  // it never resolves an ambiguous product or substitutes a different SKU.
  const line=quotePurchaseLine(local,quoted);
  if(!line?.variant_id||line.quantity!==local.quantity)return;
  const key=pair(line.product_id,line.variant_id),row=prices.get(key);
  if(seen.has(key)||!row||row.quantity!==line.quantity||row.base_unit_vnd!==line.unit_price_vnd)return;
  seen.add(key);resolved.push({...local,variantId:line.variant_id});matched.push(row);
 }
 const binding=bindCartPreviewPricing(resolved,coupon,{...pricing,lines:matched});
 return binding?{...binding,requestKey:cartPreviewPricingKey(cart,coupon),pricing}:undefined;
}
