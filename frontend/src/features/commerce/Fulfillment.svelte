<script lang="ts">
  import {untrack} from 'svelte';
  import type {OrderService,ApiOrder,FulfillmentView,FulfillmentGroup} from './api';
  import {dateText,errText,statusLabel} from './order-view';
  import {refreshOrderDetail} from './order-refresh';
  import Button from '../../lib/foundation/Button.svelte';
  let {api,order,orderId,onRefreshStart,onRefreshComplete}:{api:OrderService;order:ApiOrder;orderId:string;onRefreshStart:(id:string)=>void;onRefreshComplete:(order:ApiOrder)=>void}=$props();
  let view=$state<FulfillmentView|null>(null),error=$state(''),notice=$state(''),busy=$state(false),refreshRequired=$state(true),loading=$state(false),groupId=$state(''),slot=$state('');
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
  // Use the stable scalar ID rather than the refreshed order object; publishing
  // new details to the parent must not recursively trigger another fetch.
  $effect(()=>{const id=orderId;untrack(()=>{view=null;error='';notice='';void refreshCombined(id);});return()=>{epoch++;};});
  async function reschedule(g:FulfillmentGroup){
    if(!slot||busy||loading||refreshRequired)return;
    const id=orderId,newSlot=slot,generation=epoch;busy=true;error='';notice='';
    refreshRequired=true;onRefreshStart(id);
    try{
      const next=await api.reschedule(id,g.id,newSlot,g.version);
      if(orderId!==id||generation!==epoch)return;
      // The mutation response is known successful, not optimistic. Keep its
      // canonical slot as evidence if the follow-up refresh is unavailable.
      view=next;notice='Lịch giao nhận đã được cập nhật.';
      await refreshCombined(id,true);
    }catch(e){
      if(orderId!==id||generation!==epoch)return;
      error=errText(e);await refreshCombined(id,true);
    }finally{busy=false;}
  }
  async function receipt(){if(busy||loading)return;busy=true;error='';try{const r=await api.receipt(orderId);
    const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='xac-nhan-'+r.reference+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(e){error=errText(e)}finally{busy=false}}
</script>
<section class="panel stack"><h2>Nhóm giao nhận</h2>
{#if view}
  {#if !view.groups.length}<p>Đơn này chưa có thông tin giao nhận.</p>{/if}
  {#each view.groups as g,i(g.id)}
   <article class="panel stack"><div><small>Nhóm {i+1} · {g.method==='pickup'?'Nhận tại điểm':'Giao hàng'}</small><h3>{g.label}</h3><strong>{names[g.status]||g.status}</strong><p>Lịch hiện tại: {g.slot}</p></div>
    <ul>{#each g.allocations as a}<li>{order.items.find(l=>l.line_id===a.line_id)?.name||'Sản phẩm đã mua'} × {a.quantity}</li>{/each}</ul>
    <details><summary>Lịch sử nhóm</summary><ol>{#each g.events as ev}<li>{dateText(ev.created_at)} · {names[ev.event]||ev.event}{ev.slot?' · '+ev.slot:''}</li>{/each}</ol></details>
    {#if g.reschedule_blocked_reason==='ASSEMBLY_REPLAN_REQUIRED'}<p class="muted">Nhóm có lịch lắp đặt đã xác nhận. Liên hệ hỗ trợ để lập lại cả hai lịch.</p>{/if}
    {#if g.reschedule_slots.length&&!refreshRequired}
      {#if groupId===g.id}<form class="stack" onsubmit={(e)=>{e.preventDefault();reschedule(g)}}><label class="field">Lịch mới<select required bind:value={slot}><option value="">Chọn ngày</option>{#each g.reschedule_slots as day}<option value={day}>{day}</option>{/each}</select></label><small>Lịch hiện tại được giữ cho tới khi xác nhận thành công.</small><div class="actions"><Button type="submit" disabled={busy||loading||!slot}>Xác nhận đổi lịch</Button><Button variant="secondary" disabled={busy} onclick={()=>{groupId='';slot=''}}>Giữ lịch cũ</Button></div></form>
      {:else}<Button variant="secondary" disabled={busy||loading} onclick={()=>{groupId=g.id;slot='';notice=''}}>Đổi lịch giao nhận</Button>{/if}
    {/if}
   </article>
  {/each}
  {#if view.history.length}<details><summary>Lịch sử đơn hàng</summary><ol>{#each view.history as ev}<li>{dateText(ev.created_at)} · {statusLabel[ev.status]||ev.status}</li>{/each}</ol></details>{/if}
{:else if !error}<p role="status">Đang tải thông tin giao nhận…</p>{/if}
{#if notice}<p role="status">{notice}</p>{/if}
{#if error}<p class="error" role="alert">{error}</p>{/if}
{#if refreshRequired&&!loading}<p role="status">Chưa xác nhận được lịch và trạng thái đơn hàng mới nhất. Hãy tải lại trước khi thực hiện thao tác.</p>{/if}
<Button variant="secondary" disabled={busy||loading} onclick={()=>refreshCombined(orderId)}>{loading?'Đang tải lại thông tin…':'Tải lại thông tin'}</Button>
<Button variant="secondary" disabled={busy||loading} onclick={receipt}>Tải xác nhận đơn hàng (.json)</Button><small>Không phải hóa đơn thuế hoặc chứng từ thanh toán.</small>
</section>
