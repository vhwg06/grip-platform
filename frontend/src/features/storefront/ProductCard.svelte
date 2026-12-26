<script lang="ts">
  import { onDestroy } from 'svelte'; import {get} from 'svelte/store';import {cartLines,addToCart} from '../commerce/cart';import {getCatalogDetail,checkConfiguration,cartEligibility,advisoryMessage,type Advisory} from './repository';import {isLive} from '../../lib/api-config';
  import { formatPrice, type CatalogProduct } from './catalog';
  let { product }: { product: CatalogProduct } = $props();
  let direct=$derived((product.variantCount??product.variants?.length)===1),pending=$state(false),notice=$state(''),ok=$state(false),advice=$state<Advisory|undefined>();let token:AbortController|undefined;
  $effect(()=>{const id=product.id,v=product.defaultVariantId,n=$cartLines.filter(x=>x.id===id&&x.variantId===v).reduce((sum,x)=>sum+x.quantity,0)+1;advice=undefined;if(!direct||!isLive||!v)return;const ctl=new AbortController();cartEligibility(id,v,n,ctl.signal).then(r=>{if(!ctl.signal.aborted)advice=r}).catch(()=>{});return()=>ctl.abort()});
  onDestroy(()=>token?.abort());
  async function add(){if(!direct||pending||advice?.eligible===false)return;pending=true;notice='';ok=false;const ctl=new AbortController();token=ctl;
   try{const p=isLive?await getCatalogDetail(product.slug??product.id,ctl.signal):product;const v=p?.variants?.find(x=>x.id===p.defaultVariantId);
    if(!p||!v||p.variants?.length!==1)throw Error('Cấu hình đã thay đổi. Hãy xem chi tiết sản phẩm.');
    if(isLive){const dims=v.typed_selection??Object.fromEntries(Object.entries({finish:v.finish,size:v.size,pack:v.pack}).filter(([,value])=>value));const resolved=await checkConfiguration(p.slug??p.id,dims,ctl.signal);
      if(!resolved||resolved.id!==v.id||resolved.price_vnd!==product.price)throw Error('Thông tin sản phẩm đã thay đổi. Hãy xem chi tiết.');}
    const n=get(cartLines).filter(l=>l.id===p.id&&l.variantId===v.id).reduce((t,l)=>t+l.quantity,0)+1;
    const a=await cartEligibility(p.id,v.id,n,ctl.signal);if(!a.eligible)throw Error(advisoryMessage(a.reason));if(ctl.signal.aborted)return;
    const label=v.typed_selection?v.label:[v.finish,v.size,v.pack].filter(Boolean).join(' · ');
    addToCart({id:p.id,variantId:v.id,name:p.name,price:v.price_vnd,variant:label||v.label,configuration:label,pack:v.pack||undefined,image:v.image||p.image,quantity:1});ok=true;notice='Đã thêm vào giỏ hàng.';
   }catch(e){if(!ctl.signal.aborted)notice=e instanceof Error?e.message:'Chưa thêm được vào giỏ.'}finally{if(!ctl.signal.aborted)pending=false}}
</script>
<article class="catalog-card">
  <a class="photo" href={'#/products/'+encodeURIComponent(product.slug??product.id)} aria-label={'Xem '+product.name}>{#if product.image}<img src={product.image} alt={product.name} loading="lazy" />{:else}<span class="no-photo">Chưa có ảnh</span>{/if}</a>
  <div class="copy">{#if product.merchandising}<span class="merch">{product.merchandising==='new'?'Mới':product.merchandising==='hot'?'Nổi bật':'Bán chạy'}</span>{/if}<h3><a href={'#/products/'+encodeURIComponent(product.slug??product.id)}>{product.name}</a></h3>
    <p>{product.description}</p><strong>{formatPrice(product.offer?.effective??product.price)}</strong>
    {#if product.offer}<div class="offer"><s>{formatPrice(product.offer.base)}</s> · Tiết kiệm {formatPrice(product.offer.base-product.offer.effective)}</div>{/if}
    <div class="bottom"><small>{product.options}</small>{#if direct}<button class="direct" disabled={pending||advice?.eligible===false} onclick={add}>{pending?'Đang thêm…':advice?.eligible===false?advisoryMessage(advice.reason):'Thêm vào giỏ'}</button>{:else}<a class="detail" href={'#/products/'+encodeURIComponent(product.slug??product.id)}>Xem chi tiết</a>{/if}</div>{#if notice}<div class="tile-notice" role="status">{notice} {#if ok}<a href="#/cart">Xem giỏ hàng</a>{/if}</div>{/if}
  </div>
</article>
<style>
  .merch{font-size:12px;font-weight:600;color:var(--accent);display:block;margin-bottom:5px}.direct{border:1px solid var(--accent);color:var(--accent);background:var(--surface);border-radius:6px;font-size:12px;min-height:32px;padding:4px 10px;cursor:pointer}.direct:hover:not(:disabled){background:var(--canvas)}.direct:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.direct:disabled{opacity:.65;cursor:not-allowed}.tile-notice{font-size:12px;color:var(--muted);margin-top:4px}.offer{font-size:12px;color:var(--muted);margin:4px 0}.catalog-card{min-width:0;color:var(--ink,#24211d)}
  .photo{display:block;overflow:hidden;border-radius:8px;background:var(--subtle,#f1ece4)}
  .no-photo{display:grid;place-items:center;aspect-ratio:342/170;color:var(--muted);font-size:13px}.photo img{display:block;width:100%;height:auto;aspect-ratio:342/170;object-fit:cover}
  h3,p,.bottom,.copy strong{margin:0}.copy{padding:16px 16px 6px;min-height:122px}
  h3{font:600 15px/20px var(--font-sans,Geist,Arial,sans-serif);letter-spacing:0}.catalog-card a{color:inherit;text-decoration:none}
  p{margin-top:8px;color:var(--muted,#6f675e);font-size:12px;line-height:16px}.copy strong{display:block;margin-top:12px;color:var(--accent,#805f24);font-size:14px;line-height:18px;font-weight:600}
  .bottom{display:flex;gap:8px;align-items:center;justify-content:space-between;min-height:24px}.bottom small{font-size:12px;line-height:16px;color:var(--muted,#6f675e)}
  .bottom .detail{font-size:12px;font-weight:500;color:var(--accent,#805f24);padding:3px 0;line-height:18px}.catalog-card a:hover{text-decoration:underline}
  @media(min-width:760px){.photo img{aspect-ratio:256/260}.copy{padding:18px 16px}.bottom{align-items:start;flex-direction:column}.copy p{font-size:13px}.copy strong{font-size:16px}.bottom small{margin-top:9px}.bottom .detail{margin-top:8px}.copy h3{font-size:16px}}
</style>
