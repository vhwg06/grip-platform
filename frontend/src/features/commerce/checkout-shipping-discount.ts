import type {Pricing} from './checkout-state';

type ShippingPricing=Pick<Pricing,'shipping_vnd'|'shipping_discount_vnd'|'coupon'|'coupon_error'>;

/** Accepted, currently bound live pricing is the only source of a shipping
 * discount breakdown. This is presentation, not a new payable calculation. */
export function checkoutShippingDiscountPresentation(
 live:boolean,accepted:boolean,pricing:ShippingPricing|null|undefined,currentCouponCode:string
):{gross:number;discount:number;label:string}|undefined {
 if(!live||!accepted||!pricing)return;
 const gross=pricing.shipping_vnd,discount=pricing.shipping_discount_vnd;
 if(!Number.isSafeInteger(gross)||!Number.isSafeInteger(discount)||discount<=0||gross<discount)return;
 const code=pricing.coupon?.code;
 // The implemented free-shipping coupon covers the entire selected fee.
 // Attribute it only when its exact accepted code and effect are witnessed.
 const canonicalShippingCoupon=discount===gross&&pricing.coupon?.effect==='free_shipping'&&
  pricing.coupon_error===null&&typeof code==='string'&&code.length>0&&code.length<=60&&
  code===code.trim().toUpperCase()&&code===currentCouponCode;
 return {gross,discount,label:canonicalShippingCoupon?'Mã miễn phí vận chuyển: '+code:'Ưu đãi giao nhận'};
}
