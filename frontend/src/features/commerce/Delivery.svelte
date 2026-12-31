<script lang="ts">
  import {fulfillment,purchaseContext,emptySelection,deliveryOptionsRevision,deliveryPreview} from './checkout-state';
  import {assemblyConsentKey,currentAssemblyConsent} from './assembly-consent';
  import type {DeliveryOption} from './checkout-state';
  import type {OrderService} from './api';
  import {cartLines} from './cart';
  import type {CartLine} from './domain';
  import {money} from './domain'; import {draft,errText,checkoutDeliveryIntent} from './order-view';
  import {onMount,type Snippet} from 'svelte';
  import {get} from 'svelte/store';
  import {reconcileDeliverySelection} from './delivery-selection';
  import {readCheckoutAccountResource} from './checkout-account-read';
  import {savedAddressNeedsConfirmation,savedAddressChoicePending,copySavedDeliveryAddress,uniqueSavedDeliveryAddress} from './saved-address-choice';
  import {viewer,refreshViewer} from '../accountbiz/session';
  import type {BuyerFieldErrors} from './buyer-validation';
  let {api,children,errors,addressChoicePending=$bindable(false)}:{api:OrderService;children?:Snippet;errors?:BuyerFieldErrors;addressChoicePending?:boolean}=$props();
  let options=$state<DeliveryOption[]>([]),error=$state(''),pending=$state(false),retry=$state(0),selectionNotice=$state('');
  let business=$state<{id:string;name:string;status:string}[]>([]),addresses=$state<{id:string;label:string;contact:string;address:string;primary:boolean}[]>([]);
  let addressesOwner=$state<string|null>(null);
  let chosenAddress=$state(''),offeredAddress=$state(''),addressNotice=$state(''),addressLoading=$state(true),businessLoaded=$state(false);
  let viewerVerified=$state(false),viewerFailed=$state(false),businessFailed=$state(false),addressFailed=$state(false),businessRetry=$state(0),addressRetry=$state(0);
  const option=$derived(options.find(o=>o.id===$fulfillment.option_id&&o.zone===$fulfillment.zone));
  const contextUnavailable=$derived(businessLoaded&&!!$purchaseContext&&!business.some(b=>b.id===$purchaseContext?.businessId));
  $effect(()=>{deliveryPreview.set(!pending&&!error&&option?.slots.length?option:null);});
  const selectedZone=$derived($fulfillment.zone);
  $effect(()=>{addressChoicePending=savedAddressChoicePending(offeredAddress,$fulfillment.method);});
  
  let alive=false;
  async function checkViewer(){
    viewerVerified=false;viewerFailed=false;addressLoading=true;
    try{const person=await refreshViewer();if(alive){viewerVerified=true;if(!person)addressLoading=false;}}
    catch{if(alive){viewerFailed=true;addressLoading=false;}}
  }
  onMount(()=>{alive=true;void checkViewer();return()=>{alive=false;addressChoicePending=false;deliveryPreview.set(null)};});
  $effect(()=>{
    const id=$viewer?.id;void businessRetry;
    business=[];businessLoaded=false;businessFailed=false;
    if(!viewerVerified||!id)return;
    let active=true;
    void readCheckoutAccountResource(()=>api.businesses(),result=>{
      if(result.status==='error'){businessFailed=true;return;}
      business=result.data.filter(x=>x.status==='active');businessLoaded=true;
    },()=>active&&get(viewer)?.id===id);
    return()=>{active=false};
  });
  $effect(()=>{
    const id=$viewer?.id;void addressRetry;
    addresses=[];addressesOwner=null;chosenAddress='';offeredAddress='';addressNotice='';addressFailed=false;
    if(!viewerVerified)return;
    if(!id){addressLoading=false;return;}
    let active=true;addressLoading=true;
    void readCheckoutAccountResource(()=>api.addresses(),result=>{
      addressLoading=false;
      if(result.status==='error'){addressFailed=true;return;}
      addresses=result.data;addressesOwner=id;
    },()=>active&&get(viewer)?.id===id);
    return()=>{active=false};
  });
  $effect(()=>{
    const actor=$viewer?.id;
    if(!viewerVerified||addressLoading||addressFailed||offeredAddress)return;
    // A successful same-owner read can prefill only an untouched delivery
    // draft. A pickup read is deferred until delivery fields become relevant.
    const preferred=checkoutDeliveryIntent.defaultCandidate($draft,$fulfillment.method,actor,addressesOwner,addresses);
    if(preferred&&applyAddress(preferred.id))
      addressNotice='Đã điền địa chỉ mặc định. Bạn có thể sửa thông tin trên đơn này.';
  });
  $effect(()=>{
    const zone=selectedZone;void retry;void $deliveryOptionsRevision;
    selectionNotice='';
    if(!zone){options=[];pending=false;error='';return;}
    let current=true;pending=true;error='';
    const active=()=>current&&get(fulfillment).zone===zone;
    api.options(zone).then(d=>{
      if(!active())return;
      options=d.options;
      const recovery=reconcileDeliverySelection(get(fulfillment),d.options);
      if(recovery.reason){
        fulfillment.set(recovery.selection);
        selectionNotice=recovery.reason==='service'?'Dịch vụ đã chọn không còn khả dụng. Vui lòng chọn lại.':'Lịch đã chọn không còn khả dụng. Vui lòng chọn ngày khác.';
      }
    }).catch(e=>{if(active()){options=[];error=errText(e)}}).finally(()=>{if(active())pending=false});
    return()=>{current=false};
  });
  function area(value:string){selectionNotice='';deliveryPreview.set(null);fulfillment.update(f=>({...emptySelection(),zone:value,assembly_lines:f.assembly_lines}));}
  function service(value:string){selectionNotice='';deliveryPreview.set(null);const selected=options.find(o=>o.id===value);fulfillment.update(f=>({...f,option_id:value,method:selected?.method||'',slot:'',assembly_lines:selected?.assembly_vnd!=null?f.assembly_lines.filter(a=>selected.assembly_eligible_variants.some(v=>v.product_id===a.product_id&&v.variant_id===a.variant_id)):[],assembly_unit_fee_vnd:selected?.assembly_vnd??null,assembly_consent_key:null,alternate_collector:''}));}
  const eligible=$derived($cartLines.filter(l=>option?.assembly_eligible_variants?.some(x=>x.product_id===l.id&&x.variant_id===l.variantId)));
  const selectedQty=(l:CartLine)=>$fulfillment.assembly_lines.find(x=>x.product_id===l.id&&x.variant_id===l.variantId)?.quantity||0;
  function setAssembly(l:CartLine,n:number){if(!l.variantId)return; const q=Math.max(0,Math.min(l.quantity,Math.trunc(n)||0));fulfillment.update(f=>({...f,assembly_lines:[...f.assembly_lines.filter(x=>x.product_id!==l.id||x.variant_id!==l.variantId),...(q?[{product_id:l.id,variant_id:l.variantId!,quantity:q}]:[])],assembly_consent_key:null}));}
  $effect(()=>{if(!option)return;const allowed=eligible;const current=$fulfillment.assembly_lines;const next=current.flatMap(x=>{const l=allowed.find(l=>l.id===x.product_id&&l.variantId===x.variant_id);return l?[{...x,quantity:Math.min(l.quantity,x.quantity)}]:[]});
     const fee=option.assembly_vnd??null;if(JSON.stringify(next)!==JSON.stringify(current)||$fulfillment.assembly_unit_fee_vnd!==fee)fulfillment.update(f=>({...f,assembly_lines:next,assembly_unit_fee_vnd:fee,assembly_consent_key:null}));});
  const consentCurrent=$derived(currentAssemblyConsent($fulfillment,$cartLines));
  function acknowledge(checked:boolean){fulfillment.update(f=>({...f,assembly_consent_key:checked?assemblyConsentKey(f,$cartLines):null}));}
  function currentAddressOwner(){return viewerVerified&&!addressLoading&&!addressFailed&&addressesOwner!==null&&addressesOwner===get(viewer)?.id;}
  function applyAddress(value:string){
    if(!currentAddressOwner())return false;
    const a=uniqueSavedDeliveryAddress(addresses,value);if(!a)return false;
    checkoutDeliveryIntent.claim();
    draft.update(d=>copySavedDeliveryAddress(d,a));chosenAddress=a.id;offeredAddress='';addressNotice='Đã sao chép thông tin. Sửa đơn này không thay đổi sổ địa chỉ.';return true;
  }
  function saved(value:string){
    if(!currentAddressOwner())return;
    if(!value){checkoutDeliveryIntent.claim();chosenAddress='';offeredAddress='';return}
    const a=uniqueSavedDeliveryAddress(addresses,value);
    if(!a){offeredAddress='';return}
    if(savedAddressNeedsConfirmation($draft,a))offeredAddress=value;else applyAddress(value);
  }
  function cancelAddress(){offeredAddress='';}
  function buyer(value:string){const b=business.find(b=>b.id===value);purchaseContext.set(b?{businessId:b.id,businessName:b.name}:null);}
</script>
{#if viewerFailed}<p class="error" role="alert">Chưa kiểm tra được thông tin tài khoản. Bạn vẫn có thể nhập thông tin giao nhận. <button type="button" class="link" onclick={checkViewer}>Thử lại</button></p>{/if}
{#if businessFailed}<p class="error" role="alert">Không tải được danh sách doanh nghiệp. <button type="button" class="link" onclick={()=>businessRetry++}>Thử lại</button></p>{/if}
{#if contextUnavailable}<p class="error" role="alert">Ngữ cảnh doanh nghiệp hiện không khả dụng. {#if $purchaseContext?.handoffId}Quay về báo giá để kiểm tra lựa chọn.{:else}Chọn mua cá nhân hoặc một doanh nghiệp đang hoạt động.{/if}</p>{/if}
{#if !$purchaseContext?.handoffId&&(business.length||contextUnavailable)}<label class="field">Ngữ cảnh mua hàng<select id="checkout-business" value={$purchaseContext?.businessId||''} onchange={e=>buyer(e.currentTarget.value)}>{#if contextUnavailable}<option value={$purchaseContext?.businessId} disabled>{$purchaseContext?.businessName||'Doanh nghiệp'} · Không khả dụng</option>{/if}<option value="">Mua cá nhân</option>{#each business as b}<option value={b.id}>{b.name}</option>{/each}</select></label>{/if}
{#if !$viewer&&!addressLoading}<p><a class="link" href="#/account/sign-in?returnTo=%2Fcheckout">Đăng nhập để dùng thông tin giao hàng đã lưu</a></p>{/if}
{#if addressFailed&&$fulfillment.method!=='pickup'}<p class="error" role="alert">Không tải được sổ địa chỉ. Bạn vẫn có thể nhập thông tin nhận hàng. <button type="button" class="link" onclick={()=>addressRetry++}>Thử lại</button></p>{/if}
{#if addresses.length&&$fulfillment.method!=='pickup'}<label class="field">Chọn địa chỉ đã lưu<select value={offeredAddress||chosenAddress} onchange={e=>saved(e.currentTarget.value)}><option value="">Nhập mới</option>{#each addresses as a}<option value={a.id}>{a.label}{a.primary?' (Mặc định)':''} · {a.address}</option>{/each}</select></label>{/if}
{#if offeredAddress&&$fulfillment.method!=='pickup'}<div class="panel" data-saved-address-confirmation><p>Thay địa chỉ và người nhận trong đơn này bằng thông tin đã lưu?</p><button type="button" class="link" onclick={()=>applyAddress(offeredAddress)}>Dùng địa chỉ này</button> · <button type="button" class="link" onclick={cancelAddress}>Giữ thông tin hiện tại</button></div>{/if}
{#if addressNotice&&$fulfillment.method!=='pickup'}<small role="status">{addressNotice}</small>{/if}
{@render children?.()}
<div class="field"><label for="buyer-zone">Khu vực nhận hàng</label><select id="buyer-zone" aria-invalid={errors?.zone?true:undefined} aria-describedby={errors?.zone?'buyer-zone-error':undefined} required value={$fulfillment.zone} onchange={e=>area(e.currentTarget.value)}><option value="">Chọn khu vực</option><option value="HCM">TP. Hồ Chí Minh</option><option value="HN">Hà Nội</option><option value="VN">Tỉnh thành khác</option></select>{#if errors?.zone}<small id="buyer-zone-error" class="field-error">{errors.zone}</small>{/if}</div>
{#if pending}<p role="status">Đang tải lựa chọn nhận hàng…</p>{:else if error}<p class="error" role="alert">{error} <button type="button" class="link" onclick={()=>retry++}>Thử lại</button></p>
{:else if $fulfillment.zone}<div class="field"><label for="buyer-service">Hình thức nhận hàng</label><select id="buyer-service" aria-invalid={errors?.service?true:undefined} aria-describedby={errors?.service?'buyer-service-error':undefined} required value={$fulfillment.option_id} onchange={e=>service(e.currentTarget.value)}><option value="">Chọn dịch vụ</option>{#each options as o}<option value={o.id} disabled={!o.slots.length}>{o.label} · {money(o.fee_vnd)}</option>{/each}</select>{#if errors?.service}<small id="buyer-service-error" class="field-error">{errors.service}</small>{/if}</div>{/if}
{#if selectionNotice&&!pending&&!error&&(!$fulfillment.option_id||!$fulfillment.slot)}<p role="status">{selectionNotice}</p>{/if}
{#if option&&!pending&&!error}
 <div class="delivery-estimate" role="status"><strong>{option.label}</strong><span>Phí dịch vụ dự kiến: {money(option.fee_vnd)}</span>{#if $fulfillment.slot}<span>Lịch đã chọn: {$fulfillment.slot}</span>{/if}<small>Kiểm tra lại phí và lịch trước khi thanh toán.</small></div>
 <div class="field"><label for="buyer-slot">Lịch khả dụng</label><select id="buyer-slot" aria-invalid={errors?.slot?true:undefined} aria-describedby={errors?.slot?'buyer-slot-error':undefined} required bind:value={$fulfillment.slot}><option value="">Chọn ngày</option>{#each option.slots as s}<option value={s}>{s}</option>{/each}</select>{#if errors?.slot}<small id="buyer-slot-error" class="field-error">{errors.slot}</small>{/if}</div>
 {#if option.method==='pickup'}<p><strong>Điểm nhận:</strong> {option.venue||option.label}</p><label class="field">Người nhận thay (nếu có)<input bind:value={$fulfillment.alternate_collector} maxlength="100"/></label><small>Chỉ đến điểm nhận sau khi có xác nhận sẵn sàng.</small>{/if}
 {#if option.assembly_vnd!=null&&eligible.length}<fieldset class="panel stack"><legend>Lắp đặt theo sản phẩm · {money(option.assembly_vnd)}/sp</legend>{#each eligible as l(l.key)}
   <label class="check"><input type="checkbox" checked={selectedQty(l)>0} onchange={e=>setAssembly(l,e.currentTarget.checked?l.quantity:0)}/>Lắp đặt {l.name} · {l.variant||l.variantId}</label>
   {#if selectedQty(l)>0}<label class="field">Số lượng lắp đặt · {l.name} · {l.variant||l.variantId}<select value={selectedQty(l)} onchange={e=>setAssembly(l,Number(e.currentTarget.value))}>{#each Array.from({length:l.quantity},(_,i)=>i+1) as n}<option value={n}>{n}</option>{/each}</select></label>{/if}
  {/each}{#if $fulfillment.assembly_lines.length}<p>Phí lắp đặt dự kiến: {money($fulfillment.assembly_lines.reduce((n,l)=>n+l.quantity,0)*option.assembly_vnd)}</p><p>Lịch lắp đặt cùng ngày giao đã chọn: {$fulfillment.slot||'Chưa chọn ngày'}</p><label class="check"><input id="buyer-assembly" aria-invalid={errors?.assembly?true:undefined} aria-describedby={!consentCurrent?'buyer-assembly-error':undefined} type="checkbox" required checked={consentCurrent} disabled={pending||!assemblyConsentKey($fulfillment,$cartLines)} onchange={e=>acknowledge(e.currentTarget.checked)}/>Tôi đồng ý phí và lịch lắp đặt đã chọn.</label>{#if !consentCurrent}<small id="buyer-assembly-error" class={errors?.assembly?"field-error":""} role="status">Vui lòng xác nhận phí, ngày và sản phẩm lắp đặt hiện tại trước khi tiếp tục.</small>{/if}{/if}</fieldset>{/if}
{/if}

<style>
.field-error{color:var(--danger)}
.field select[aria-invalid=true]{outline:2px solid var(--danger);outline-offset:-2px}
</style>
