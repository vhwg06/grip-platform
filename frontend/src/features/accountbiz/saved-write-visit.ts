export type SavedWriteVisit={route:string;visit:number};
export type SavedRedirectReceipt<T>=SavedWriteVisit&{actor:T;message:string};
/** A route is observed as raw local hash; returning to a previous route is a new visit. */
export function createSavedWriteVisit(){
 let route:string|undefined,visit=0;
 function observe(next:string){if(next!==route){route=next;visit++}}
 return {
  observe,
  capture(raw:string):SavedWriteVisit{observe(raw);return {route:raw,visit}},
  current(ticket:SavedWriteVisit,raw:string):boolean{return ticket.route===raw&&ticket.route===route&&ticket.visit===visit}
 };
}
/** Only a currently displayed ordinary owner Saved route may use the existing owning readback. */
export function ownerSavedRoute(raw:string):boolean{
 const [path,...query]=raw.replace(/^#/,'').split('?');
 return ['/saved','/account/saved','/engagement','/engagement/saved'].includes(path)&&!new URLSearchParams(query.join('?')).has('share');
}
/** Intentional shared-copy navigation already triggers the normal owner route read. */
export function canRefreshSavedOwner(actorCurrent:boolean,ownerRoute:boolean,currentOwnerView:boolean,redirectedSharedCopy:boolean):boolean{
 return actorCurrent&&ownerRoute&&currentOwnerView&&!redirectedSharedCopy;
}
/** Only an acknowledged, deliberately chosen redirect may carry a success notice
 * to that exact next destination. Never carry an old-route error or other message. */
export function confirmedRedirectMessage<T>(receipt:SavedRedirectReceipt<T>|undefined,arrival:SavedWriteVisit,actorCurrent:boolean):string{
 return receipt&&actorCurrent&&receipt.route===arrival.route&&receipt.visit===arrival.visit?receipt.message:'';
}
