const intents=['return','damaged','missing','part','quality','warranty'] as const;
type AftersalesIntent=typeof intents[number];

export interface AftersalesSubmission{
 actorId:string|null;orderId:string;lineId:string;intent:AftersalesIntent;quantity:number;reason:string;
}

/** Exact form intent; actor identity is a UI context marker, not authorization. */
export function captureAftersalesSubmission(
 actorId:string|null,orderId:string|undefined,lineId:string|undefined,intent:string,quantity:number,reason:string
):AftersalesSubmission|null{
 if(!orderId||!lineId||!intents.includes(intent as AftersalesIntent)||!Number.isSafeInteger(quantity)||quantity<1)return null;
 return {actorId,orderId,lineId,intent:intent as AftersalesIntent,quantity,reason};
}
export function matchesAftersalesDraft(expected:AftersalesSubmission,current:AftersalesSubmission|null):boolean{
 return !!current&&current.actorId===expected.actorId&&current.orderId===expected.orderId&&current.lineId===expected.lineId&&
  current.intent===expected.intent&&current.quantity===expected.quantity&&current.reason===expected.reason;
}

/** New returns and support cases are returned with captured source order,
 * exact line and quantity. Support additionally has an intent field. */
export function matchesAftersalesResponse(
 expected:AftersalesSubmission,
 result:{id:string;order_id:string;line_id?:string;quantity?:number;intent?:string}|null|undefined
):boolean{
 if(typeof result?.id!=='string'||!result.id.trim()||result.order_id!==expected.orderId||
  result.line_id!==expected.lineId||result.quantity!==expected.quantity)return false;
 return expected.intent==='return'?result.intent===undefined:result.intent===expected.intent;
}
