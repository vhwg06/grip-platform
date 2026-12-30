export interface OrderActionAttempt {
 orderId:string;
 route:string;
 token:symbol;
}

/** An order action response belongs to one exact order and route visit.
 * Navigating away or revisiting identical route invalidates the old visit. */
export function createOrderActionScope(){
 let token: symbol|null=null;
 return {
  start(orderId:string,route:string):OrderActionAttempt{
   token=Symbol();return {orderId,route,token};
  },
  invalidate(){token=null;},
  current(attempt:OrderActionAttempt,route:string,orderId:string|undefined):boolean{
   return token===attempt.token&&route===attempt.route&&orderId===attempt.orderId;
  }
 };
}

export function matchesOrderRefresh(attempt:OrderActionAttempt,responseId:string|undefined):boolean{
 return responseId===attempt.orderId;
}

export function matchesCancellationResult(attempt:OrderActionAttempt,response:{id:string;status:string}|null|undefined):boolean{
 return matchesOrderRefresh(attempt,response?.id)&&response?.status==='cancelled';
}
