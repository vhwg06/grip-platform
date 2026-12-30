type BuyerDraft = {
 customer_name:string;email:string;phone:string;delivery_address:string;
 recipient:string;note:string;accepted:boolean;
};

/** Only in-memory continuation evidence. It is not a commercial quote key,
 * not persisted, and never sent to a service. */
export function buyerContinuationFingerprint(draft:BuyerDraft,addressChoicePending:boolean):string{
 return JSON.stringify([draft.customer_name,draft.email,draft.phone,draft.delivery_address,
  draft.recipient,draft.note,draft.accepted,addressChoicePending]);
}

export interface QuoteContinuationAttempt{
 token:symbol;route:string;buyer:string;
}

/** A quote read may advance only the Checkout visit and reviewed buyer
 * decisions that started it, not a later return to the same route. */
export function createQuoteContinuationScope(){
 let active:symbol|null=null;
 return {
  start(route:string,buyer:string):QuoteContinuationAttempt{
   active=Symbol();return {token:active,route,buyer};
  },
  invalidate(){active=null;},
  current(attempt:QuoteContinuationAttempt,route:string):boolean{
   return active===attempt.token&&attempt.route===route;
  }
 };
}
export function matchesBuyerContinuation(attempt:QuoteContinuationAttempt,buyer:string):boolean{
 return attempt.buyer===buyer;
}
