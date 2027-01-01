<script lang="ts">
 import {bindCartPreviewPricing,cartPreviewPricingKey,type CartPreviewPricing} from './cart-preview-pricing';
 import { onMount,tick } from 'svelte';import {get} from 'svelte/store';
 import {cartLines,cartCount,cartSubtotal,updateQuantity,removeLine} from '../commerce/cart';
 import {type CartLine,MAX_QUANTITY,money} from '../commerce/domain';
 import {configurationWithoutPack,packName,packCompositionLabel,packUnit} from '../commerce/purchase-labels';
 import {couponCode,purchaseContext} from '../commerce/checkout-state';import {makeOrderApi} from '../commerce/api';import {apiBase} from '../../lib/api-config';
 import {cartEligibility,advisoryMessage} from './repository';import type {LocalCartPreview} from './pending-add';
 let {live,preview,onClose}:{live:boolean;preview:LocalCartPreview;onClose:()=>void}=$props();
 let closeButton:HTMLButtonElement,previewRoot:HTMLDivElement,viewLink:HTMLAnchorElement,returnFocus:HTMLElement|null=null,active=true;
 let working=$state(''),message=$state(''),pricingSnapshot=$state<CartPreviewPricing|null>(null),priceBusy=$state(false),priceError=$state(false);
 let handoff=$derived(!!$purchaseContext?.handoffId),rows=$derived([...$cartLines].sort((a,b)=>Number(b.key===preview.key)-Number(a.key===preview.key)));
 let currentRequestKey=$derived(cartPreviewPricingKey($cartLines,$couponCode));
 let currentPricing=$derived(live&&pricingSnapshot?.requestKey===currentRequestKey?pricingSnapshot:undefined);
 let pricing=$derived(currentPricing?.pricing);
 const api=makeOrderApi(apiBase);
 const qtyFor=(l:CartLine)=>get(cartLines).filter(x=>x.id===l.id&&x.variantId===l.variantId).reduce((n,x)=>n+x.quantity,0);
 const unit=(l:CartLine)=>packName(l.pack)?packUnit(l.pack,l.packDetails):'sản phẩm';
 const priced=(l:CartLine)=>currentPricing?.byKey.get(l.key);
 const amount=(l:CartLine)=>{const quoted=priced(l);return quoted?quoted.effective_unit_vnd*l.quantity-(quoted.coupon_vnd??0):l.price*l.quantity};
 const subtotal=$derived(pricing?pricing.regular_merchandise_vnd-pricing.automatic_discount_vnd-pricing.coupon_discount_vnd:$cartSubtotal);
 onMount(()=>{
  // The PDP's Add is disabled while the accepted intent opens this preview.
  // It may already have lost DOM focus; the actual local purchase control is
  // still the origin, not an arbitrary element focused during validation.
  const pdp=/^\/(?:products|catalog\/product)\//.test(preview.route);
  returnFocus=(pdp?document.querySelector<HTMLElement>('.product-detail .purchase-cta'):null)
    ??(document.activeElement instanceof HTMLElement&&document.activeElement!==document.body?document.activeElement:null);
  void tick().then(()=>closeButton?.focus({preventScroll:true}));return()=>{active=false};
 });
 function restoreAfterClose(target:HTMLElement,route:string){
  const stillHere=()=>target.isConnected&&window.location.hash.slice(1)===route;
  if(!stillHere()||(document.activeElement!==document.body&&document.activeElement!==target))return;
  if(!target.matches(':disabled')){target.focus({preventScroll:true});return;}
  if(!target.classList.contains('purchase-cta'))return;
  // Removing/changing a line causes a real advisory recheck. Keep keyboard
  // focus in the local purchase controls until Add can actually receive focus.
  const fallback=target.closest('.product-detail')?.querySelector<HTMLElement>('#purchase-quantity:not(:disabled),.service-link');
  fallback?.focus({preventScroll:true});
  const waitingAt=document.activeElement;
  const observer=new MutationObserver(()=>{
   if(!stillHere()||document.activeElement!==waitingAt){stop();return;}
   if(!target.matches(':disabled')){stop();target.focus({preventScroll:true});}
  });
  const timer=window.setTimeout(stop,15000);
  function stop(){
   observer.disconnect();clearTimeout(timer);
   window.removeEventListener('hashchange',stop);
   document.removeEventListener('focusin',stop);document.removeEventListener('keydown',stop,true);document.removeEventListener('pointerdown',stop,true);
  }
  // Any new focus/interaction/navigation belongs to the shopper, never to a
  // delayed completion left behind by this now-closed preview.
  window.addEventListener('hashchange',stop);
  document.addEventListener('focusin',stop);document.addEventListener('keydown',stop,true);document.addEventListener('pointerdown',stop,true);
  observer.observe(target,{attributes:true,attributeFilter:['disabled']});
 }
 function close(){const target=returnFocus,route=preview.route;onClose();void tick().then(()=>{if(target)restoreAfterClose(target,route);});}
 function escape(e:KeyboardEvent){if(e.key==='Escape'){e.preventDefault();close();}}
 $effect(()=>{const lines=$cartLines.map(l=>({...l})),code=$couponCode;pricingSnapshot=null;priceError=false;priceBusy=false;if(!live||!lines.length)return;
  let current=true;priceBusy=true;api.price(lines,code).then(result=>{if(current){const bound=bindCartPreviewPricing(lines,code,result);pricingSnapshot=bound??null;priceError=!bound}}).catch(()=>{if(current)priceError=true}).finally(()=>{if(current)priceBusy=false});return()=>{current=false};});
 async function change(l:CartLine,delta:number){
  if(handoff||working)return;const next=l.quantity+delta;if(next<1||next>MAX_QUANTITY)return;
  message='';if(next<l.quantity||!live){updateQuantity(l.key,next);return;}
  if(!l.variantId){message='Không thể kiểm tra biến thể. Hãy mở giỏ hàng.';return;}
  const before=qtyFor(l),total=before+delta;if(total>MAX_QUANTITY){message='Đã đạt giới hạn mua.';return;}
  working=l.key;const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),10000);
  try{const res=await cartEligibility(l.id,l.variantId,total,ctl.signal);if(!active||ctl.signal.aborted)return;
   if(!res.eligible){message=advisoryMessage(res.reason);return;}
   if(qtyFor(l)!==before||get(cartLines).find(x=>x.key===l.key)?.quantity!==l.quantity){message='Giỏ hàng đã thay đổi. Hãy thử lại.';return;}
   updateQuantity(l.key,next);
  }catch{if(active)message='Không thể kiểm tra số lượng. Hãy thử lại.';}finally{clearTimeout(timer);if(active)working='';}
 }
 function remove(l:CartLine){
  if(handoff||working)return;
  const index=rows.findIndex(x=>x.key===l.key),focusWasInRow=!!document.activeElement?.closest('.preview-line');
  removeLine(l.key);message='Đã xóa sản phẩm khỏi giỏ hàng.';
  if(focusWasInRow)void tick().then(()=>{if(!active)return;const remaining=previewRoot?.querySelectorAll<HTMLButtonElement>('.preview-line .remove');(remaining?.length?remaining[Math.max(0,Math.min(index,remaining.length-1))]:viewLink)?.focus({preventScroll:true});});
 }
</script>
<svelte:window onkeydown={escape}/>
<div class="preview" bind:this={previewRoot} role="dialog" aria-labelledby="cart-preview-title">
 <div class="head"><h2 id="cart-preview-title">Giỏ hàng</h2><button class="close" aria-label="Đóng giỏ hàng xem trước" bind:this={closeButton} onclick={close}>×</button></div>
 <p class="count">{$cartCount} sản phẩm</p>
 <div class="lines">
  {#each rows as l (l.key)}
   <article class="preview-line" data-variant-id={l.variantId??''}>
    {#if l.image}<img src={l.image} alt={l.name}/>{:else}<div class="image-empty">Chưa có ảnh</div>{/if}
    <div class="copy"><h3>{l.name}</h3>{#if configurationWithoutPack(l.configuration??l.variant,l.pack)}<p class="muted">{configurationWithoutPack(l.configuration??l.variant,l.pack)}</p>{/if}
     {#if packName(l.pack)}<p class="muted">{l.pack}{#if packCompositionLabel(l.pack,l.packDetails)} · {packCompositionLabel(l.pack,l.packDetails)}{/if}</p>{/if}
     <p class="price">{money(priced(l)?.effective_unit_vnd??l.price)} / {unit(l)}</p>
     <div class="line-actions"><span class="muted">Số lượng</span><div class="stepper"><button disabled={handoff||!!working||l.quantity<=1} aria-label={'Giảm số lượng '+l.name+' '+(l.configuration??l.variant)} onclick={()=>change(l,-1)}>−</button><output aria-label={'Số lượng '+l.name+' '+(l.configuration??l.variant)}>{l.quantity}</output><button disabled={handoff||!!working||l.quantity>=MAX_QUANTITY} aria-label={'Tăng số lượng '+l.name+' '+(l.configuration??l.variant)} onclick={()=>change(l,1)}>+</button></div><button class="remove" disabled={handoff||!!working} aria-label={'Xóa '+l.name+' '+(l.configuration??l.variant)} onclick={()=>remove(l)}>Xóa</button></div>
     <small>Thành tiền</small><p class="price">{money(amount(l))}</p>
    </div>
   </article>
  {:else}<p class="empty">Giỏ hàng của bạn đang trống.</p>{/each}
 </div>
 {#if handoff}<p class="muted">Số lượng báo giá được quản lý trong giỏ hàng doanh nghiệp.</p>{/if}
 {#if message}<p class="message" role="status">{message}</p>{/if}
 <div class="subtotal"><span>Tạm tính</span><strong>{money(subtotal)}</strong></div>
 {#if priceBusy||priceError}<p class="pricing-note">{priceBusy?'Đang xác nhận ưu đãi hiện tại…':'Chưa xác nhận được ưu đãi. Tạm tính theo giá sản phẩm trong giỏ.'}</p>{:else if pricing?.coupon_error}<p class="pricing-note">Ưu đãi được kiểm tra lại trong giỏ hàng.</p>{/if}
 <a class="view" bind:this={viewLink} href="#/cart" onclick={onClose}>Xem giỏ hàng</a>
 <button class="continue" onclick={close}>Tiếp tục mua sắm</button>
</div>
<style>
.preview{position:fixed;z-index:15;inset:96px 32px auto auto;width:min(400px,calc(100vw - 48px));max-height:calc(100dvh - 112px);overflow-y:auto;overscroll-behavior:contain;border:1px solid var(--line);border-radius:12px;background:var(--surface);padding:20px 23px 18px;box-shadow:0 6px 18px #24211d0a;color:var(--ink);font-size:14px;line-height:20px}
.head{display:flex;align-items:center;justify-content:space-between;gap:8px}.head h2{font-size:18px;line-height:24px;font-weight:500;margin:0}.close{color:var(--ink);border:0;background:none;font:400 26px/28px var(--font);width:30px;height:30px;padding:0}.count{font-size:13px;color:var(--muted);margin:4px 0 14px}.lines{border-top:1px solid var(--line);padding:22px 0 24px;min-height:205px;display:grid;gap:16px;align-content:start}.preview-line{display:grid;grid-template-columns:96px minmax(0,1fr);gap:16px;align-items:start}.preview-line img,.image-empty{width:96px;height:128px;object-fit:cover;border-radius:8px;background:var(--subtle)}.image-empty{display:grid;place-items:center;text-align:center;color:var(--muted);font-size:12px}.copy{min-width:0;overflow-wrap:anywhere}.copy h3{font-size:14px;font-weight:500;margin:0 0 8px}.copy p{margin:2px 0}.copy small,.muted{font-size:13px;color:var(--muted)}.price{font-size:14px;font-weight:500}.line-actions{display:flex;flex-wrap:wrap;align-items:center;gap:4px;margin:8px 0}.stepper{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:5px;min-height:30px}.stepper button{border:0;background:transparent;width:28px;height:28px;padding:0}.stepper output{min-width:22px;text-align:center;font-size:13px}.stepper button:disabled,.remove:disabled{opacity:.5;cursor:not-allowed}.remove,.continue{background:none;border:0;color:var(--accent);font-size:13px}.remove{margin-left:auto;padding:4px}.subtotal{display:flex;justify-content:space-between;gap:16px;border-top:1px solid var(--line);padding:20px 0 24px;color:var(--muted);font-size:14px}.subtotal strong{font-weight:500;color:var(--ink)}.view,.continue{display:flex;align-items:center;justify-content:center;width:100%;height:48px;border-radius:6px;text-decoration:none}.view{background:var(--ink);color:var(--surface);font-size:13px}.continue{margin-top:8px}.message,.pricing-note{font-size:12px;color:var(--muted);margin:0 0 8px}.empty{color:var(--muted);margin:4px 0}
@media(max-width:759px){.preview{left:24px;right:24px;width:auto;max-height:calc(100dvh - 108px);padding:16px 15px 14px}.preview-line{grid-template-columns:80px minmax(0,1fr)}.preview-line img,.image-empty{width:80px;height:104px}.lines{min-height:246px}}
@media(max-height:500px){.preview{top:16px;max-height:calc(100dvh - 32px)}} 
</style>
