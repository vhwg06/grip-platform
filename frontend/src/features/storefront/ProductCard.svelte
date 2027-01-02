<script lang="ts">
  import {currentCatalogOffer,watchCatalogOfferExpiry} from './catalog-offer';
  import { onDestroy } from 'svelte';import {cartLines} from '../commerce/cart';import {cartEligibility,advisoryMessage,type Advisory} from './repository';import {beginAdd,pendingAdds,isAdding,detachAddOwner,cardProjectionInvalidationRevision,cardProjectionRequiresReload,invalidateCardProjection} from './pending-add';import {isLive} from '../../lib/api-config';
  import { formatPrice, type CatalogProduct } from './catalog';import ContextualSave from '../accountbiz/ContextualSave.svelte';
  let { product,beforeAuthenticate }: { product: CatalogProduct;beforeAuthenticate?:()=>void } = $props();
  let offerClock=$state(0);
  let offer=$derived.by(()=>{void offerClock;return currentCatalogOffer(product.offer,product.id,product.defaultVariantId,product.price)});
  $effect(()=>watchCatalogOfferExpiry(product.offer,()=>{offerClock=Date.now()}));
  const addLabel='Thêm vào giỏ', pendingLabel='Đang thêm…';
  let direct=$derived((product.variantCount??product.variants?.length)===1),attempting=$state(false),notice=$state(''),ok=$state(false),advice=$state<Advisory|undefined>();let mounted=true;const addOwner=Symbol('Catalog card add');
  let pending=$derived(attempting||isAdding($pendingAdds,product.id,product.defaultVariantId));
  let needsReload=$derived.by(()=>{void $cardProjectionInvalidationRevision;return cardProjectionRequiresReload(product)});
  $effect(()=>{void product;notice='';ok=false;return()=>detachAddOwner(addOwner)});
  $effect(()=>{const id=product.id,v=product.defaultVariantId,n=$cartLines.filter(x=>x.id===id&&x.variantId===v).reduce((sum,x)=>sum+x.quantity,0)+1;advice=undefined;if(!direct||!isLive||!v)return;const ctl=new AbortController();cartEligibility(id,v,n,ctl.signal).then(r=>{if(!ctl.signal.aborted)advice=r}).catch(()=>{});return()=>ctl.abort()});
  onDestroy(()=>{mounted=false;detachAddOwner(addOwner)});
  async function add(){
   const projection=product,id=projection.defaultVariantId;if(!direct||!id||pending||needsReload||advice?.eligible===false)return;
   attempting=true;notice='';ok=false;
   const result=await beginAdd({productId:projection.id,slug:projection.slug??projection.id,variantId:id,name:projection.name,price:projection.price,quantity:1,configuration:'',image:projection.image,live:isLive,requireSingle:true},addOwner);
   if(!result.ok&&result.requiresReload)invalidateCardProjection(projection);
   if(!mounted)return;
   attempting=false;if(product!==projection)return;
   ok=result.ok;notice=result.message;if(result.advisory)advice=result.advisory;
  }
</script>
<article class="catalog-card">
  <a class="photo" href={'#/products/'+encodeURIComponent(product.slug??product.id)} aria-label={'Xem '+product.name}>{#if product.image}<img src={product.image} alt={product.name} loading="lazy" />{:else}<span class="no-photo">Chưa có ảnh</span>{/if}</a>
  <div class="copy">{#if product.merchandising}<span class="merch">{product.merchandising==='new'?'Mới':product.merchandising==='hot'?'Nổi bật':'Bán chạy'}</span>{/if}<h3><a href={'#/products/'+encodeURIComponent(product.slug??product.id)}>{product.name}</a></h3>
    <p>{product.description}</p><strong>{formatPrice(offer?.effective??product.price)}</strong>
    {#if offer}<div class="offer"><s>{formatPrice(offer.base)}</s> · Tiết kiệm {formatPrice(offer.base-offer.effective)}</div>{/if}
    <div class="bottom"><small>{product.options}</small>{#if needsReload}<a class="detail" data-idle-label={addLabel} data-pending-label={pendingLabel} href={'#/products/'+encodeURIComponent(product.slug??product.id)}><span>Xem lại sản phẩm</span></a>{:else if direct}<button class="direct" data-idle-label={addLabel} data-pending-label={pendingLabel} aria-busy={pending} disabled={pending||advice?.eligible===false} onclick={add}><span>{pending?pendingLabel:advice?.eligible===false?advisoryMessage(advice.reason):addLabel}</span></button>{:else}<a class="detail" data-idle-label={addLabel} data-pending-label={pendingLabel} href={'#/products/'+encodeURIComponent(product.slug??product.id)}><span>Xem chi tiết</span></a>{/if}<ContextualSave productId={product.id} variantId={product.defaultVariantId} surface="listing" {beforeAuthenticate}/></div>{#if notice}<div class={ok?'tile-notice':'tile-notice failed'} role="status">{notice} {#if ok}<a href="#/cart">Xem giỏ hàng</a>{/if}</div>{/if}
  </div>
</article>
<style>
  .merch{font-size:12px;font-weight:600;color:var(--accent);display:block;margin-bottom:5px}.direct,.bottom .detail{box-sizing:border-box;border:1px solid transparent;color:var(--accent);border-radius:6px;font-size:12px;line-height:18px;font-weight:500;min-height:32px;padding:4px 10px;cursor:pointer;display:inline-grid;grid-template-areas:"label";place-items:center}.direct{border-color:var(--accent);background:var(--surface)}.direct>span,.direct::before,.direct::after,.detail>span,.detail::before,.detail::after{grid-area:label}.direct::before,.direct::after,.detail::before,.detail::after{visibility:hidden;pointer-events:none}.direct::before,.detail::before{content:attr(data-idle-label)}.direct::after,.detail::after{content:attr(data-pending-label)}.direct:hover:not(:disabled){background:var(--canvas)}.direct:focus-visible,.bottom .detail:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.direct:disabled{opacity:.65;cursor:not-allowed}.copy :global(.contextual-save){margin-top:2px}.tile-notice{font-size:12px;color:var(--muted);margin-top:4px}.tile-notice.failed{color:var(--danger)}.offer{font-size:12px;color:var(--muted);margin:4px 0}.catalog-card{min-width:0;color:var(--ink,#24211d)}
  .photo{display:block;overflow:hidden;border-radius:8px;background:var(--subtle,#f1ece4)}
  .no-photo{display:grid;place-items:center;aspect-ratio:342/170;color:var(--muted);font-size:13px}.photo img{display:block;width:100%;height:auto;aspect-ratio:342/170;object-fit:cover}
  h3,p,.bottom,.copy strong{margin:0}.copy{padding:16px 16px 6px;min-height:122px}
  h3{font:600 15px/20px var(--font-sans,Geist,Arial,sans-serif);letter-spacing:0}.catalog-card a{color:inherit;text-decoration:none}
  p{margin-top:8px;color:var(--muted,#6f675e);font-size:12px;line-height:16px}.copy strong{display:block;margin-top:12px;color:var(--accent,#805f24);font-size:14px;line-height:18px;font-weight:600}
  .bottom{display:flex;gap:8px;align-items:center;justify-content:space-between;min-height:24px}.bottom small{font-size:12px;line-height:16px;color:var(--muted,#6f675e)}
  .catalog-card a:hover,.bottom .detail:focus-visible{text-decoration:underline}
  @media(max-width:759px){
    /* Combine the listing controls into one natural row where space permits.
       Retain complete labels and allow long content to wrap into extra rows. */
    .copy{padding:14px 16px 0}
    p{margin-top:4px}
    .copy strong{margin-top:6px}
    .bottom{flex-wrap:wrap;gap:4px 6px}
    .bottom small{flex:1 1 56px;min-width:min(56px,100%);overflow-wrap:anywhere}
    .direct,.bottom .detail{min-height:44px;max-width:100%;overflow-wrap:anywhere}
    .copy :global(.contextual-save){margin:0;max-width:100%}
    .copy :global(.contextual-save .trigger){min-height:44px;max-width:100%;padding:0 12px;overflow-wrap:anywhere}
  }
  @media(min-width:760px){.photo img{aspect-ratio:256/260}.copy{padding:18px 16px}.bottom{align-items:start;flex-direction:column}.copy p{font-size:13px}.copy strong{font-size:16px}.bottom small{margin-top:9px}.copy h3{font-size:16px}}
</style>
