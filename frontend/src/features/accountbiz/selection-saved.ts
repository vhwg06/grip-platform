import {get,writable} from 'svelte/store';
import {LIVE,api,ApiError} from './api';
import {viewer,localReturnPath} from './session';
import {savedActor,captureSavedActor,isSavedActorCurrent,verifySavedActor} from './saved-account';
import {mayApplySavedIntent,savedIntentWanted,createSavedReadGate,type SavedActorTicket} from './saved-actor-epoch';
import {canonicalCatalogEntryPath} from './return-path';
import {demoSelections,removeDemoSelection} from './cart-save';
import {saveValue} from './storage';
import type {ContinuationGuard} from './auth-continuation';
import {buildSaveIntent,parseSaveIntent,takeOwnedRestoredIntent,type ExactSaveIntent,type SaveContext} from './selection-intent';
type Selection={productId:string;variantId:string};
type DefaultList={id:string;selections:{product_id:string;variant_id:string}[]};
const pendingKey='grip:v1:pending-exact-save',restoredKey='grip:v1:restored-exact-save';
let restoredInMemory:(ExactSaveIntent&{ownerId:string})|undefined;
export const savedSelections=writable<Selection[]>([]);
let listingRefresh:{ticket:SavedActorTicket;promise:Promise<void>}|undefined;const readGate=createSavedReadGate();
savedActor.subscribe(ticket=>{readGate.invalidate();savedSelections.set([]);listingRefresh=undefined;if(!LIVE&&ticket.ownerId)savedSelections.set(get(demoSelections))});
if(!LIVE)demoSelections.subscribe(items=>{if(captureSavedActor().ownerId)savedSelections.set(items)});
const selected=(p:string,v:string)=>get(savedSelections).some(s=>s.productId===p&&s.variantId===v);

async function refreshSavedSelectionsWhile(stillCurrent:ContinuationGuard){
 if(!stillCurrent())return;const currentRead=readGate.begin(stillCurrent);
 if(!LIVE){savedSelections.set(get(viewer)?get(demoSelections):[]);return}
 try{const rows=await api<DefaultList[]>('/engagement/lists');if(!currentRead())return;savedSelections.set((rows.find(r=>r.id==='default')?.selections??[]).filter(s=>s.variant_id).map(s=>({productId:s.product_id,variantId:s.variant_id})))}
 catch(e){if(!currentRead())return;if(e instanceof ApiError&&e.status===401){savedSelections.set([]);return}throw e}
}
export async function refreshSavedSelections(){const verified=await verifySavedActor();if(verified.status!=='signed-in')return;await refreshSavedSelectionsWhile(()=>isSavedActorCurrent(verified.ticket))}
export function signInToSave(p:string,v:string,context?:SaveContext){
 const back=localReturnPath(canonicalCatalogEntryPath(location.hash.slice(1))),intent=buildSaveIntent(p,v,back,context);
 restoredInMemory=undefined;
 try{sessionStorage.removeItem(restoredKey);sessionStorage.setItem(pendingKey,JSON.stringify(intent))}catch{throw Error('Đăng nhập rồi thử lại để lưu lựa chọn này.')}
 location.hash='/account/sign-in?returnTo='+encodeURIComponent(back);
}
async function mutate(p:string,v:string,remove:boolean,stillCurrent:ContinuationGuard){
 if(!stillCurrent())return;
 if(LIVE){await api('/engagement/lists/default/items/'+encodeURIComponent(p)+'?variant_id='+encodeURIComponent(v),remove?'DELETE':'PUT');if(!stillCurrent())return;await refreshSavedSelectionsWhile(stillCurrent)}
 else if(remove)removeDemoSelection(p,v);
 else demoSelections.update(items=>{const next=items.some(x=>x.productId===p&&x.variantId===v)?items:[...items,{productId:p,variantId:v}];saveValue('grip:v1:demo-saved-selections',next);return next});
}
// Set a known state: a retry after an interrupted response must not invert a successful write.
export async function setSavedSelection(productId:string,variantId:string,wanted:boolean,ticket=captureSavedActor()):Promise<boolean>{
 if(!productId||!variantId)throw Error('Vui lòng chọn đầy đủ biến thể.');
 const current=()=>!!ticket.ownerId&&isSavedActorCurrent(ticket);if(!current())return false;
 await mutate(productId,variantId,!wanted,current);return current();
}
export function refreshListingSelections(){
 const ticket=captureSavedActor();if(listingRefresh&&isSavedActorCurrent(listingRefresh.ticket))return listingRefresh.promise;
 const promise=refreshSavedSelections().finally(()=>{if(listingRefresh?.promise===promise)listingRefresh=undefined});
 listingRefresh={ticket,promise};return promise;
}
export async function toggleSavedSelection(productId:string,variantId:string,context?:SaveContext){
 if(!productId||!variantId)throw Error('Vui lòng chọn đầy đủ biến thể.');
 const clicked=captureSavedActor(),wanted=savedIntentWanted(clicked,selected(productId,variantId)),verified=await verifySavedActor(clicked);
 if(verified.status==='stale')return;
 if(verified.status==='guest'){if(!clicked.ownerId&&wanted)signInToSave(productId,variantId,context);return;}
 if(mayApplySavedIntent(clicked,verified.ticket,wanted))await setSavedSelection(productId,variantId,wanted,verified.ticket);
}
export async function resumeSavedSelection(back:string,stillCurrent:ContinuationGuard=()=>true){
 const ticket=captureSavedActor(),ownerId=ticket.ownerId;if(!ownerId||!stillCurrent())return;
 const current=()=>stillCurrent()&&isSavedActorCurrent(ticket);
 let raw:string|null=null;
 try{raw=sessionStorage.getItem(pendingKey);sessionStorage.removeItem(pendingKey);sessionStorage.removeItem(restoredKey)}catch{return}
 restoredInMemory=undefined;
 const item=parseSaveIntent(raw,back);
 if(!item||!current())return;
 // Persist the exact reference once. Restoration only rehydrates the product UI;
 // it never repeats a Save or changes cart/checkout.
 await mutate(item.p,item.v,false,current);if(!current())return;
 const restored={...item,ownerId};restoredInMemory=restored;
 try{sessionStorage.setItem(restoredKey,JSON.stringify(restored))}catch{/* same-SPA memory fallback */}
}
export function consumeRestoredSelection(productId:string,path=location.hash.slice(1)):SaveContext&{variantId:string}|undefined{
 let raw:string|null=null;
 try{raw=sessionStorage.getItem(restoredKey)}catch{/* same-SPA memory fallback */}
 const item=raw??(restoredInMemory?JSON.stringify(restoredInMemory):null);
 const result=takeOwnedRestoredIntent(item,productId,localReturnPath(canonicalCatalogEntryPath(path)),get(viewer)?.id);
 if(result){restoredInMemory=undefined;try{sessionStorage.removeItem(restoredKey)}catch{/* ephemeral */}}
 return result;
}
