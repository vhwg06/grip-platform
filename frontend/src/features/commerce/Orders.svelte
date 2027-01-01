<script lang="ts">
  
  import type {ApiOrder, ApiLine, OrderService, LookupOrder} from './api';
  import {createOrderHistoryPager,emptyOrderHistory,ORDER_PAGE_SIZE} from './order-pagination';
  import {orders,cancelMockOrder,addDeliveredExample} from './cart';
  import {money} from './domain';
  import {historicalCommercialRows} from './historical-commercial';
  import {createOrderActionScope,matchesCancellationResult,matchesOrderRefresh} from './order-action-scope';
  import {dateText,errText,navigate,statusLabel,toView} from './order-view';
  import Button from '../../lib/foundation/Button.svelte';
  import StatusBadge from '../../lib/foundation/StatusBadge.svelte';
  import OrderCancellation from './OrderCancellation.svelte';
  import OrderListFulfillment from "./OrderListFulfillment.svelte";
  import Fulfillment from './Fulfillment.svelte';
  import {historicalAllocationLabel,packName,packQuantityLabel,configurationWithoutPack,packUnit,packCompositionLabel} from './purchase-labels';
  import Input from '../../lib/foundation/Input.svelte';
  let {api,path}:{api:OrderService|null;path:string}=$props();
  const bits=$derived(path.split('/').filter(Boolean));const tracking=$derived(bits[1]==='track');
  const id=$derived(tracking?'':bits[1]||'');const cancel=$derived(bits[2]==='cancel');
  let visibleCount=$state(10);let history=$state(emptyOrderHistory<ApiOrder>());
  const historyPager=createOrderHistoryPager<ApiOrder>(state=>history=state);
  const cancellationScope=createOrderActionScope();
  $effect(()=>{void path;return()=>cancellationScope.invalidate();});
  let live=$state<ApiOrder[]>([]),pending=$state(false),loadError=$state(''),actionError=$state(''),nonce=$state(0),busy=$state(false);
  let cancelledRef=$state(''),refreshRequired=$state(false);
  let lookup=$state(''),lookupPhone=$state(''),lookupFailed=$state(false),found=$state<LookupOrder|null>(null),lookupBusy=$state(false);
  let lookupGeneration=0;
  // A result belongs only to the verification inputs and tracking visit that requested it.
  $effect(()=>{void tracking;void lookup;void lookupPhone;lookupGeneration++;found=null;lookupBusy=false;});
  const rows=$derived(api?(id?live:history.orders):$orders.map(toView)); const paged=$derived(api?rows:rows.slice(0,visibleCount));const selected=$derived(rows.find(o=>o.id===id)); const snap=$derived(selected?.checkout_snapshot);
  const listScope=$derived(!!api&&!id&&!tracking);
  const loading=$derived(listScope?history.initialPending:pending);
  const routeError=$derived(listScope?history.initialError:loadError);
  $effect(()=>{const ref=id,service=api,isTracking=tracking;void nonce;visibleCount=10;actionError='';loadError='';refreshRequired=false;live=[];
    if(!service||isTracking){historyPager.clear();pending=false;return;}
    if(!ref){pending=false;void historyPager.start(cursor=>service.listPage(ORDER_PAGE_SIZE,cursor));return ()=>historyPager.cancel();}
    historyPager.clear();let current=true;pending=true;
    service.detail(ref).then(o=>{if(current)live=[o]}).catch(e=>{if(current)loadError=errText(e)}).finally(()=>{if(current)pending=false});
    return ()=>{current=false};
  });
  async function track(e:SubmitEvent){
    e.preventDefault();if(lookupBusy)return;found=null;
    if(api){
      const generation=++lookupGeneration,code=lookup.trim(),phone=lookupPhone.trim();
      const current=()=>generation===lookupGeneration&&tracking&&lookup.trim()===code&&lookupPhone.trim()===phone;
      lookupBusy=true;lookupFailed=false;
      try{const result=await api.lookup(code,phone);if(current())found=result;}
      catch{if(current())lookupFailed=true;}
      finally{if(current())lookupBusy=false;}
      return;
    }
    const needle=lookup.trim().toLowerCase();const hit=rows.find(o=>(o.code||o.id).toLowerCase()===needle||o.id.toLowerCase()===needle);
    if(hit){lookupFailed=false;navigate('/orders/'+encodeURIComponent(hit.id));}else lookupFailed=true;
  }
  async function confirmCancel(){
    if(!selected||busy||!canCancel(selected))return;
    const attempt=cancellationScope.start(selected.id,path),key=attempt.orderId,service=api;
    const current=()=>cancellationScope.current(attempt,path,selected?.id)&&api===service;
    busy=true;actionError='';
    try{
      if(service){
        const result=await service.cancel(key);
        if(!current())return;
        if(!matchesCancellationResult(attempt,result))throw Error('Chưa xác nhận được trạng thái hủy của đơn hàng hiện tại.');
      }else cancelMockOrder(key);
      if(!current())return;
      cancelledRef=key;nonce++;navigate('/orders/'+encodeURIComponent(key));
    }catch(e){
      if(!current())return;
      actionError=errText(e);
      if(service){
        refreshRequired=true;
        try{
          const fresh=await service.detail(key);
          if(current()&&matchesOrderRefresh(attempt,fresh?.id)){live=[fresh];refreshRequired=false;}
        }catch{/* Keep stale actions blocked until this order can be refreshed. */}
      }
    }finally{busy=false;}
  }
  const canCancel=(o:ApiOrder)=>o.can_cancel===true&&!refreshRequired;
  function onRefreshStart(ref:string){if(id===ref)refreshRequired=true;}
  function onRefreshComplete(fresh:ApiOrder){if(id===fresh.id){live=[fresh];refreshRequired=false;}}
  const historical=(l:ApiLine)=>snap?.commercial?.lines?.find(x=>x.product_id===l.product_id&&x.variant_id===l.variant_id);
  const purchasedAmount=(l:ApiLine)=>{const q=historical(l);return q?q.effective_unit_vnd*l.quantity-(q.coupon_vnd||0):l.unit_price_vnd*l.quantity;};
  const gotOrder=(s:string)=>['delivered','completed'].includes(s);
  const orderLink=(o:ApiOrder)=>'#/orders/'+encodeURIComponent(o.id);

</script>
<div class={['gr-commerce',(tracking||cancel||(!id&&!loading&&!rows.length)) && 'narrow',cancel&&'cancel-focus',tracking&&'tracking-focus']}>
  {#if cancel&&selected}<a class="back" href={orderLink(selected)}>Quay lại đơn hàng</a>{:else if id}<a class="back" href="#/orders">← Đơn hàng của tôi</a>{/if}
  {#if loading}<section class="empty" role="status"><h1>Đang tải đơn hàng…</h1></section>
  {:else if routeError}<section class="empty">{#if id&&cancelledRef===id}<h1>Yêu cầu hủy đã thành công</h1><p>Đơn đã được xác nhận hủy, nhưng chưa tải lại được chi tiết mới nhất.</p>{:else}<h1>Chưa tải được đơn hàng</h1>{/if}<p class="error" role="alert">{routeError}</p><Button onclick={()=>nonce++}>Thử lại</Button></section>
  {:else if tracking}
    <h1>Theo dõi đơn hàng</h1>
    <p class="muted tracking-intro">{lookupFailed?'Kiểm tra lại thông tin rồi thử lại.':api?'Nhập thông tin đã dùng khi mua hàng.':'Nhập mã để mở đơn demo thuộc phiên của bạn.'}</p>
    <form class={['tracking-form',lookupFailed&&'tracking-retry']} onsubmit={track}>
      <Input label="Mã đơn hàng" bind:value={lookup} required autocomplete="off"/>
      {#if api}<Input label="Số điện thoại đặt hàng" bind:value={lookupPhone} required type="tel" autocomplete="tel"/>{/if}
      {#if lookupFailed}
        <div class="tracking-error" role="status">
          <strong>Không thể mở đơn hàng</strong>
          <p>{api?'Kiểm tra lại mã đơn và số điện thoại rồi thử lại.':'Kiểm tra lại mã đơn rồi thử lại.'}</p>
        </div>
      {/if}
      <Button class="tracking-action" type="submit" aria-disabled={lookupBusy} aria-busy={lookupBusy}>{lookupBusy?'Đang tra…':lookupFailed?'Thử lại':'Tra cứu đơn hàng'}</Button>
    </form>
    <a class="tracking-history" href="#/orders">← Đơn hàng của tôi</a>
    {#if api&&!lookupFailed}<p class="tracking-privacy muted">Thông tin này chỉ dùng để xác minh quyền xem đơn.</p>{/if}
    {#if found}<div class="panel"><h2>{found.code}</h2><p>{dateText(found.created_at)} · {statusLabel[found.status]||found.status}</p><ul>{#each found.items as it}<li>{it.name} · {it.variant_label||''} × {it.quantity}</li>{/each}</ul><strong>{money(found.total_vnd)}</strong>{#if found.fulfillment_groups?.length}<h3>Nhóm giao nhận</h3><ul>{#each found.fulfillment_groups as g,i}<li><h4>Nhóm {i+1} · {g.label}</h4>{#if g.method==='pickup'}<p>Nhận tại điểm</p>{:else if g.method==='delivery'}<p>Giao hàng</p>{/if}<p>{g.slot} · {({preparing:"Đang chuẩn bị",ready:"Sẵn sàng để nhận",in_transit:"Đang vận chuyển",completed:"Hoàn thành",cancelled:"Đã hủy"} as Record<string,string>)[g.status]||g.status}</p></li>{/each}</ul>{/if}</div>{/if}
  {:else if id&&!selected}<div class="empty"><h1>Đơn hàng không khả dụng</h1><p class="muted">Không tìm thấy đơn trong phiên này.</p><a href="#/orders">Về danh sách đơn hàng</a></div>
  {:else if selected && cancel}
    <OrderCancellation reference={selected.code||selected.id} status={statusLabel[selected.status]||selected.status} eligible={canCancel(selected)} {busy} loadContext={api?()=>api.fulfillment(id):undefined} labelAllocation={a=>selected?historicalAllocationLabel(selected.items,a):''} keep={()=>navigate('/orders/'+encodeURIComponent(selected.id))} confirm={confirmCancel}/>
    {#if actionError}<p class="error" role="alert">{actionError}</p>{#if refreshRequired}<p>Chưa xác nhận được trạng thái mới nhất.</p><Button variant="secondary" onclick={()=>nonce++}>Tải lại đơn hàng</Button>{/if}{/if}
  {:else if selected}
    <div class="page-title"><div class="eyebrow">CHI TIẾT ĐƠN HÀNG</div><h1>{selected.code||selected.id}</h1><p class="muted">Ngày đặt: {dateText(selected.created_at)}</p></div>
    <div class="detail-grid">
      <div class={["panel order-status-hero",gotOrder(selected.status)&&"completed-hero"]}><h2>Trạng thái đơn hàng</h2>
      <span class={['parent-status',gotOrder(selected.status)?'completed-status':['cancelled','canceled'].includes(selected.status)?'cancelled-status':['pending','confirmed','processing','shipping','shipped','in_review'].includes(selected.status)?'active-status':'']}>{statusLabel[selected.status]||selected.status}</span>
      {#if !api}<p class="muted">Đơn demo không có hành trình vận chuyển thực tế.</p>{:else if refreshRequired}<p class="muted" role="status">Đang xác nhận trạng thái đơn hàng mới nhất; thao tác tạm khóa.</p>{/if}</div>
      <section class="stack">
      {#if api}{#key selected.id}<Fulfillment {api} order={selected} orderId={selected.id} {onRefreshStart} {onRefreshComplete}/>{/key}{/if}
      <div class="panel"><h2>Sản phẩm đã mua</h2><ul class="lines">{#each selected.items as l}<li class="historyline"><span><strong>{l.name}</strong>{#if configurationWithoutPack(l.variant_label,l.pack)}<small>{configurationWithoutPack(l.variant_label,l.pack)}</small>{/if}<small>{packName(l.pack)?packQuantityLabel(l.quantity,l.pack,l.pack_details):'Số lượng: '+l.quantity} · {money(l.unit_price_vnd)}/{packName(l.pack)?packUnit(l.pack,l.pack_details):'sp'}</small>{#if packCompositionLabel(l.pack,l.pack_details)}<small>{packCompositionLabel(l.pack,l.pack_details)}</small>{/if}{#if l.sku}<small>SKU: {l.sku}</small>{/if}{#if historical(l)?.automatic?.name}<small>{historical(l)?.automatic?.name}</small>{/if}</span><strong>{money(purchasedAmount(l))}</strong></li>{/each}</ul></div>
      {#if selected.checkout_snapshot?.fulfillment?.method==='pickup'}<div class="panel"><h2>Thông tin nhận tại điểm</h2><p>{selected.customer_name}</p><p>{selected.checkout_snapshot.fulfillment.venue||selected.checkout_snapshot.fulfillment.label}</p>{#if selected.checkout_snapshot.fulfillment.alternate_collector}<p>Người nhận thay: {selected.checkout_snapshot.fulfillment.alternate_collector}</p>{/if}{#if selected.phone}<p>{selected.phone}</p>{/if}{#if selected.note?.trim()}<p class="captured-note"><strong>Ghi chú khi đặt hàng:</strong> {selected.note}</p>{/if}</div>{:else if selected.delivery_address}<div class="panel"><h2>Thông tin giao hàng</h2><p>{selected.customer_name}</p><p>{selected.delivery_address}</p>{#if selected.phone}<p>{selected.phone}</p>{/if}{#if selected.note?.trim()}<p class="captured-note"><strong>Ghi chú khi đặt hàng:</strong> {selected.note}</p>{/if}</div>{/if}
    </section><aside class="panel order-commercial-summary"><h2>Tóm tắt đơn hàng</h2><dl class="rows">{#if snap?.commercial}{#each historicalCommercialRows(snap.commercial) as row (row.key)}<div class={{'captured-discount':row.kind==='amount'&&row.discount&&row.amount>0}}><dt>{row.label}</dt><dd>{#if row.kind==='code'}{row.code}{:else}{row.discount?'−':''}{money(row.amount)}{/if}</dd></div>{/each}{#if snap.assembly_vnd}<div><dt>Lắp ráp</dt><dd>{money(snap.assembly_vnd)}</dd></div>{#if snap.assembly_service}<div><dt>Lịch lắp đặt khi đặt</dt><dd>{snap.assembly_service.slot}</dd></div>{/if}{#each snap.assembly_lines||[] as l}<div><dt>{l.name} · {l.variant_label} × {l.quantity}</dt><dd>{money(l.total_vnd)}</dd></div>{/each}{/if}{#if snap.business}<div><dt>Doanh nghiệp khi đặt</dt><dd>{snap.business.business_name}</dd></div>{/if}{#if snap.handoff}<div><dt>Báo giá nguồn</dt><dd>{snap.handoff.quotation_ref}</dd></div>{/if}{/if}<div class="summary-total"><dt>Tổng đơn hàng</dt><dd>{money(selected.total_vnd)}</dd></div><div><dt>Thanh toán</dt><dd>{selected.payment_method==='cod'?'Khi nhận hàng':selected.payment_method==='sandbox'?'Sandbox (không thu tiền)':(selected.payment_method||'Theo đơn')}</dd></div></dl>
      <div class="stack"><a href={'#/aftersales/new/'+encodeURIComponent(selected.id)}>Hỗ trợ sau mua</a>
      {#if canCancel(selected)}<a href={orderLink(selected)+'/cancel'}>Hủy đơn hàng</a>{/if}</div></aside>
    </div>
  {:else}
    <div class="block-title"><div><h1>Đơn hàng của tôi</h1><p class="muted">Theo dõi trạng thái và xem lại các đơn đã đặt.</p></div><a href="#/orders/track">Tra cứu đơn hàng</a></div>
    {#if !rows.length}<div class="empty"><h2>Bạn chưa có đơn hàng</h2><p class="muted">Đơn hàng mới sẽ xuất hiện tại đây.</p><div class="actions"><a class="call" href="#/catalog">Khám phá sản phẩm</a>{#if !api}<Button variant="secondary" onclick={()=>navigate('/orders/'+addDeliveredExample())}>Xem đơn demo đã giao</Button>{/if}</div></div>
    {:else}<h2>Danh sách đơn hàng</h2><ul class="order-list">{#each paged as o(o.id)}<li><div><small>Đơn hàng · {dateText(o.created_at)}</small><strong>{o.code||o.id}</strong><p>{o.items.map(l=>l.name).join(' · ')}</p></div><div><small>Trạng thái</small><StatusBadge tone={gotOrder(o.status)?'success':'neutral'}>{statusLabel[o.status]||o.status}</StatusBadge></div><OrderListFulfillment {api} orderId={o.id}/><div><small>Tổng cộng</small><strong>{money(o.total_vnd)}</strong></div><a href={orderLink(o)}>Xem đơn →</a></li>{/each}</ul>{#if api}{#if history.moreError}<p class="error" role="alert">{history.moreError}</p>{/if}{#if history.nextCursor!==null}<Button variant="secondary" disabled={history.morePending} aria-busy={history.morePending} onclick={()=>historyPager.more()}>{history.morePending?'Đang tải thêm…':history.moreError?'Thử tải thêm đơn hàng':'Xem thêm đơn hàng'}</Button>{/if}{:else if paged.length<rows.length}<Button variant="secondary" onclick={()=>visibleCount+=10}>Xem thêm đơn hàng</Button>{/if}{/if}
    <a href="#/aftersales">Yêu cầu sau mua</a>
  {/if}
</div>

<style>
.captured-note{white-space:pre-wrap;overflow-wrap:anywhere}
.gr-commerce.tracking-focus{max-width:720px;min-height:calc(100vh - 64px);padding:48px 64px 80px;background:var(--surface)}
.tracking-focus h1{font-size:28px;line-height:34px;margin-bottom:8px}
.tracking-focus .tracking-intro{font-size:14px;line-height:20px;margin:0}
.tracking-form{display:grid;gap:28px;margin:34px 0 0}
.tracking-form :global(.tracking-action){justify-self:start;width:min(194px,100%);margin-top:8px;min-height:48px;justify-content:flex-start}
.tracking-form.tracking-retry :global(.tracking-action){width:min(174px,100%);min-height:44px;margin-top:0}
.tracking-form :global(.tracking-action[aria-disabled=true]){background:var(--subtle);color:var(--muted);cursor:wait}
.tracking-error{padding:14px 20px;min-height:78px;border-radius:8px;background:#f2e3de;color:var(--danger);overflow-wrap:anywhere}
.tracking-error strong{display:block;font-size:16px;line-height:22px}
.tracking-error p{font-size:13px;line-height:18px;margin:4px 0 0}
.tracking-history{display:inline-block;margin-top:28px;font-size:13px;line-height:20px}
.tracking-focus .tracking-privacy{font-size:13px;line-height:20px;margin:38px 0 0}
.tracking-focus .tracking-form~:global(.panel){margin-top:24px}
@media(max-width:650px){
 .gr-commerce.tracking-focus{padding:40px 24px 60px}
 .tracking-form{gap:24px}
 .tracking-form :global(.tracking-action){margin-top:12px}
 .tracking-error{margin-top:4px;min-height:100px;padding:14px 16px}
 .tracking-form.tracking-retry :global(.tracking-action){margin-top:4px}
}

.gr-commerce.cancel-focus{max-width:720px;padding:24px 64px 80px;background:var(--surface)}@media(max-width:600px){.gr-commerce.cancel-focus{padding:24px 24px 60px}}
@media(max-width:650px){.gr-commerce :global(.order-list>li>.fulfillment-summary){flex-basis:100%}}
/* The parent-status well spans the order-detail columns (968:5279/5280,
   5275/5276). Derive only from the existing authoritative selected order;
   don't infer transport milestones or actions from the parent status. */
.panel.order-status-hero{grid-column:1/-1;background:var(--subtle);border:0;border-radius:14px;padding:24px;margin:0;min-width:0;overflow-wrap:anywhere}
.panel.order-status-hero.completed-hero{background:#e6efe7}
.order-status-hero h2{font:500 12px/16px var(--font);color:var(--muted);text-transform:uppercase;margin:0 0 12px;letter-spacing:0}
.order-status-hero .parent-status{display:block;font:600 22px/28px var(--font);color:var(--ink)}
.order-status-hero .active-status{color:var(--accent)}
.order-status-hero .completed-status{color:var(--success)}
.order-status-hero .cancelled-status{color:var(--danger)}
.order-status-hero p{font:var(--label);margin:8px 0 0}
/* Preserve the dedicated reschedule / result screen's previous isolation. */
.detail-grid:has(:global(.editing))>.order-status-hero{display:none}
@media(max-width:650px){
 .detail-grid:has(>.order-status-hero){grid-template-columns:minmax(0,1fr)}
 .panel.order-status-hero{padding:20px}
 .order-status-hero .parent-status{font-size:20px;line-height:26px}
}
/* The Order detail commercial history uses the secondary summary surface
   and separates its actual captured grand total (968:5279/5280). No
   recalculation or current promotion lookup belongs in the presentation. */
aside.panel.order-commercial-summary{background:var(--subtle);border:0;padding:24px}
.order-commercial-summary .captured-discount dd{color:var(--success)}
.order-commercial-summary .summary-total{border-top:1px solid var(--line);padding-top:16px;margin-top:20px;flex-wrap:wrap;gap:4px 12px}
.order-commercial-summary .summary-total dt{color:var(--ink)}
.order-commercial-summary .summary-total dd{color:var(--ink);font-size:28px;line-height:1.2;font-weight:600;margin-inline-start:auto;max-width:100%;overflow-wrap:anywhere}
@media(max-width:650px){aside.panel.order-commercial-summary{padding:20px}.order-commercial-summary .summary-total dd{font-size:24px}}

</style>
