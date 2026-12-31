import {derived,get,writable} from 'svelte/store';
import {addToCart,cartLines} from '../commerce/cart';
import {MAX_QUANTITY,lineKey,type ProductSelection,type PackDetails} from '../commerce/domain';
import {advisoryMessage,cartEligibility,checkConfiguration,getCatalogDetail,type Advisory} from './repository';
import type {CatalogVariant} from './catalog';
import {addIntentKey,pendingIntentMatches,currentSingleVariant,directAddProjectionChanged,canRetryPendingAdd,createCardProjectionInvalidation,purchaseProjectionStatus,localCartPreviewForOwner,detachedSuccessAllowed} from './purchase-confirmation';

/** An explicit click owns this immutable exact selection. The SPA may navigate
 * while validation is underway; only the intent manager writes the cart. */
export interface AddIntent {
 productId:string; variantId:string; slug:string; name:string; price:number; quantity:number;
 configuration:string; variant?:string; image?:string; pack?:string; packDetails?:PackDetails|null;
 snapshot?:Pick<CatalogVariant,'sku'|'label'|'finish'|'size'>;
 live:boolean; dimensions?:Record<string,unknown>; requireSingle?:boolean;
}
export interface PendingAdd {
 id:string; name:string; variantId:string; configuration:string; quantity:number; slug:string;
 phase:'pending'|'failed'; message:string; locallyPresented:boolean; requiresReload?:boolean;
}
export type AddResult = {ok:true;message:string;advisory?:Advisory}|{ok:false;message:string;advisory?:Advisory;requiresReload?:boolean};
/** One local canonical preview, opened only after an actual committed Add.
 * Detached Add keeps the existing navigation-safe feedback path. */
export type LocalCartPreview={key:string;productId:string;variantId:string;quantity:number;route:string};
export const localCartPreview=writable<LocalCartPreview|null>(null);
export const closeCartPreview=()=>localCartPreview.set(null);
export const closeCartPreviewForRoute=(route:string)=>localCartPreview.update(preview=>preview?.route===route?null:preview);
const rows=writable<PendingAdd[]>([]);
const cardInvalidation=createCardProjectionInvalidation(),cardInvalidationRevision=writable(0);
export const cardProjectionInvalidationRevision=derived(cardInvalidationRevision,v=>v);
export const cardProjectionRequiresReload=cardInvalidation.requiresReload;
export function invalidateCardProjection(projection:object){if(!cardInvalidation.requiresReload(projection)){cardInvalidation.invalidate(projection);cardInvalidationRevision.update(v=>v+1)}}
export const pendingAdds=derived(rows,r=>r);
export const hasPendingAdds=derived(rows,r=>r.some(x=>x.phase==='pending'));
/** Completed cart mutations are feedback only, never unresolved purchase state. */
export type DetachedAddSuccess=Omit<PendingAdd,'phase'> & {phase:'success'};
const successes=writable<DetachedAddSuccess[]>([]);
export const detachedAddSuccesses=derived(successes,all=>all);
const successTimers=new Map<string,ReturnType<typeof setTimeout>>();
export function dismissDetachedSuccess(id:string){
 const timer=successTimers.get(id);if(timer!==undefined)clearTimeout(timer);successTimers.delete(id);
 successes.update(all=>all.filter(r=>r.id!==id));
}
export function clearDetachedSuccesses(){
 for(const timer of successTimers.values())clearTimeout(timer);
 successTimers.clear();successes.set([]);
}
function canPresentDetachedSuccess(){
 if(typeof window==='undefined')return false;
 return detachedSuccessAllowed(window.location.hash);
}
const intents=new Map<string,AddIntent>();
const running=new Map<string,Promise<AddResult>>();
const owners=new Map<string,{owner:symbol;route:string|undefined}>();
const idOf=addIntentKey;
export const isAdding=(entries:readonly PendingAdd[],productId:string,variantId?:string)=>pendingIntentMatches(entries,productId,variantId);
const countFor=(i:AddIntent)=>get(cartLines).filter(l=>l.id===i.productId&&l.variantId===i.variantId).reduce((sum,l)=>sum+l.quantity,0);
function replace(row:PendingAdd){rows.update(old=>[...old.filter(x=>x.id!==row.id),row]);}
function record(id:string,i:AddIntent,phase:PendingAdd['phase'],message:string,requiresReload=false):PendingAdd{return {id,name:i.name,variantId:i.variantId,configuration:i.configuration,quantity:i.quantity,slug:i.slug,phase,message,locallyPresented:owners.has(id),...(requiresReload?{requiresReload:true}:{})};}
function announceDetachedSuccess(id:string,i:AddIntent){
 if(owners.has(id)||!canPresentDetachedSuccess())return;
 dismissDetachedSuccess(id);
 const completed:DetachedAddSuccess={...record(id,i,'pending','Đã thêm vào giỏ hàng.'),phase:'success'};
 successes.update(all=>[...all,completed]);
 successTimers.set(id,setTimeout(()=>dismissDetachedSuccess(id),8000));
}
function remove(id:string){owners.delete(id);rows.update(old=>old.filter(x=>x.id!==id));intents.delete(id);}
/** Local PDP/card notice owns feedback only while that component still displays the intent. */
export function detachAddOwner(owner:symbol){
 const detached=new Set<string>();for(const [id,which] of owners){if(which.owner===owner){owners.delete(id);detached.add(id)}}
 if(detached.size)rows.update(old=>old.map(r=>detached.has(r.id)?{...r,locallyPresented:false}:r));
}
export function dismissAdd(id:string){if(!running.has(id)&&get(rows).some(r=>r.id===id&&r.phase==='failed'))remove(id);}

async function perform(id:string,i:AddIntent):Promise<AddResult>{
 const ctl=new AbortController();const timeout=setTimeout(()=>ctl.abort(),15000);
 let advice:Advisory|undefined,shown=i,requiresReload=false;
 try{
  if(!i.productId||!i.variantId||!Number.isInteger(i.quantity)||i.quantity<1||i.quantity>MAX_QUANTITY||!Number.isSafeInteger(i.price)||i.price<0)throw Error('Lựa chọn hoặc số lượng không hợp lệ.');
  let dimensions=i.dimensions;
  let line:ProductSelection={id:i.productId,variantId:i.variantId,name:i.name,price:i.price,quantity:i.quantity,variant:i.variant||i.configuration,configuration:i.configuration,pack:i.pack,packDetails:i.packDetails,image:i.image};
  let expected=i.snapshot;
  if(i.requireSingle){
   const p=await getCatalogDetail(i.slug,ctl.signal),v=currentSingleVariant(p,i);
   if(!p||!v){requiresReload=i.live&&directAddProjectionChanged(p,i);throw Error(requiresReload?'Lựa chọn hoặc giá đã thay đổi. Hãy xem lại sản phẩm và xác nhận lại trước khi thêm.':'Chưa xác nhận được cấu hình. Hãy xem chi tiết sản phẩm.');}
   dimensions=v.typed_selection??Object.fromEntries(Object.entries({finish:v.finish,size:v.size,pack:v.pack}).filter(([,value])=>value));
   const label=v.typed_selection?v.label:[v.finish,v.size,v.pack].filter(Boolean).join(' · ');
   line={...line,name:p.name,variant:label||v.label,configuration:label,pack:v.pack||undefined,packDetails:v.pack_details??null,image:v.image||p.image};expected=v;shown={...i,configuration:label};replace(record(id,shown,'pending','Đang thêm vào giỏ…'));
  }
  if(i.live){
   const confirmed=await checkConfiguration(i.slug,dimensions??{},ctl.signal);
   const projection=purchaseProjectionStatus(confirmed,{variantId:i.variantId,price:i.price,pack:line.pack,packDetails:line.packDetails,snapshot:expected});
   if(!confirmed||projection==='unavailable'){advice={eligible:false,reason:'unavailable'};throw Error(advisoryMessage(advice.reason))}
   if(projection==='changed'){
    requiresReload=true;
    throw Error('Lựa chọn, quy cách hoặc giá đã thay đổi. Hãy tải lại thông tin sản phẩm và xác nhận lại trước khi thêm.');
   }
   line={...line,pack:confirmed.pack||undefined,packDetails:confirmed.pack_details??null};
  }
  const previous=countFor(i),requested=previous+i.quantity;
  if(requested>MAX_QUANTITY){advice={eligible:false,reason:'quantity_limit'};throw Error(advisoryMessage(advice.reason))}
  advice=await cartEligibility(i.productId,i.variantId,requested,ctl.signal);
  if(!advice.eligible)throw Error(advisoryMessage(advice.reason));
  if(ctl.signal.aborted)throw Error('Hết thời gian kiểm tra. Hãy thử lại.');
  // Another tab or cart interaction might have changed quantity during the check.
  // Refuse stale validation rather than cap/truncate the customer's explicit qty.
  if(countFor(i)!==previous)throw Error('Giỏ hàng đã thay đổi. Hãy thử lại để giữ đúng số lượng.');
  addToCart(line);
  const owner=owners.get(id);
  if(owner&&typeof window!=='undefined'){
   const route=window.location.hash.slice(1);
   // Hash can change before the initiating component's destroy handler runs.
   if(owner.route!==route)owners.delete(id);
   else if(localCartPreviewForOwner(owner.route,route)){
    const key=lineKey(line.id,line.variantId??line.variant,line.configuration,line.pack,line.packDetails);
    const committed=get(cartLines).find(l=>l.key===key||lineKey(l.id,l.variantId??l.variant,l.configuration,l.pack,l.packDetails)===key);
    if(committed)localCartPreview.set({key:committed.key,productId:i.productId,variantId:i.variantId,quantity:i.quantity,route});
   }
  }
  // Announce only the actual committed cart addition and only if its original
  // local notice detached; Cart/Checkout have their own accepted-line feedback.
  announceDetachedSuccess(id,shown);
  remove(id);
  return {ok:true,message:'Đã thêm vào giỏ hàng.',advisory:advice};
 }catch(e){
  const message=ctl.signal.aborted?'Hết thời gian kiểm tra. Hãy thử lại.':e instanceof TypeError?'Không thể kết nối. Hãy thử lại.':e instanceof Error?e.message:'Không thể thêm vào giỏ.';
  replace(record(id,shown,'failed',message,requiresReload));return {ok:false,message,advisory:advice,requiresReload};
 }finally{clearTimeout(timeout);running.delete(id);}
}
function start(id:string,i:AddIntent,owner?:symbol):Promise<AddResult>{
 const existing=running.get(id);if(existing)return existing;
 dismissDetachedSuccess(id);
 intents.set(id,i);if(owner)owners.set(id,{owner,route:typeof window!=='undefined'?window.location.hash.slice(1):undefined});else owners.delete(id);
 const task=Promise.resolve().then(()=>perform(id,i));running.set(id,task);
 replace(record(id,i,'pending','Đang thêm vào giỏ…'));
 return task;
}
export function beginAdd(raw:AddIntent,owner?:symbol):Promise<AddResult>{
 const id=idOf(raw.productId,raw.variantId),existing=running.get(id);if(existing)return existing;
 // Source fields are JSON values; detach from component props/runic proxies.
 const intent={...raw,packDetails:raw.packDetails?JSON.parse(JSON.stringify(raw.packDetails)) as PackDetails:raw.packDetails,snapshot:raw.snapshot?{...raw.snapshot}:undefined,dimensions:raw.dimensions?JSON.parse(JSON.stringify(raw.dimensions)) as Record<string,unknown>:undefined};
 return start(id,intent,owner);
}
export function retryAdd(id:string):Promise<AddResult|undefined>{
 const i=intents.get(id),row=get(rows).find(r=>r.id===id);return i&&canRetryPendingAdd(row)?start(id,i):Promise.resolve(undefined);
}
