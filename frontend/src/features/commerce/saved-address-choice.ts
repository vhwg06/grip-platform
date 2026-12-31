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

type DeliveryDraft={delivery_address:string;recipient:string};
type SavedDeliveryAddress={id:string;contact:string;address:string;primary:boolean};
const hasDeliveryInput=(draft:DeliveryDraft)=>draft.delivery_address!==''||draft.recipient!=='';

/** A saved identity must resolve to exactly one row in the current read.
 * Conflicting rows for other IDs do not invalidate an unambiguous choice. */
export function uniqueSavedDeliveryAddress<T extends {id:string}>(entries:readonly T[],id:string):T|undefined{
 if(typeof id!=='string'||!id)return;
 const matches=entries.filter(entry=>entry.id===id);
 return matches.length===1?matches[0]:undefined;
}

/** Copy primitives into the current draft, never retain or update the Account row. */
export function copySavedDeliveryAddress<T extends DeliveryDraft>(draft:T,saved:Pick<SavedDeliveryAddress,'address'|'contact'>):T{
 return {...draft,delivery_address:saved.address,recipient:saved.contact};
}

/** Checkout owns the delivery fields for the lifetime of its in-memory draft.
 * An automatic copy or any manual/explicit address choice consumes the one
 * untouched-draft opportunity; clearing both fields cannot resurrect it.
 * Keep only a boolean of intent, never saved-address/contact data or actor IDs. */
export function createCheckoutDeliveryIntent(initial:DeliveryDraft){
 let owned=hasDeliveryInput(initial);
 const observe=(draft:DeliveryDraft)=>{if(hasDeliveryInput(draft))owned=true;};
 const claim=()=>{owned=true;};
 const reset=(draft:DeliveryDraft)=>{owned=hasDeliveryInput(draft);};
 function defaultCandidate<T extends SavedDeliveryAddress>(
  draft:DeliveryDraft,method:FulfillmentInput['method'],viewerId:string|null|undefined,
  addressesOwnerId:string|null,entries:readonly T[]
 ):T|undefined{
  // An unselected method still shows delivery fields; an explicit pickup
  // does not. Skipping pickup must not consume the untouched opportunity.
  if(owned||hasDeliveryInput(draft)||method==='pickup'||!viewerId||addressesOwnerId!==viewerId)return;
  const defaults=entries.filter(entry=>entry.primary===true);
  if(defaults.length!==1)return;
  const entry=uniqueSavedDeliveryAddress(entries,defaults[0].id);
  if(!entry||typeof entry.address!=='string'||!entry.address.trim()||
     typeof entry.contact!=='string'||!entry.contact.trim())return;
  return entry;
 }
 return {observe,claim,reset,defaultCandidate};
}
