export type CheckoutAccountRead<T> =
 | {status:'ready';data:T}
 | {status:'error'};

/** One account-owned read, deliberately independent of other checkout
 * context reads. A superseded viewer/route may not publish its result. */
export async function readCheckoutAccountResource<T>(
 read:()=>Promise<T>,publish:(result:CheckoutAccountRead<T>)=>void,
 current:()=>boolean
):Promise<void>{
 if(!current())return;
 let result:CheckoutAccountRead<T>;
 try{result={status:'ready',data:await read()};}
 catch{result={status:'error'};}
 if(current())publish(result);
}
