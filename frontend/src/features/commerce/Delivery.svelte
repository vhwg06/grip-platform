<script lang="ts">
  import {fulfillment,purchaseContext,emptySelection} from './checkout-state';
  import type {DeliveryOption} from './checkout-state';
  import type {OrderService} from './api';
  import {money} from './domain'; import {draft,errText} from './order-view';
  import {onMount} from 'svelte';
  import {viewer,refreshViewer} from '../accountbiz/session';
  let {api}:{api:OrderService}=$props();
  let options=$state<DeliveryOption[]>([]),error=$state(''),pending=$state(false),retry=$state(0);
  let business=$state<{id:string;name:string;status:string}[]>([]),addresses=$state<{id:string;label:string;contact:string;address:string;primary:boolean}[]>([]);
  let chosenAddress=$state(''),offeredAddress=$state(''),addressNotice=$state(''),addressLoading=$state(true);
  const option=$derived(options.find(o=>o.id===$fulfillment.option_id));
  
  onMount(()=>{let active=true;void refreshViewer().then(async person=>{
    if(!person||!active)return;
    const [bs,xs]=await Promise.all([api.businesses(),api.addresses()]);
    if(!active)return;business=bs.filter(x=>x.status==='active');addresses=xs;
    const preferred=xs.find(a=>a.primary);
    if(preferred&&!$draft.delivery_address.trim()&&!$draft.recipient.trim()){applyAddress(preferred.id);addressNotice='Đã điền địa chỉ mặc định. Bạn có thể sửa thông tin trên đơn này.'}
  }).catch(e=>{if(active)addressNotice='Không tải được sổ địa chỉ. Bạn vẫn có thể nhập thông tin nhận hàng.'}).finally(()=>{if(active)addressLoading=false});return()=>{active=false};});
  $effect(()=>{const zone=$fulfillment.zone;void retry;if(!zone){options=[];return;}let current=true;pending=true;error='';api.options(zone).then(d=>{if(current)options=d.options}).catch(e=>{if(current){options=[];error=errText(e)}}).finally(()=>{if(current)pending=false});return()=>{current=false};});
  function area(value:string){fulfillment.set({...emptySelection(),zone:value})}
  function service(value:string){fulfillment.update(f=>({...f,option_id:value,slot:'',assembly:false,assembly_consent:false,alternate_collector:''}));}
  function applyAddress(value:string){const a=addresses.find(x=>x.id===value);if(a){draft.update(d=>({...d,delivery_address:a.address,recipient:a.contact}));chosenAddress=a.id;offeredAddress='';addressNotice='Đã sao chép thông tin. Sửa đơn này không thay đổi sổ địa chỉ.'}}
  function saved(value:string){if(!value){chosenAddress='';offeredAddress='';return}const a=addresses.find(x=>x.id===value);if(a&&(($draft.delivery_address.trim()&&$draft.delivery_address!==a.address)||($draft.recipient.trim()&&$draft.recipient!==a.contact)))offeredAddress=value;else applyAddress(value);}
  function cancelAddress(){offeredAddress='';}
  function buyer(value:string){const b=business.find(b=>b.id===value);purchaseContext.set(b?{businessId:b.id,businessName:b.name}:null);}
</script>
{#if $purchaseContext?.handoffId}<p class="panel"><strong>Mua cho: {$purchaseContext.businessName||'Doanh nghiệp'}</strong><br/>Từ báo giá: {$purchaseContext.quotationRef||$purchaseContext.handoffId}</p>
{:else if business.length}<label class="field">Ngữ cảnh mua hàng<select value={$purchaseContext?.businessId||''} onchange={e=>buyer(e.currentTarget.value)}><option value="">Mua cá nhân</option>{#each business as b}<option value={b.id}>{b.name}</option>{/each}</select></label>{/if}
{#if !$viewer&&!addressLoading}<p><a class="link" href="#/account/sign-in?returnTo=%2Fcheckout">Đăng nhập để dùng thông tin giao hàng đã lưu</a></p>{/if}
{#if addresses.length}<label class="field">Chọn địa chỉ đã lưu<select value={offeredAddress||chosenAddress} onchange={e=>saved(e.currentTarget.value)}><option value="">Nhập mới</option>{#each addresses as a}<option value={a.id}>{a.label}{a.primary?' (Mặc định)':''} · {a.address}</option>{/each}</select></label>{/if}
{#if offeredAddress}<div class="panel"><p>Thay địa chỉ và người nhận trong đơn này bằng thông tin đã lưu?</p><button type="button" class="link" onclick={()=>applyAddress(offeredAddress)}>Dùng địa chỉ này</button> · <button type="button" class="link" onclick={cancelAddress}>Giữ thông tin hiện tại</button></div>{/if}
{#if addressNotice}<small role="status">{addressNotice}</small>{/if}
<label class="field">Khu vực nhận hàng<select required value={$fulfillment.zone} onchange={e=>area(e.currentTarget.value)}><option value="">Chọn khu vực</option><option value="HCM">TP. Hồ Chí Minh</option><option value="HN">Hà Nội</option><option value="VN">Tỉnh thành khác</option></select></label>
{#if pending}<p role="status">Đang tải lựa chọn nhận hàng…</p>{:else if error}<p class="error" role="alert">{error} <button type="button" class="link" onclick={()=>retry++}>Thử lại</button></p>
{:else if $fulfillment.zone}<label class="field">Hình thức nhận hàng<select required value={$fulfillment.option_id} onchange={e=>service(e.currentTarget.value)}><option value="">Chọn dịch vụ</option>{#each options as o}<option value={o.id} disabled={!o.slots.length}>{o.label} · {money(o.fee_vnd)}</option>{/each}</select></label>{/if}
{#if option}
 <label class="field">Lịch khả dụng<select required bind:value={$fulfillment.slot}><option value="">Chọn ngày</option>{#each option.slots as s}<option value={s}>{s}</option>{/each}</select></label>
 {#if option.method==='pickup'}<label class="field">Người nhận thay (nếu có)<input bind:value={$fulfillment.alternate_collector} maxlength="100"/></label><small>Chỉ đến điểm nhận sau khi có xác nhận sẵn sàng.</small>{/if}
 {#if option.assembly_vnd!=null}<label class="check"><input type="checkbox" bind:checked={$fulfillment.assembly}/>Lắp đặt cùng lịch giao · {money(option.assembly_vnd)}</label>{#if $fulfillment.assembly}<label class="check"><input type="checkbox" required bind:checked={$fulfillment.assembly_consent}/>Tôi đồng ý phí và lịch lắp đặt đã chọn.</label>{/if}{/if}
{/if}
