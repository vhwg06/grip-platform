import type {FulfillmentInput} from './checkout-state';

export const SAVED_ADDRESS_DECISION_REQUIRED='Vui lòng dùng địa chỉ đã chọn hoặc giữ thông tin hiện tại trước khi tiếp tục.';

/** Choosing a saved entry is a copy into Checkout, never a change to Account.
 * Require explicit replacement when the active draft already differs. */
export function savedAddressNeedsConfirmation(
 draft:{delivery_address:string;recipient:string},
 saved:{address:string;contact:string}
):boolean{
 return Boolean((draft.delivery_address.trim()&&draft.delivery_address!==saved.address)||
  (draft.recipient.trim()&&draft.recipient!==saved.contact));
}

/** The explicit choice must be resolved before advancing delivery checkout.
 * Pickup does not require the pending delivery address. */
export function savedAddressChoicePending(offeredId:string,method:FulfillmentInput['method']):boolean{
 return Boolean(offeredId&&method!=='pickup');
}
