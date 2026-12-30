/** A placement response may bridge directly to its success screen once.
 * This is component-local display continuity, never an ownership decision:
 * subsequent visits must read the canonical order through its normal API. */
export function createPlacementReceiptHandoff<T extends {id:string}>(){
 let pending:{receipt:T;actorId:string|null}|null=null;
 return {
  remember(receipt:T,actorId:string|null){pending={receipt,actorId};},
  take(orderId:string,actorId:string|null):T|null{
   const next=pending;
   pending=null;
   return next?.receipt.id===orderId&&next.actorId===actorId?next.receipt:null;
  },
  clear(){pending=null;}
 };
}
