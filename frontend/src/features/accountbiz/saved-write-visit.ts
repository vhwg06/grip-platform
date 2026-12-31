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

export type SavedNameAction={kind:'create'}|{kind:'copy';share:string}|{kind:'rename';id:string};
type NameActionContext={ownerId:string|undefined;ownerRoute:boolean;share:string|null;remoteReady:boolean;selectedId:string;linked:{id:string;is_default:boolean}|undefined;ownedIds:readonly string[]};
/** A naming form belongs to one explicit existing action, never a fallback PATCH or no-op acknowledgement. */
export function savedNameAction(mode:string,context:NameActionContext):SavedNameAction|undefined{
 if(!context.ownerId)return;
 if(mode==='create'&&context.ownerRoute&&!context.share)return {kind:'create'};
 if(mode==='copy'&&!context.ownerRoute&&context.share&&context.remoteReady)return {kind:'copy',share:context.share};
 if(mode==='rename'&&context.ownerRoute&&!context.share&&context.linked&&!context.linked.is_default&&context.linked.id===context.selectedId&&context.ownedIds.includes(context.linked.id))return {kind:'rename',id:context.linked.id};
}
export function sameSavedNameAction(a:SavedNameAction,b:SavedNameAction):boolean{
 return a.kind==='create'&&b.kind==='create'||a.kind==='copy'&&b.kind==='copy'&&a.share===b.share||a.kind==='rename'&&b.kind==='rename'&&a.id===b.id;
}
