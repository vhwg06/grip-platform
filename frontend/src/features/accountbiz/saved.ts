import { writable, get } from 'svelte/store';
import { LIVE, api, ApiError } from './api'; import {viewer,localReturnPath} from './session';
import {savedActor,captureSavedActor,isSavedActorCurrent,verifySavedActor} from './saved-account';
import {mayApplySavedIntent,savedIntentWanted,createSavedReadGate} from './saved-actor-epoch';
import { loadValue,saveValue } from './storage';
import type {ContinuationGuard} from './auth-continuation';
const key='grip:v1:saved-products',intentKey='grip:v1:pending-save';
const validIds=(value:unknown):value is string[]=>Array.isArray(value)&&value.length<=1000&&value.every(id=>typeof id==='string'&&id.length<150);
const readDemo=()=>loadValue(key,['moc','noma'],validIds);
export const savedIds=writable<string[]>([]);const readGate=createSavedReadGate();
savedActor.subscribe(ticket=>{readGate.invalidate();savedIds.set(!LIVE&&ticket.ownerId?readDemo():[])});
async function refreshSavedWhile(stillCurrent:ContinuationGuard){
 if(!stillCurrent())return;const currentRead=readGate.begin(stillCurrent);
 if(!LIVE){savedIds.set(get(viewer)?readDemo():[]);return;}
 try{const ids=await api<string[]>('/saved');if(!currentRead())return;if(!validIds(ids))throw new Error('Dữ liệu sản phẩm không hợp lệ.');savedIds.set(ids);}
 catch(e){if(!currentRead())return;if(e instanceof ApiError&&e.status===401)savedIds.set([]);throw e}
}
export async function refreshSaved(){const verified=await verifySavedActor();if(verified.status!=='signed-in')return;await refreshSavedWhile(()=>isSavedActorCurrent(verified.ticket))}
function requireSignIn(id:string):never {
 const back=localReturnPath(location.hash.slice(1));
 try{sessionStorage.setItem(intentKey,JSON.stringify({id,back,at:Date.now()}));}catch{/* cannot retain intent in private storage */}
 location.hash='/account/sign-in?returnTo='+encodeURIComponent(back);
 throw new ApiError(401,'Đăng nhập để lưu sản phẩm và quay lại đúng vị trí.');
}
const changing=new Set<string>();
export async function toggleSaved(id:string,desired?:boolean):Promise<boolean>{
 const clicked=captureSavedActor(),lock=clicked.generation+'|'+id;if(!id||id.length>=150||changing.has(lock)||(desired===false&&!clicked.ownerId))return false;
 const wanted=desired??savedIntentWanted(clicked,get(savedIds).includes(id));changing.add(lock);
 try{const verified=await verifySavedActor(clicked);if(verified.status==='stale')return false;
  if(verified.status==='guest'){if(!clicked.ownerId&&wanted)requireSignIn(id);return false;}
  if(!mayApplySavedIntent(clicked,verified.ticket,wanted))return false;
  const current=()=>isSavedActorCurrent(verified.ticket);await refreshSavedWhile(current);if(!current())return false;
  if(get(savedIds).includes(id)===wanted)return true;
  if(LIVE)await api<void>('/saved/'+encodeURIComponent(id),wanted?'PUT':'DELETE');
  if(!current())return false;readGate.invalidate();
  savedIds.update(ids=>wanted?[...new Set([...ids,id])].slice(-1000):ids.filter(i=>i!==id));if(!LIVE)saveValue(key,get(savedIds));return true;
 }finally{changing.delete(lock)}
}
/** Complete only the exact product explicitly requested immediately before a contextual sign-in. */
export async function resumeSave(back:string,stillCurrent:ContinuationGuard=()=>true){
 const ticket=captureSavedActor();if(!ticket.ownerId||!stillCurrent())return;
 const current=()=>stillCurrent()&&isSavedActorCurrent(ticket);
 await refreshSavedWhile(current);if(!current())return;
 let raw:string|null=null;try{raw=sessionStorage.getItem(intentKey);sessionStorage.removeItem(intentKey)}catch{return}
 if(!raw)return;
 let intent:{id?:unknown;back?:unknown;at?:unknown};try{intent=JSON.parse(raw)}catch{return}
 if(!intent||typeof intent.id!=='string'||!intent.id||intent.id.length>150||typeof intent.at!=='number'||Date.now()-intent.at>900_000||intent.back!==back)return;
 const id=intent.id;if(!current()||get(savedIds).includes(id))return;
 // A resumed Save sets membership, never toggles or requeues an uncertain acknowledged write.
 if(LIVE)await api<void>('/saved/'+encodeURIComponent(id),'PUT');
 if(!current())return;readGate.invalidate();
 savedIds.update(ids=>[...new Set([...ids,id])].slice(-1000));if(!LIVE)saveValue(key,get(savedIds));
}
