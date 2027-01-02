<script lang="ts">
  import {reviewPresentation} from './review-presentation';
  import PublishedReviewCard from '../accountbiz/PublishedReviewCard.svelte';import type {ReviewPreviewSnapshot} from '../accountbiz/public-review-preview';
  import {bindCatalogOffer,currentCatalogOffer,pdpPricePresentation,currentPdpUnavailable,watchCatalogOfferExpiry,type CatalogOffer,type PDPAvailabilityEvidence} from './catalog-offer';
  import {purchaseQuantityValidity} from './purchase-quantity';
  import {initialSavedPdpSelection,type SavedPdpHint} from './saved-pdp-selection';
  import {overallLengthText} from '../../lib/catalogMeasurements';
  import {chooseSelectionPrefix,projectedSelectionChoices} from '../../lib/catalogSelection';
  import {onDestroy,onMount,untrack} from 'svelte';import {MediaQuery} from 'svelte/reactivity';import {allDimensions,chosenKey,chosenLabel,payloadFor} from './configuration';import {catalogGalleryProjection,galleryMediaState,galleryThumbnailLabel} from './gallery-media';
  import {formatPrice, type CatalogProduct,type CatalogVariant} from './catalog';
  import {getCatalogDetail,curatedSuggestions,fetchOffers,reviews,cartEligibility,advisoryMessage,type Advisory} from './repository';import {cartLines} from '../commerce/cart';import {beginAdd,pendingAdds,isAdding,detachAddOwner,dismissAdd,localCartPreview,closeCartPreview} from './pending-add';
  import {refreshSavedSelections,consumeRestoredSelection} from '../accountbiz/selection-saved';import ContextualSave from '../accountbiz/ContextualSave.svelte';import Icon from '../../lib/foundation/Icon.svelte';import Similar from './Similar.svelte';import Delivery from './Delivery.svelte';
  let {product,items,live,savedHint={kind:'none'}}:{product:CatalogProduct;items:CatalogProduct[];live:boolean;savedHint?:SavedPdpHint}=$props();
  let overallLength=$derived(overallLengthText(product.measurements));
  const desktop=new MediaQuery('min-width: 760px');
  let chosen=$state<Record<string,string>>({}),qty=$state(1),status=$state(''),error=$state(false),attempting=$state(false);
  let loadedPriceOffer=$state<CatalogOffer|undefined>(),offerClock=$state(0),review=$state<ReviewPreviewSnapshot|undefined>(),reviewErrorFor=$state<string|undefined>();
  let activeReview=$derived(review?.productId===product.id?review:undefined);
  let reviewState=$derived(reviewPresentation(live,activeReview,reviewErrorFor===product.id));
  let reviewEmpty=$derived(reviewState.kind==='empty');
  let restoredVariantId=$state<string|undefined>(),initialIntentReady=$state(false);
  let addPhase=$state<'idle'|'error'|'success'>('idle'),addedQuantity=$state(0),addedUnit=$state('sản phẩm');
  let photo=$state(''), addedVariant=$state(''), preferredVariantId=$state<string|undefined>(), unavailableRestored=$state(false),needsRefresh=$state(false),refreshing=$state(false);let mounted=true;const addOwner=Symbol('PDP add');
  function technicalValue(v:unknown):string{if(typeof v==='boolean')return v?'Có':'Không';if(v&&typeof v==='object'&&'mm'in v)return String(v.mm)+' mm';if(v&&typeof v==='object'&&'millimetres_scaled'in v&&'scale'in v)return (Number(v.millimetres_scaled)/Number(v.scale)).toLocaleString('vi-VN')+' mm';return String(v??'')}
  let vs=$derived(product.variants??[]), def=$derived(vs.find(v=>v.id===product.defaultVariantId));
  let used=$derived(allDimensions(product));
  function dimensionLabel(d:{key:string;label:string}){return product.id==='cella'&&d.key==='finish'?'Chất liệu':d.label}
  const matchesSelected=(v:CatalogVariant)=>used.every(d=>chosen[d.key]&&chosen[d.key]===chosenKey(v,d));
  let sel=$derived(!initialIntentReady||unavailableRestored?undefined:(vs.find(v=>v.id===preferredVariantId&&matchesSelected(v))??vs.find(matchesSelected))),
    selection=$derived(used.map(d=>chosenLabel(d,chosen[d.key])).filter(Boolean).join(' · '));
  let adding=$derived(attempting||isAdding($pendingAdds,product.id,sel?.id));
  let total=$derived($cartLines.filter(l=>l.id===product.id && l.variantId===sel?.id).reduce((sum,l)=>sum+l.quantity,0));
  let limit=$derived(Math.max(0,99-total)), missingGroups=$derived(used.filter(d=>!chosen[d.key]).map(d=>dimensionLabel(d)));
  let advisory=$state<Advisory|undefined>(),checking=$state(false),checkError=$state(false),advisoryRetry=$state(0),advisoryVariant:string|undefined;
  let priceAvailability=$state.raw<PDPAvailabilityEvidence|undefined>();let priceAvailabilityEpoch=0;
  let priceState=$derived.by(()=>{void offerClock;return pdpPricePresentation(product.id,sel,loadedPriceOffer,unavailableRestored||currentPdpUnavailable(priceAvailability,product,sel),missingGroups.length>0,needsRefresh||refreshing)});
  let stockBlocked=$derived(advisory?.reason==='out_of_stock'||advisory?.reason==='unavailable'||(!advisory&&sel?.available===false));
  let quantityValidity=$derived(purchaseQuantityValidity(qty,limit));
  let blocked=$derived(needsRefresh||refreshing||!sel||stockBlocked||quantityValidity.invalid||quantityValidity.overLimit);
  let quantityDisabled=$derived(adding||refreshing||!sel||stockBlocked);
  let retryable=$derived(addPhase==='error'&&!needsRefresh&&!stockBlocked);
  $effect(()=>{if(addPhase==='success'&&!$localCartPreview)addPhase='idle'});
  function clearAddFeedback(){if(sel)dismissAdd(JSON.stringify([product.id,sel.id]));addPhase='idle';status='';error=false;if($localCartPreview?.productId===product.id)closeCartPreview();}
  function retryAvailability(){clearAddFeedback();advisoryRetry++}
  function defaults(){restoredVariantId=undefined;clearAddFeedback();detachAddOwner(addOwner);unavailableRestored=false;preferredVariantId=def?.id;chosen=Object.fromEntries(used.map(d=>[d.key,def?chosenKey(def,d):'']));qty=1;error=false;status='';photo=''}
  // Restore only view state for the exact current Catalog selection. The one-shot
  // authenticated Save acknowledgement still takes precedence over a saved-card link.
  onMount(()=>{
   const restored=consumeRestoredSelection(product.id);
   const initial=initialSavedPdpSelection(product,used,savedHint,restored);
   if(initial.kind==='default'){
    preferredVariantId=def?.id;if(def)chosen=Object.fromEntries(used.map(group=>[group.key,chosenKey(def!,group)]));
   }else{
    qty=initial.quantity;
    if(initial.kind==='unavailable'){
     unavailableRestored=true;chosen={};error=true;status='Lựa chọn đã lưu hiện không còn khả dụng. Hãy chọn cấu hình phù hợp khác.';
    }else{
     preferredVariantId=initial.variantId;chosen=initial.chosen;
     if(initial.restoredFromAuth)restoredVariantId=initial.variantId;
     error=false;status='';
    }
   }
   initialIntentReady=true;
  });
  function choose(k:string,value:string){
   restoredVariantId=undefined;clearAddFeedback();detachAddOwner(addOwner);unavailableRestored=false;preferredVariantId=undefined;
   chosen=chooseSelectionPrefix(used,vs,chosen,k,value,chosenKey);qty=1;status='';error=false;photo='';
  }
  function options(k:string){const group=used.find(d=>d.key===k);return group?projectedSelectionChoices(used,vs,chosen,group,group.options,chosenKey):[];}

  $effect(()=>{const id=product.id,v=sel;loadedPriceOffer=undefined;if(!live||!v)return;const variantId=v.id,base=v.price_vnd,ctl=new AbortController();
    fetchOffers([{product_id:id,variant_id:variantId}],ctl.signal).then(m=>{if(!ctl.signal.aborted)loadedPriceOffer=currentCatalogOffer(bindCatalogOffer(m.get(id+'|'+variantId),id,variantId),id,variantId,base)}).catch(()=>{});return()=>ctl.abort();});
  $effect(()=>watchCatalogOfferExpiry(loadedPriceOffer,()=>{offerClock=Date.now()}));
  $effect(()=>{const id=product.id;review=undefined;reviewErrorFor=undefined;if(!live)return;const ctl=new AbortController();reviews(id,ctl.signal).then(r=>{if(!ctl.signal.aborted)review=r}).catch(()=>{if(!ctl.signal.aborted)reviewErrorFor=id});return()=>ctl.abort();});
  onDestroy(()=>{mounted=false;detachAddOwner(addOwner)});$effect(()=>{if(live)void refreshSavedSelections().catch(()=>{})});
  async function add(){
   if(adding||blocked||!sel||addPhase==='success'||(!retryable&&(checking||checkError||advisory?.eligible===false)))return;
   const selected=sel,config={...chosen},n=qty,oldPrice=selected.price_vnd,label=selection;
   const projection=product,priceEpoch=priceAvailabilityEpoch;
   attempting=true;addPhase='idle';status='Đang xử lý · Không rời màn hình';error=false;
   const result=await beginAdd({productId:product.id,slug:product.slug??product.id,variantId:selected.id,name:product.name,price:oldPrice,quantity:n,configuration:label,variant:label||selected.label,pack:selected.pack||undefined,packDetails:selected.pack_details,snapshot:{sku:selected.sku,label:selected.label,finish:selected.finish,size:selected.size},image:selected.image||product.image,live,dimensions:payloadFor(used,config)},addOwner);
   if(!mounted)return;
   if(result.advisory){advisory=result.advisory;advisoryVariant=selected.id;if(priceEpoch===priceAvailabilityEpoch)priceAvailability={product:projection,variant:selected,reason:result.advisory.reason}}
   if(!result.ok&&result.requiresReload)needsRefresh=true;
   error=!result.ok;status=result.message;
   if(result.ok){addPhase='success';addedVariant=label;addedQuantity=n;addedUnit=selected.pack_details?.selling_unit||'sản phẩm';}
   else addPhase='error';
   attempting=false;
  }
  async function refreshPurchase(){
   if(refreshing||!needsRefresh)return;
   const old=sel,oldQty=qty;refreshing=true;
   try{
    const fresh=await getCatalogDetail(product.slug??product.id,new AbortController().signal);
    if(!mounted)return;
    if(!fresh||fresh.id!==product.id)throw Error('Không tìm thấy sản phẩm.');
    const next=old&&fresh.variants?.find(v=>v.id===old.id),groups=allDimensions(fresh);
    if(old)dismissAdd(JSON.stringify([product.id,old.id]));
    product=fresh;photo='';qty=oldQty;needsRefresh=false;addPhase='idle';advisory=undefined;advisoryRetry++;
    if(!next||groups.some(g=>!chosenKey(next,g))){
     unavailableRestored=true;preferredVariantId=undefined;chosen={};error=true;status='Lựa chọn hiện không còn khả dụng. Hãy chọn cấu hình khác.';return;
    }
    preferredVariantId=next.id;unavailableRestored=false;chosen=Object.fromEntries(groups.map(g=>[g.key,chosenKey(next,g)]));
    status='Đã cập nhật thông tin. Vui lòng kiểm tra lựa chọn và thêm vào giỏ lại.';error=false;
   }catch(e){if(mounted){status=e instanceof Error?e.message:'Không tải được sản phẩm.';error=true}}
   finally{if(mounted)refreshing=false}
  }
  let alternatives=$state<CatalogProduct[]>([]);
  $effect(()=>{const id=product.id,slug=product.slug??id;if(!live){alternatives=items.filter(p=>p.id!==id&&p.category===product.category).slice(0,3).map(p=>({...p,reason:'Cùng danh mục với '+product.name+'.'}));return}
   alternatives=[];const ctl=new AbortController();curatedSuggestions(slug,ctl.signal).then(r=>{if(!ctl.signal.aborted)alternatives=r}).catch(()=>{});return()=>ctl.abort()});
  // A no-row unavailable advisory is independent of quantity; keep it for the same exact projection until replaced.
  $effect(()=>{const p=product,v=sel,n=total+qty;void advisoryRetry;const priceEpoch=++priceAvailabilityEpoch;if(!untrack(()=>currentPdpUnavailable(priceAvailability,p,v)))priceAvailability=undefined;if(advisoryVariant!==v?.id){advisory=undefined;advisoryVariant=v?.id}checkError=false;checking=false;if(!live||!v||!Number.isInteger(n)||n<1)return;const ctl=new AbortController();checking=true;cartEligibility(p.id,v.id,n,ctl.signal).then(r=>{if(!ctl.signal.aborted){advisory=r;if(priceEpoch===priceAvailabilityEpoch)priceAvailability={product:p,variant:v,reason:r.reason}}}).catch(()=>{if(!ctl.signal.aborted)checkError=true}).finally(()=>{if(!ctl.signal.aborted)checking=false});return()=>ctl.abort()});
  let activeGallery=$derived(catalogGalleryProjection(product.gallery??[],product.image,sel));
  let activeMedia=$derived(galleryMediaState(product.name,activeGallery.items,photo,activeGallery.fallbackPath,activeGallery.primaryId));
</script>
<div class="product-detail"><nav aria-label="Đường dẫn"><a href="#/catalog">Khám phá</a> / <a href={'#/catalog?category='+encodeURIComponent(product.category)}>{product.categoryLabel??(product.category==='sofa'?'Ghế sofa':'Ghế băng')}</a> / {product.name}</nav>
<div class="detail-grid">
  <div class="intro"><h1>{product.name}</h1><p>{product.description}</p></div>
  <div class="gallery"><div class="hero-photo">{#if activeMedia.path}<img src={activeMedia.path} alt={activeMedia.alt}/>{:else}<span>Chưa có ảnh</span>{/if}</div>
   {#if activeGallery.items.length}<div class="thumbs" aria-label="Thư viện ảnh">{#each activeGallery.items as g,i (g.id)}<button aria-label={galleryThumbnailLabel(product.name,g,i)} aria-pressed={g.id===activeMedia.activeId} onclick={()=>photo=g.id}><img src={g.path} alt=""/></button>{/each}</div>{/if}
  </div>
  <div class="data"><div class="price-proof"><strong class={['price',priceState.kind!=='resolved'&&'price-unresolved']} aria-live="polite">{#if priceState.kind==='resolved'}{formatPrice(priceState.display)}{:else if priceState.kind==='selection-required'}Chọn cấu hình để xem giá{:else if priceState.kind==='refresh-required'}{refreshing?'Đang cập nhật giá…':'Tải lại thông tin để xem giá hiện tại'}{:else}Lựa chọn hiện không còn khả dụng{/if}</strong>{#if reviewState.kind==='published' && reviewState.average!==null}<a href={'#/engagement/reviews?product='+encodeURIComponent(product.id)}><Icon name="star" size={16}/> {reviewState.average.toFixed(1)} · {reviewState.count} đánh giá</a>{/if}</div>
    {#if priceState.kind==='resolved'&&priceState.offer}<div class="promoprice"><s>{formatPrice(priceState.regular)}</s> · {priceState.offer.name} · Tiết kiệm {formatPrice(priceState.regular-priceState.display)}</div>{/if}
    <p class="help">{product.options}</p>
    {#each used as d (d.key)}<fieldset disabled={adding||needsRefresh||refreshing}><legend>{dimensionLabel(d)}</legend><div class="choices">{#each options(d.key) as o}<label class={{selected:chosen[d.key]===o.key,unavailable:!o.compatible}}><input type="radio" name={d.key} checked={chosen[d.key]===o.key} disabled={!o.compatible} onchange={()=>choose(d.key,o.key)}/>{o.label}</label>{/each}</div></fieldset>{/each}
    <section class={['summary',!!sel&&sel.id!==def?.id&&'resolved']}><div class="selection-copy"><small>Lựa chọn hiện tại</small><strong>{selection||'Chưa chọn cấu hình'}</strong></div>
    {#if sel && desktop.current}<small class="sku">Mã sản phẩm: <b>{sel.sku}</b></small>{:else if !sel}<small>{missingGroups.length?'Chọn '+missingGroups.join(' · ')+' trước khi thêm vào giỏ.':'Tổ hợp này không khả dụng.'} <button onclick={defaults}>Đặt lại lựa chọn</button></small>{/if}</section>
    <Delivery {live}/><div class="quantity"><label for="purchase-quantity">Số lượng</label><div><button disabled={quantityDisabled||qty<=1} aria-label="Giảm số lượng" onclick={()=>{clearAddFeedback();qty--}}>−</button><input id="purchase-quantity" aria-invalid={!!sel&&(quantityValidity.invalid||quantityValidity.overLimit)} aria-describedby="purchase-quantity-note" disabled={quantityDisabled} type="number" min="1" max={limit} step="1" bind:value={qty} oninput={clearAddFeedback}/><button disabled={quantityDisabled||qty>=limit} aria-label="Tăng số lượng" onclick={()=>{clearAddFeedback();qty++}}>+</button></div></div>
    <p id="purchase-quantity-note" class="pack-note" aria-live="polite">{#if sel?.pack_details}Số lượng là {sel.pack_details.selling_unit}: {qty||0} {sel.pack_details.selling_unit} × {sel.pack} ({sel.pack_details.quantity} {sel.pack_details.base_unit}/{sel.pack_details.selling_unit}).{:else if sel?.pack}Quy cách: {qty||0} × {sel.pack}.{/if} {#if quantityValidity.invalid}Nhập số lượng nguyên từ 1 trở lên. {/if}{#if advisory && !advisory.eligible}{advisoryMessage(advisory.reason)} {#if stockBlocked&&live}<button disabled={checking||adding} onclick={retryAvailability}>{checking?'Đang kiểm tra…':'Kiểm tra lại'}</button>{/if}{:else if checkError}Chưa kiểm tra được khả năng mua. <button onclick={retryAvailability}>Thử lại</button>{:else if quantityValidity.overLimit}Số lượng tối đa còn có thể thêm: {limit}.{:else if stockBlocked}Tạm hết hàng. {#if live}<button disabled={checking||adding} onclick={retryAvailability}>{checking?'Đang kiểm tra…':'Kiểm tra lại'}</button>{/if}{:else if live&&!quantityValidity.invalid}Khả năng giao hàng được xác nhận khi thanh toán.{/if}</p>
    {#if qty>1}<a class="business-link" href={'#/business/new?type=order&source=product&product='+encodeURIComponent(product.id)+'&variant='+encodeURIComponent(sel?.id??'')+'&qty='+qty+'&slug='+encodeURIComponent(product.slug??product.id)}>Cần mua số lượng?</a>{/if}
    <div class="actions">
      <button class={['purchase-cta',adding?'pending':addPhase==='success'?'success':retryable?'retry':stockBlocked&&advisory?.reason!=='unavailable'?'out-of-stock':'']} aria-busy={adding} disabled={adding||addPhase==='success'||blocked||(!retryable&&(checking||checkError||advisory?.eligible===false))} onclick={add}>{adding?'Đang thêm vào giỏ':addPhase==='success'?'Đã thêm vào giỏ':retryable?'Thử lại':advisory?.reason==='unavailable'?'Không khả dụng':stockBlocked?'Hết hàng':'Thêm vào giỏ'}</button>
      <div class={['notice',{error,pending:adding}]} aria-live="polite">{status} {#if needsRefresh}<button class="refresh-selection" disabled={refreshing} onclick={refreshPurchase}>{refreshing?'Đang tải…':'Tải lại thông tin sản phẩm'}</button>{/if} {#if status==='Đã thêm vào giỏ hàng.'}Đã thêm {addedQuantity} {addedUnit}{addedVariant?' · '+addedVariant:''}{/if}</div>
      {#if sel&&!desktop.current}<p class="mobile-sku">Mã sản phẩm: <b>{sel.sku}</b></p>{/if}
      <ContextualSave productId={product.id} variantId={sel?.id} surface="pdp" quantity={qty} restored={!!sel&&restoredVariantId===sel.id}/></div>
    <a class="service-link" href="#/aftersales">Hỗ trợ sau mua và đổi trả</a>
  </div>
</div>
<section class="spec"><h2>Thông tin sản phẩm</h2><div class="spec-grid">{#if product.description}<details open><summary>Chi tiết sản phẩm</summary><p>{product.description}</p></details>{/if}
{#if product.fixedValues?.length}<details><summary>Đặc điểm sản phẩm</summary>{#each product.fixedValues as row}<p>{row.label}: {row.reference_name??technicalValue(row.value)}</p>{/each}</details>{/if}
{#if overallLength}<details><summary>Kích thước sản phẩm</summary><p>Chiều dài tổng thể: {overallLength}</p></details>{/if}
{#if product.warrantySummary}<details><summary>Tóm tắt bảo hành</summary><p class="warranty-summary">{product.warrantySummary}</p></details>{/if}
{#each product.information??[] as row (row.key)}<details><summary>{row.title} <small>{row.summary}</small></summary><p>{row.body||row.summary}</p></details>{/each}
{#if sel?.technical?.length}<details class="technical"><summary>Thông số kỹ thuật</summary>{#each sel.technical as row}<p>{row.label}: {row.reference_name??technicalValue(row.value)}</p>{/each}</details>{/if}</div>
</section>
<section class={['review',{'review-empty':reviewEmpty}]}><h2>Đánh giá của khách hàng</h2>
 {#if reviewEmpty}<p class="review-empty-message">Chưa có đánh giá được hiển thị.</p>
 <div class="review-empty-explainer"><p>Nội dung sẽ xuất hiện sau khi có đánh giá được duyệt.</p><small>Chỉ khách hàng có đơn mua sản phẩm đủ điều kiện mới có thể viết đánh giá.</small></div>
 <div class="review-empty-next"><p>Kiểm tra quyền đánh giá hoặc xem nếu bạn đã gửi đánh giá tại trang đánh giá sản phẩm.</p><a href={'#/engagement/reviews?product='+encodeURIComponent(product.id)}>Xem tất cả đánh giá <span aria-hidden="true">›</span></a></div>
 {:else}<p>{#if reviewState.kind==='published'}{#if reviewState.average!==null}<Icon name="star" size={16}/> {reviewState.average.toFixed(1)} / 5 · {reviewState.count} đánh giá{:else}{reviewState.count} đánh giá{/if}{:else if reviewState.kind==='unavailable'}Chưa tải được đánh giá.{:else}Đang tải đánh giá…{/if}</p><a href={'#/engagement/reviews?product='+encodeURIComponent(product.id)}>Xem tất cả đánh giá <span aria-hidden="true">›</span></a>
 {#if reviewState.kind==='published'&&activeReview}<div class="review-preview-list">{#each activeReview.reviews.slice(0,desktop.current?3:2) as r (r.id)}<PublishedReviewCard {r} preview/>{/each}</div>{/if}{/if}
 </section>
<Similar items={alternatives}/></div>
<style>
.service-link,.price-proof a{color:var(--muted);font-size:12px}.service-link{display:inline-block;margin-top:12px}.price-proof{display:flex;align-items:center;gap:24px;flex-wrap:wrap}.product-detail{max-width:1440px;margin:auto;min-height:80vh;padding:32px 24px 56px;background:var(--surface);color:var(--ink)}
nav{font-size:12px;line-height:16px;color:var(--muted);margin-bottom:18px}nav a{color:inherit;text-decoration:none}nav a:hover{text-decoration:underline}h1,h2,p{margin:0}.intro h1{font-size:26px;line-height:34px;font-weight:600;letter-spacing:-.35px}.intro p{margin:10px 0 24px;color:var(--muted);font-size:13px}.hero-photo{background:var(--subtle);border-radius:8px;overflow:hidden}.hero-photo img{display:block;width:100%;aspect-ratio:342/320;object-fit:cover}.data{padding-top:32px}.price{font-size:24px;color:var(--accent);font-variant-numeric:tabular-nums}.price.price-unresolved{font-size:16px;line-height:22px;color:var(--muted);overflow-wrap:anywhere}.help{font-size:13px;color:var(--muted);margin-top:5px}fieldset{margin:24px 0 0;padding:0;border:0}legend,.summary strong,.quantity label{font-weight:600;font-size:15px}.choices{display:flex;flex-wrap:wrap;gap:10px;margin-top:9px}.choices label{border:1px solid var(--line);border-radius:7px;background:var(--surface);min-width:72px;text-align:center;padding:9px 15px;font-size:13px;cursor:pointer;position:relative}.choices label.selected{border-color:var(--ink);background:var(--ink);color:var(--surface)}.choices input{position:absolute;opacity:0;width:1px;height:1px}.choices label:focus-within{outline:2px solid var(--accent);outline-offset:2px}.summary{margin:32px 0 16px;padding:16px;border-radius:8px;background:var(--subtle);display:grid;gap:8px;min-height:78px;align-items:center}.summary.resolved{background:#dfe7de}.selection-copy{display:grid;gap:5px;min-width:0;overflow-wrap:anywhere}.summary .selection-copy strong{font-size:15px;color:var(--ink)}.spec p{font-size:13px;line-height:18px;color:var(--muted);margin-top:12px}
.pack-note{font-size:12px;color:var(--muted);margin:0 0 12px}.business-link{display:inline-block;color:var(--accent);font-size:13px;margin:0 0 12px}.summary small{display:block;color:var(--muted);font-size:12px;line-height:18px}.summary .sku{overflow-wrap:anywhere}.sku b{color:var(--ink);font-weight:500}.quantity{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:20px 0}.quantity div{display:flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}.quantity button,.quantity input{height:46px;border:0;background:var(--surface);text-align:center;width:40px;appearance:textfield;-moz-appearance:textfield}.quantity input{width:64px;font-weight:500}.quantity input::-webkit-inner-spin-button{appearance:none}.quantity button:disabled,.quantity input:disabled{color:var(--muted);opacity:.5;cursor:not-allowed}.actions{display:grid;gap:8px;grid-template-columns:minmax(0,1fr)}.purchase-cta{width:100%;height:48px;min-height:48px;border:1px solid transparent;border-radius:6px;background:var(--ink);color:var(--surface);font-weight:600;font-size:15px;line-height:20px}.purchase-cta:disabled{background:var(--subtle);color:var(--muted)}.purchase-cta.out-of-stock:disabled{background:var(--line);color:#5E564D}.purchase-cta.pending,.purchase-cta.pending:disabled{background:var(--muted);color:var(--surface)}.purchase-cta.success,.purchase-cta.success:disabled{background:var(--success);color:var(--surface)}.purchase-cta.retry{background:var(--danger);color:var(--surface)}.notice{color:var(--success);font-size:12px;line-height:16px;min-height:16px;margin:0}.notice.pending{color:var(--muted)}.notice.error{color:var(--danger)}.refresh-selection{display:block;margin-top:8px;color:var(--accent);text-decoration:underline;border:0;background:none;cursor:pointer}.spec{border-top:1px solid var(--line);padding-top:28px;margin-top:38px}.spec h2{font-size:22px;line-height:28px;font-weight:600}.spec-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:0;margin-top:8px}.spec details{min-width:0;padding:24px 0;overflow-wrap:anywhere}.spec summary{position:relative;display:block;padding-right:28px;list-style:none;font-weight:600;font-size:15px;line-height:20px;cursor:pointer}.spec summary::-webkit-details-marker{display:none}.spec summary::after{content:'';position:absolute;right:6px;top:5px;width:9px;height:9px;border-right:2px solid var(--muted);border-bottom:2px solid var(--muted);transform:rotate(45deg)}.spec details[open]>summary::after{transform:rotate(225deg);top:10px}
@media(min-width:760px){.product-detail{padding:36px clamp(30px,3.333vw,48px) 60px}nav{margin-bottom:28px;font-size:13px}.detail-grid{display:grid;grid-template-columns:minmax(0,760fr) minmax(0,512fr);grid-template-rows:auto 1fr;align-items:start;column-gap:calc(72 / 1344 * 100%)}.gallery{grid-area:1/1/3/2}.hero-photo img{aspect-ratio:760/650}.intro,.data{grid-column:2}.intro h1{font-size:32px;line-height:42px}.intro p{font-size:15px;margin:6px 0 0}.data{padding-top:24px}.spec{margin-top:48px;padding-inline:48px 0}.summary{padding:12px 24px;grid-template-columns:minmax(0,1fr) minmax(0,0.65fr)}.summary .sku{align-self:start}.sku b{display:block}.spec-grid{grid-template-columns:minmax(0,384fr) minmax(0,464fr) minmax(0,448fr)}.spec details{min-height:90px;padding:24px 32px 20px 0}.spec details:not(:nth-child(3n)){border-right:1px solid var(--line)}.spec details:not(:nth-child(3n+1)){padding-left:48px}.choices label{min-width:80px}}
.thumbs{display:flex;gap:16px;margin-top:16px;max-width:100%;overflow-x:auto;padding:2px;margin-left:-2px}.thumbs button{flex:none;width:96px;height:72px;padding:0;background:var(--canvas);border:1px solid var(--line);border-radius:8px;overflow:hidden;cursor:pointer}.thumbs button:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}.thumbs button[aria-pressed=true]{border:2px solid #c9a75b}.thumbs img{display:block;width:100%;height:100%;object-fit:cover}.mobile-sku{color:var(--muted);font-size:12px;line-height:18px;margin:12px 0 8px}.mobile-sku b{color:var(--ink);font-weight:500;margin-left:8px;overflow-wrap:anywhere}
@media(min-width:760px){.thumbs{margin-top:30px}.thumbs button{width:112px;height:88px}}.choices .unavailable{opacity:.55;text-decoration:line-through;cursor:not-allowed}.spec .warranty-summary{white-space:pre-line;overflow-wrap:anywhere}.spec summary small{display:block;margin-top:12px;font-size:13px;line-height:18px;color:var(--muted);font-weight:400}.review{border-top:1px solid var(--line);padding:14px 0 0;margin:6px 16px 0}.review h2{font-size:15px;line-height:20px;font-weight:600}.review p,.promoprice{color:var(--muted);font-size:13px;line-height:18px}.review a,.summary button{color:var(--accent);font-size:13px;line-height:18px}.review a{text-decoration:none}.review a:hover{text-decoration:underline}.summary button{border:0;background:none;text-decoration:underline}.review p{margin:4px 0}
@media(max-width:759px){.spec{margin-left:16px;padding-top:24px}.spec details{padding:24px 0}.review{margin-top:14px}}
@media(min-width:760px){.review{margin:6px 48px 0;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:start}.review h2{grid-column:1;grid-row:1}.review p{grid-column:1;grid-row:2}.review a{grid-column:2;grid-row:1;margin-right:32px}}.promoprice{margin-top:4px}
 /* Engagement 1002:9842/9843: bounded published-only cards beneath the
    existing canonical Catalog summary/action band, not a decorative wrapper. */
 .review-preview-list{display:grid;gap:16px;min-width:0;width:calc(100% - 16px);margin:16px auto 0}
 @media(min-width:760px){.review-preview-list{grid-column:1/-1;justify-self:end;width:min(100%,992px);margin:16px 0 0}}
 /* Corroborated PDP no-published-reviews component; do not infer Write eligibility. */
 .review.review-empty{display:block;box-sizing:border-box;max-width:720px;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:23px;margin-top:24px;overflow-wrap:anywhere}
 .review.review-empty h2{font:600 20px/28px var(--font);margin:0 0 8px}
 .review.review-empty .review-empty-message{font:400 16px/22px var(--font);margin:0;color:var(--muted)}
 .review-empty-explainer{box-sizing:border-box;background:var(--subtle);border-radius:8px;padding:24px;min-height:164px;margin-top:28px}
 .review-empty-explainer p{font:500 13px/20px var(--font);color:var(--ink);margin:0 0 8px}
 .review-empty-explainer small{font:400 13px/19px var(--font);color:var(--muted)}
 .review-empty-next{margin-top:28px}
 .review-empty-next p{font:400 13px/19px var(--font);color:var(--muted);margin:0 0 12px}
 .review.review-empty .review-empty-next a{display:inline-flex;align-items:center;color:var(--accent);font:var(--label);min-height:40px;padding:8px 0;margin:0;gap:6px}
 @media(max-width:599px){.review.review-empty{padding:20px 15px}.review-empty-explainer{padding:0;min-height:0;background:transparent;margin-top:24px}.review-empty-next{margin-top:26px}}
</style>
