<script lang="ts">
  import {onMount} from 'svelte';
  import {ServiceError} from './api';
  import OrderScheduleResult from './OrderScheduleResult.svelte';
  import type {OrderService,ApiOrder,FulfillmentView,FulfillmentGroup} from './api';
  import {dateText,errText,statusLabel} from './order-view';
  import {refreshOrderDetail} from './order-refresh';
  import {rescheduleResultNotice,type RescheduleWitness} from './reschedule-result';
  import {historicalAllocationLabel} from './purchase-labels';
  import {groupReference} from "./fulfillment-context";
  import OrderSchedule from "./OrderSchedule.svelte";
  import Button from '../../lib/foundation/Button.svelte';
  let {api,order,orderId,onRefreshStart,onRefreshComplete}:{api:OrderService;order:ApiOrder;orderId:string;onRefreshStart:(id:string)=>void;onRefreshComplete:(order:ApiOrder)=>void}=$props();
  let view=$state<FulfillmentView|null>(null),error=$state(''),busy=$state(false),refreshRequired=$state(true),loading=$state(false),groupId=$state(''),slot=$state('');
  let acknowledgedSchedule=$state<RescheduleWitness|null>(null);
  const notice=$derived(rescheduleResultNotice(acknowledgedSchedule,view,refreshRequired));
  let staleAction=$state<{groupId:string;ordinal:string;oldDate:string;message:string}|null>(null);
  const staleCurrent=$derived(!refreshRequired&&staleAction?view?.groups.find(g=>g.id===staleAction?.groupId):undefined);
  const group=$derived(view?.groups.find(g=>g.id===groupId));
  let epoch=0;
  const names:Record<string,string>={created:'Đã tạo',preparing:'Đang chuẩn bị',in_transit:'Đang vận chuyển',ready:'Sẵn sàng để nhận',completed:'Đã hoàn thành',cancelled:'Đã hủy',split:'Tách nhóm giao nhận',rescheduled:'Đã đổi lịch'};
  async function refreshCombined(id:string,preserveError=false){
    const generation=++epoch;refreshRequired=true;loading=true;groupId='';slot='';
    if(!preserveError)error='';
    onRefreshStart(id);
    try{
      const fresh=await refreshOrderDetail(api,id);
      if(generation!==epoch||orderId!==id)return false;
      view=fresh.fulfillment;onRefreshComplete(fresh.order);refreshRequired=false;return true;
    }catch(e){
      if(generation===epoch&&orderId===id){const reason=errText(e);error=preserveError&&error?error+' · Chưa tải lại được trạng thái đơn hàng. '+reason:reason;}
      return false;
    }finally{if(generation===epoch&&orderId===id)loading=false;}
  }
  // The parent keys this component by order ID. Fetch once per mount rather
  // than observing the refreshed order prop, which could recursively reload.
  onMount(()=>{void refreshCombined(orderId);return()=>{epoch++;};});
  async function reschedule(g:FulfillmentGroup){
    if(!slot||!g.reschedule_slots.includes(slot)||busy||loading||refreshRequired)return;
    const id=orderId,newSlot=slot,generation=epoch;
    const witness:RescheduleWitness={groupId:g.id,requestedSlot:newSlot,previousVersion:g.version};
    busy=true;error='';acknowledgedSchedule=null;
    refreshRequired=true;onRefreshStart(id);
    try{
      const next=await api.reschedule(id,g.id,newSlot,g.version);
      if(orderId!==id||generation!==epoch)return;
      // The response acknowledges the write, but the current projection may
      // have changed already. Feedback follows this and every later refresh.
      view=next;acknowledgedSchedule=witness;
      await refreshCombined(id,true);
    }catch(e){
      if(orderId!==id||generation!==epoch)return;
      error=errText(e);
      if(e instanceof ServiceError&&e.status===409)staleAction={groupId:g.id,ordinal:groupReference(g,view?.groups.findIndex(x=>x.id===g.id)??0),oldDate:g.slot,message:error};
      await refreshCombined(id,true);
    }finally{busy=false;}
  }
  async function receipt(){if(busy||loading)return;busy=true;error='';try{const r=await api.receipt(orderId);
    const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='xac-nhan-'+r.reference+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(e){error=errText(e)}finally{busy=false}}
</script>
<section class={["panel stack",{editing:!!groupId||!!staleAction}]}>
{#if staleAction}
  <OrderScheduleResult kind="stale" reference={order.code||order.id} ordinal={staleAction.ordinal} oldDate={staleAction.oldDate} current={staleCurrent} orderStatus={statusLabel[order.status]||order.status} verified={!refreshRequired} {loading} message={staleAction.message} openOrder={()=>{staleAction=null;error=''}} retry={()=>refreshCombined(orderId,true)} selectDate={()=>{if(staleCurrent?.reschedule_slots.length){groupId=staleCurrent.id;slot='';staleAction=null;error=''}}}/>
{:else if group}
  <OrderSchedule reference={order.code||order.id} ordinal={groupReference(group,view?.groups.indexOf(group)??0)} allocations={group.allocations.map(a=>historicalAllocationLabel(order.items,a))} label={group.label} status={names[group.status]||group.status} current={group.slot} days={group.reschedule_slots} bind:value={slot} busy={busy||loading||refreshRequired} keep={()=>{groupId='';slot=''}} confirm={()=>group&&reschedule(group)}/>
{:else}<h2>Nhóm giao nhận</h2>
{#if view}
  {#if !view.groups.length}<p>Đơn này chưa có thông tin giao nhận.</p>{/if}
  {#each view.groups as g,i(g.id)}
   <article class="panel stack"><div><small>Nhóm {i+1} · {g.method==='pickup'?'Nhận tại điểm':'Giao hàng'}</small><h3>{g.label}</h3><strong>{names[g.status]||g.status}</strong><p>Lịch hiện tại: {g.slot}</p></div>
    <ul>{#each g.allocations as a}<li>{historicalAllocationLabel(order.items,a)}</li>{/each}</ul>
    <details><summary>Lịch sử nhóm</summary><ol>{#each g.events as ev}<li>{dateText(ev.created_at)} · {names[ev.event]||ev.event}{ev.slot?' · '+ev.slot:''}</li>{/each}</ol></details>
    {#if g.reschedule_blocked_reason==='ASSEMBLY_REPLAN_REQUIRED'}<p class="muted">Nhóm có lịch lắp đặt đã xác nhận. Liên hệ hỗ trợ để lập lại cả hai lịch.</p>{/if}
    {#if g.reschedule_slots.length&&!refreshRequired}
      <Button variant="secondary" disabled={busy||loading} onclick={()=>{groupId=g.id;slot='';acknowledgedSchedule=null}}>Đổi lịch giao nhận</Button>
    {/if}
   </article>
  {/each}
  {#if view.history.length}<details><summary>Lịch sử đơn hàng</summary><ol>{#each view.history as ev}<li>{dateText(ev.created_at)} · {statusLabel[ev.status]||ev.status}</li>{/each}</ol></details>{/if}
{:else if !error}<p role="status">Đang tải thông tin giao nhận…</p>{/if}
{/if}
{#if !staleAction}{#if notice}<p role="status">{notice}</p>{/if}
{#if error}<p class="error" role="alert">{error}</p>{/if}
{#if refreshRequired&&!loading}<p role="status">Chưa xác nhận được lịch và trạng thái đơn hàng mới nhất. Hãy tải lại trước khi thực hiện thao tác.</p>{/if}
{#if !groupId}<Button variant="secondary" disabled={busy||loading} onclick={()=>refreshCombined(orderId)}>{loading?'Đang tải lại thông tin…':'Tải lại thông tin'}</Button>
<Button variant="secondary" disabled={busy||loading} onclick={receipt}>Tải xác nhận đơn hàng (.json)</Button><small>Không phải hóa đơn thuế hoặc chứng từ thanh toán.</small>{/if}{/if}
</section>

<style>
:global(.gr-commerce:has(.editing)>.page-title),:global(.gr-commerce:has(.editing)>.back),:global(.detail-grid:has(.editing)>aside),:global(.detail-grid:has(.editing)>section>.panel:not(.editing)){display:none}
:global(.gr-commerce:has(.editing) .detail-grid){display:block!important;grid-template-columns:minmax(0,1fr)!important;width:100%!important}:global(.gr-commerce:has(.editing)){max-width:720px;padding:24px 64px 80px;background:var(--surface)} :global(.detail-grid:has(.editing)>section){display:block!important;width:100%!important;max-width:none!important}.panel.editing{border:0!important;background:none!important;padding:0!important;width:100%;max-width:none;margin:0 auto}
@media(max-width:600px){:global(.gr-commerce:has(.editing)){padding:24px 24px 60px}}
</style>