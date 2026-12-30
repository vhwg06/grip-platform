import {get,writable} from 'svelte/store';
import {LIVE,api,ApiError} from './api';
import {viewer,refreshViewer,localReturnPath} from './session';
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
if(!LIVE)demoSelections.subscribe(items=>savedSelections.set(items));
const selected=(p:string,v:string)=>get(savedSelections).some(s=>s.productId===p&&s.variantId===v);

async function refreshSavedSelectionsWhile(stillCurrent:ContinuationGuard){
 if(!stillCurrent())return;
 if(!LIVE){savedSelections.set(get(viewer)?get(demoSelections):[]);return}
 try{const rows=await api<DefaultList[]>('/engagement/lists');if(!stillCurrent())return;savedSelections.set((rows.find(r=>r.id==='default')?.selections??[]).filter(s=>s.variant_id).map(s=>({productId:s.product_id,variantId:s.variant_id})))}
 catch(e){if(!stillCurrent())return;if(e instanceof ApiError&&e.status===401){savedSelections.set([]);return}throw e}
}
export async function refreshSavedSelections(){return refreshSavedSelectionsWhile(()=>true)}
export function signInToSave(p:string,v:string,context?:SaveContext){
 const back=localReturnPath(canonicalCatalogEntryPath(location.hash.slice(1))),intent=buildSaveIntent(p,v,back,context);
 restoredInMemory=undefined;
 try{sessionStorage.removeItem(restoredKey);sessionStorage.setItem(pendingKey,JSON.stringify(intent))}catch{throw Error('Đăng nhập rồi thử lại để lưu lựa chọn này.')}
 location.hash='/account/sign-in?returnTo='+encodeURIComponent(back);
}
async function mutate(p:string,v:string,remove:boolean,stillCurrent:ContinuationGuard=()=>true){
 if(!stillCurrent())return;
 if(LIVE){await api('/engagement/lists/default/items/'+encodeURIComponent(p)+'?variant_id='+encodeURIComponent(v),remove?'DELETE':'PUT');if(!stillCurrent())return;await refreshSavedSelectionsWhile(stillCurrent)}
 else if(remove)removeDemoSelection(p,v);
 else demoSelections.update(items=>{const next=items.some(x=>x.productId===p&&x.variantId===v)?items:[...items,{productId:p,variantId:v}];saveValue('grip:v1:demo-saved-selections',next);return next});
}
// Set a known state: a retry after an interrupted response must not invert a successful write.
export async function setSavedSelection(productId:string,variantId:string,wanted:boolean){
 if(!productId||!variantId)throw Error('Vui lòng chọn đầy đủ biến thể.');
 await mutate(productId,variantId,!wanted);
}
let listingRefresh:Promise<void>|undefined;
export function refreshListingSelections(){
 return listingRefresh??=(refreshSavedSelections().finally(()=>{listingRefresh=undefined}));
}
export async function toggleSavedSelection(productId:string,variantId:string,context?:SaveContext){
 if(!productId||!variantId)throw Error('Vui lòng chọn đầy đủ biến thể.');
 try{if(!await refreshViewer()){signInToSave(productId,variantId,context);return};await refreshSavedSelections();await mutate(productId,variantId,selected(productId,variantId));}
 catch(e){if(e instanceof ApiError&&e.status===401){signInToSave(productId,variantId,context);return}throw e}
}
export async function resumeSavedSelection(back:string,stillCurrent:ContinuationGuard=()=>true){
 const ownerId=get(viewer)?.id;if(!ownerId||!stillCurrent())return;
 const current=()=>stillCurrent()&&get(viewer)?.id===ownerId;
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
