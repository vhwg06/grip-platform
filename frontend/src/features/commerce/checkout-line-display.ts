import type {CartLine} from './domain';
import type {Pricing} from './checkout-state';

type BoundLine=Pick<NonNullable<Pricing['lines']>[number],'effective_unit_vnd'|'coupon_vnd'>;

/** Live callers supply only the exact line from the current pricing binding.
 * A cart-captured catalog price is not evidence of a resolved live line.
 * Preserve demo arithmetic, and never confuse a valid zero with missing data. */
export function checkoutLineDisplayText(
 live:boolean,line:Pick<CartLine,'price'|'quantity'>,bound:BoundLine|undefined,
 statusText:string,formatMoney:(amount:number)=>string
):string {
 if(live&&!bound)return statusText;
 const amount=bound?bound.effective_unit_vnd*line.quantity-(bound.coupon_vnd||0):line.price*line.quantity;
 return formatMoney(amount);
}
