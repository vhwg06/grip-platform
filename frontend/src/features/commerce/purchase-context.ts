import {writable} from 'svelte/store';

export type BusinessSource={businessId:string;businessName?:string;handoffId?:string;quotationRef?:string;returnTo?:string};
/** Shared in-memory purchase context, kept separate from cart/checkout state
 * so every ordinary cart mutation can consult the same authoritative UI lock. */
export const purchaseContext=writable<BusinessSource|null>(null);

export const HANDOFF_CART_LOCK_MESSAGE='Giỏ hàng đang giữ sản phẩm từ báo giá đã chấp nhận. Vui lòng quay về báo giá doanh nghiệp để thay đổi.';
export function ordinaryCartEditAllowed(context:BusinessSource|null):boolean{
 return !context?.handoffId;
}
export function assertOrdinaryCartEditable(context:BusinessSource|null):void{
 if(!ordinaryCartEditAllowed(context))throw Error(HANDOFF_CART_LOCK_MESSAGE);
}
export function guardOrdinaryCartEdit<T>(context:BusinessSource|null,edit:()=>T):T{
 assertOrdinaryCartEditable(context);
 return edit();
}
