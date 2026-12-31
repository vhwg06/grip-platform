import {get,writable} from 'svelte/store';
import {cartLines,removeLine} from '../commerce/cart';
import type {CartLine} from '../commerce/domain';
import {purchaseContext,ordinaryCartEditAllowed,assertOrdinaryCartEditable,HANDOFF_CART_LOCK_MESSAGE} from '../commerce/purchase-context';
import {findProduct} from '../storefront/catalog';
import {LIVE,api,ApiError} from './api';
import {refreshViewerIfCurrent,viewer} from './session';
import {resolveRoute} from '../../lib/router.js';
import {createCartSaveContext,createCartSaveOwnerContext,runDirectCartSave} from './cart-save-context';
import type {ContinuationGuard} from './auth-continuation';
import {loadValue,saveValue} from './storage';

type Selection={productId:string;variantId:string};
type Pending=Selection&{key:string;quantity:number;back:string;at:number};
const selectionKey='grip:v1:demo-saved-selections',pendingKey='grip:v1:save-cart-line';
const validSelections=(x:unknown):x is Selection[]=>Array.isArray(x)&&x.length<=1000&&x.every(i=>i&&typeof i.productId==='string'&&typeof i.variantId==='string');
export const demoSelections=writable<Selection[]>(!LIVE?loadValue(selectionKey,[],validSelections):[]);
export const cartSaveNotice=writable('');
export function removeDemoSelection(productId:string,variantId:string){if(LIVE)return;demoSelections.update(xs=>{const next=xs.filter(x=>x.productId!==productId||x.variantId!==variantId);saveValue(selectionKey,next);return next})}
const busy=new Set<string>();
async function saveExact(line:CartLine,stillCurrent:ContinuationGuard=()=>true){
 if(!stillCurrent())return;
 assertOrdinaryCartEditable(get(purchaseContext));
 let variant=line.variantId??'';
 if(!variant&&line.variant)throw Error('Mở lại sản phẩm để chọn đúng biến thể trước khi lưu. Giỏ hàng vẫn được giữ nguyên.');
 if(LIVE){await api('/engagement/lists/default/items/'+encodeURIComponent(line.id)+(variant?'?variant_id='+encodeURIComponent(variant):''),'PUT')}
 else {
   const p=findProduct(line.id);if(!p||variant&&!p.variants?.some(v=>v.id===variant))throw Error('Lựa chọn không còn khả dụng. Giỏ hàng vẫn được giữ nguyên.');
   variant=variant||p.defaultVariantId||'';
   demoSelections.update(xs=>{if(xs.some(x=>x.productId===line.id&&x.variantId===variant))return xs;
     const next=[...xs,{productId:line.id,variantId:variant}];if(next.length>1000)throw Error('Danh sách đã đầy. Giỏ hàng vẫn được giữ nguyên.');
     saveValue(selectionKey,next);return next});
 }
 // Do not remove a local line or publish a stale notice after the continuation lost its actor/route.
 if(!stillCurrent())return;
 // A successful save remains successful even if a quotation handoff locked the cart during the write.
 if(!ordinaryCartEditAllowed(get(purchaseContext))){cartSaveNotice.set('Đã lưu lựa chọn. Giỏ hàng báo giá vẫn được giữ nguyên.');return;}
 // Never remove a different selection or a line whose quantity changed while awaiting the response.
 const current=get(cartLines).find(l=>l.key===line.key);
 if(current&&current.quantity===line.quantity){removeLine(line.key);cartSaveNotice.set('Đã lưu lựa chọn để mua sau.')}
 else cartSaveNotice.set('Đã lưu lựa chọn. Số lượng vừa thay đổi nên dòng hàng vẫn được giữ.');
}
function redirect(line:CartLine){const back=location.hash.slice(1).startsWith('/checkout')?'/checkout':'/cart';
 const p:Pending={key:line.key,productId:line.id,variantId:line.variantId??'',quantity:line.quantity,back,at:Date.now()};
 try{sessionStorage.setItem(pendingKey,JSON.stringify(p))}catch{throw Error('Thiết bị không lưu được ngữ cảnh. Đăng nhập rồi thử lại; giỏ hàng vẫn được giữ.')}
 location.hash='/account/sign-in?returnTo='+encodeURIComponent(back);
}
export async function saveCartLineForLater(line:CartLine,visitSignal?:AbortSignal,originPath?:string){
 if(busy.has(line.key)||visitSignal?.aborted)return;
 const route=()=>resolveRoute(location.hash).path;
 const origin=route();if(originPath!==undefined&&origin.split('?')[0]!==originPath)return;
 const context=createCartSaveContext(origin,line),ownerContext=createCartSaveOwnerContext(get(viewer)?.id);
 let started=false;
 const unsubscribe=cartLines.subscribe(context.observeLines);let observingLine=true;
 const unsubscribeOwner=viewer.subscribe(person=>ownerContext.observeOwner(person?.id));let observingOwner=true;
 const stopLine=()=>{if(observingLine){observingLine=false;unsubscribe()}};
 const stopOwner=()=>{if(observingOwner){observingOwner=false;unsubscribeOwner()}};
 // Leaving the originating visit detaches route observation immediately.
 // Keep the line/owner observers for a legitimately started Save until its
 // outcome, so an exact owning line may still complete after navigation.
 const exitVisit=()=>{context.invalidateVisit();window.removeEventListener('hashchange',routeChanged);if(!started){stopLine();stopOwner()}};
 const routeChanged=(event:HashChangeEvent)=>{
  try{context.observeRoute(resolveRoute(new URL(event.newURL).hash).path);if(!context.visitCurrent())exitVisit()}catch{exitVisit()}
 };
 const visitCurrent=()=>{context.observeRoute(route());if(visitSignal?.aborted||!context.visitCurrent()||!ownerContext.current())exitVisit();return context.visitCurrent()&&ownerContext.current()};
 window.addEventListener('hashchange',routeChanged);
 visitSignal?.addEventListener('abort',exitVisit,{once:true});
 busy.add(line.key);
 try{
  if(!visitCurrent())return;
  if(!ordinaryCartEditAllowed(get(purchaseContext))){cartSaveNotice.set(HANDOFF_CART_LOCK_MESSAGE);return;}
  cartSaveNotice.set('');
  await runDirectCartSave({visitCurrent,lineCurrent:()=>context.lineCurrent()&&ownerContext.current()},{
   refresh:current=>refreshViewerIfCurrent(current,ownerContext.acceptViewer),
   ensureEditable:()=>assertOrdinaryCartEditable(get(purchaseContext)),
   owner:()=>get(viewer)?.id,
   redirect:()=>redirect(line),
   save:current=>{started=true;return saveExact(line,current)},
   fail:(e,mayRedirect)=>{
    if(e instanceof ApiError&&e.status===401&&ordinaryCartEditAllowed(get(purchaseContext))){if(mayRedirect)redirect(line);return}
    cartSaveNotice.set(e instanceof Error&&e.message===HANDOFF_CART_LOCK_MESSAGE?HANDOFF_CART_LOCK_MESSAGE:'Chưa lưu được lựa chọn. Giỏ hàng vẫn được giữ nguyên.');throw e
   }
  });
 }finally{busy.delete(line.key);stopLine();stopOwner();window.removeEventListener('hashchange',routeChanged);visitSignal?.removeEventListener('abort',exitVisit)}
}
export async function resumeCartSave(back:string,stillCurrent:ContinuationGuard=()=>true){if(back!=='/cart'&&back!=='/checkout')return;const owner=get(viewer)?.id;if(!owner||!stillCurrent())return;const current=()=>stillCurrent()&&get(viewer)?.id===owner;let p:Partial<Pending>;
 try{const raw=sessionStorage.getItem(pendingKey);sessionStorage.removeItem(pendingKey);if(!raw)return;p=JSON.parse(raw)}catch{return}
 if(!p||p.back!==back||typeof p.at!=='number'||Date.now()-p.at<0||Date.now()-p.at>900000)return;
 const line=get(cartLines).find(l=>l.key===p.key&&l.id===p.productId&&(l.variantId??'')===p.variantId&&l.quantity===p.quantity);if(!line||!current())return;
 try{await saveExact(line,current)}catch{if(current())cartSaveNotice.set('Đăng nhập thành công nhưng chưa xác nhận được thao tác lưu. Giỏ hàng vẫn được giữ nguyên.')}
}
