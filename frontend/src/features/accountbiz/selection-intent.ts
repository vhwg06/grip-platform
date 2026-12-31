/** Pure, bounded, route-scoped one-shot exact Save context. It never authorizes a mutation. */
export type SaveContext={quantity?:number};
export type ExactSaveIntent={p:string;v:string;back:string;at:number;quantity?:number};
const TTL_MS=15*60*1000;
function quantityOf(value:unknown):number|undefined{return typeof value==='number'&&Number.isInteger(value)&&value>=1&&value<=99?value:undefined;}
function identifier(value:unknown):value is string{return typeof value==='string'&&value.length>0&&value.length<=200;}
export function buildSaveIntent(p:string,v:string,back:string,context?:SaveContext,now=Date.now()):ExactSaveIntent{
 const quantity=quantityOf(context?.quantity);
 return {p,v,back,at:now,...(quantity===undefined?{}:{quantity})};
}
export function parseSaveIntent(raw:string|null,back:string,now=Date.now()):ExactSaveIntent|undefined{
 if(!raw)return;
 try{
  const item=JSON.parse(raw) as Partial<ExactSaveIntent>|null;
  if(!item||!identifier(item.p)||!identifier(item.v)||item.back!==back||typeof item.at!=='number'||!Number.isFinite(item.at)||item.at>now||now-item.at>TTL_MS)return;
  return buildSaveIntent(item.p,item.v,back,{quantity:item.quantity},item.at);
 }catch{return;}
}
export function takeRestoredIntent(raw:string|null,productId:string,back:string,now=Date.now()):(SaveContext&{variantId:string})|undefined{
 const item=parseSaveIntent(raw,back,now);
 if(!item||item.p!==productId)return;
 return {variantId:item.v,...(item.quantity===undefined?{}:{quantity:item.quantity})};
}

/** A restored Save acknowledgement belongs only to the authenticated account that completed it. */
export function takeOwnedRestoredIntent(raw:string|null,productId:string,back:string,ownerId:string|undefined,now=Date.now()):(SaveContext&{variantId:string})|undefined{
 if(!raw||!ownerId)return;
 try{const item=JSON.parse(raw) as {ownerId?:unknown}|null;if(!item||item.ownerId!==ownerId)return;}catch{return;}
 return takeRestoredIntent(raw,productId,back,now);
}

/** Presentation only, after the existing actor/route-owned receipt was consumed.
 * A different/missing current listing default must not inherit the previous saved state. */
export function listingSaveReceipt(receipt:unknown,currentVariantId:string|undefined):'none'|'back'|'back-other'{
 if(!receipt||typeof receipt!=='object'||!('variantId' in receipt)||!identifier(receipt.variantId))return 'none';
 return receipt.variantId===currentVariantId?'back':'back-other';
}
