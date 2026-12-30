export type SavedActorTicket={ownerId:string|undefined;generation:number};
export function createSavedActorEpoch(){
 let ownerId:string|undefined,generation=0;
 return {
  observe(next:string|undefined){if(next===ownerId)return false;ownerId=next;generation++;return true;},
  capture():SavedActorTicket{return {ownerId,generation}},
  current(ticket:SavedActorTicket){return ticket.ownerId===ownerId&&ticket.generation===generation}
 };
}
/** A guest click is always positive Save; only an existing account may intend removal. */
export function savedIntentWanted(ticket:SavedActorTicket,marked:boolean):boolean{return ticket.ownerId?!marked:true;}
/** Never transfer an existing account's Save/remove decision to another account or generation. */
export function mayApplySavedIntent(clicked:SavedActorTicket,confirmed:SavedActorTicket,wanted:boolean):boolean{
 if(!confirmed.ownerId)return false;
 return clicked.ownerId?clicked.ownerId===confirmed.ownerId&&clicked.generation===confirmed.generation:wanted;
}

/** A newer cache read or actor change invalidates an older in-flight read, even for the same account. */
export function createSavedReadGate(){
 let latest=0;
 return {begin(stillCurrent:()=>boolean){const request=++latest;return ()=>request===latest&&stillCurrent()},invalidate(){latest++}};
}
