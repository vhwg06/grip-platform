import {writable} from 'svelte/store';
import {viewer,refreshViewerIfCurrent} from './session';
import {createSavedActorEpoch,type SavedActorTicket} from './saved-actor-epoch';
const tracker=createSavedActorEpoch();
export const savedActor=writable<SavedActorTicket>(tracker.capture());
viewer.subscribe(person=>{if(tracker.observe(person?.id))savedActor.set(tracker.capture())});
export const captureSavedActor=()=>tracker.capture();
export const isSavedActorCurrent=(ticket:SavedActorTicket)=>tracker.current(ticket);
type VerifiedActor={status:'signed-in'|'guest';ticket:SavedActorTicket}|{status:'stale'};
/** Verify identity before a private cache read or user action, without publishing a stale /me response. */
export async function verifySavedActor(start=captureSavedActor()):Promise<VerifiedActor>{
 const person=await refreshViewerIfCurrent(()=>isSavedActorCurrent(start));
 if(person===undefined)return {status:'stale'};
 const ticket=captureSavedActor();
 if(!person)return ticket.ownerId?{status:'stale'}:{status:'guest',ticket};
 return ticket.ownerId===person.id?{status:'signed-in',ticket}:{status:'stale'};
}
