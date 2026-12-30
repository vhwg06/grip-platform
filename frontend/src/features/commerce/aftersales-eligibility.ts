export type AftersalesBlockReason='missing-item'|'cancelled'|'missing-line'|'return-unavailable'|'fulfillment-unknown'|'active-fulfillment'|'not-delivered'|'unsupported';
export type AftersalesEligibility={allowed:true;reason:null}|{allowed:false;reason:AftersalesBlockReason};

interface EligibilityInput {
 live:boolean;intent:string;orderStatus:string|undefined;canReturn:boolean|undefined;
 item:{line_id?:string;quantity:number}|undefined;remaining:number;
 fulfillmentKnown:boolean;hasActiveFulfillment:boolean;
}

/** Project existing server-supported constraints onto the current UI.
 * The server still revalidates every submitted request. */
export function aftersalesEligibility(input:EligibilityInput):AftersalesEligibility{
 const deny=(reason:AftersalesBlockReason):AftersalesEligibility=>({allowed:false,reason});
 const allow:AftersalesEligibility={allowed:true,reason:null};
 if(!input.orderStatus||!input.item||input.item.quantity<1)return deny('missing-item');
 if(input.orderStatus==='cancelled'||input.orderStatus==='canceled')return deny('cancelled');
 if(input.live&&!input.item.line_id)return deny('missing-line');
 if(input.intent==='return')return input.canReturn&&input.remaining>0?allow:deny('return-unavailable');
 if(!input.live)return deny('unsupported');
 if(input.intent==='missing'){
  if(!input.fulfillmentKnown)return deny('fulfillment-unknown');
  return input.hasActiveFulfillment?deny('active-fulfillment'):allow;
 }
 if(['damaged','part','quality','warranty'].includes(input.intent)){
  return input.orderStatus==='delivered'?allow:deny('not-delivered');
 }
 return deny('unsupported');
}

export function aftersalesQuantityLimit(intent:string,remaining:number,itemQuantity:number,live:boolean):number{
 return intent==='return'?(live?Math.min(remaining,99):remaining):itemQuantity;
}

export function aftersalesReasonMinimum(intent:string,live:boolean):number{
 return live||intent!=='return'?2:1;
}

export function aftersalesReasonValid(reason:string,intent:string,live:boolean):boolean{
 const count=Array.from(reason.trim()).length;
 return count>=aftersalesReasonMinimum(intent,live)&&count<=(live?1000:500)&&(!live||!reason.includes('\0'));
}
