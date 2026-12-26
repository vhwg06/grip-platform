import type {Accepted} from './checkout-state';
/** Acceptance is explicit and tied to the currently reviewed immutable quote. */
export function handoffRevalidationAccepted(quote:Accepted|null,acknowledgedId:string|null):boolean{
 return !!quote&&quote.snapshot.handoff?.revalidation_required===true&&acknowledgedId===quote.id;
}
export function handoffReviewCanPlace(quote:Accepted|null,acknowledgedId:string|null):boolean{
 return !!quote&&(!quote.snapshot.handoff?.revalidation_required||handoffRevalidationAccepted(quote,acknowledgedId));
}
/** Only an internal accepted Business Solutions request route may be reused. */
export function handoffReturnPath(value?:string):string{
 return typeof value==='string'&&/^\/business\/request\/[A-Za-z0-9_-]+$/.test(value)?value:'/business';
}
