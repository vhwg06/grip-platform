<script lang="ts">
  import type {OrderService,ApiOrder,FulfillmentView,FulfillmentGroup} from './api';
  import {dateText,errText,statusLabel} from './order-view';
  import Button from '../../lib/foundation/Button.svelte';
  let {api,order}:{api:OrderService;order:ApiOrder}=$props();
  let view=$state<FulfillmentView|null>(null),error=$state(''),notice=$state(''),busy=$state(false),refreshRequired=$state(false),reload=$state(0),groupId=$state(''),slot=$state('');
  const names:Record<string,string>={created:'Đã tạo',preparing:'Đang chuẩn bị',in_transit:'Đang vận chuyển',ready:'Sẵn sàng để nhận',completed:'Đã hoàn thành',cancelled:'Đã hủy',split:'Tách nhóm giao nhận',rescheduled:'Đã đổi lịch'};
  $effect(()=>{const id=order.id;void reload;let current=true;view=null;error='';refreshRequired=false;groupId='';slot='';
    api.fulfillment(id).then(v=>{if(current)view=v}).catch(e=>{if(current)error=errText(e)});return()=>{current=false};
  });
  async function reschedule(g:FulfillmentGroup){if(!slot||busy)return;const id=order.id;busy=true;error='';notice='';
    try{const next=await api.reschedule(id,g.id,slot,g.version);if(order.id===id){view=next;groupId='';slot='';notice='Lịch giao nhận đã được cập nhật.'}}catch(e){if(order.id===id){error=errText(e);try{view=await api.fulfillment(id)}catch{refreshRequired=true;}groupId='';slot=''}}finally{busy=false}}
  async function receipt(){if(busy)return;busy=true;error='';try{const r=await api.receipt(order.id);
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
      {#if groupId===g.id}<form class="stack" onsubmit={(e)=>{e.preventDefault();reschedule(g)}}><label class="field">Lịch mới<select required bind:value={slot}><option value="">Chọn ngày</option>{#each g.reschedule_slots as day}<option value={day}>{day}</option>{/each}</select></label><small>Lịch hiện tại được giữ cho tới khi xác nhận thành công.</small><div class="actions"><Button type="submit" disabled={busy||!slot}>Xác nhận đổi lịch</Button><Button variant="secondary" disabled={busy} onclick={()=>{groupId='';slot=''}}>Giữ lịch cũ</Button></div></form>
      {:else}<Button variant="secondary" disabled={busy} onclick={()=>{groupId=g.id;slot='';notice=''}}>Đổi lịch giao nhận</Button>{/if}
    {/if}
   </article>
  {/each}
  {#if view.history.length}<details><summary>Lịch sử đơn hàng</summary><ol>{#each view.history as ev}<li>{dateText(ev.created_at)} · {statusLabel[ev.status]||ev.status}</li>{/each}</ol></details>{/if}
{:else if !error}<p role="status">Đang tải thông tin giao nhận…</p>{/if}
{#if notice}<p role="status">{notice}</p>{/if}
{#if error}<p class="error" role="alert">{error}</p>{#if refreshRequired}<p>Chưa xác nhận được lịch mới nhất. Hãy tải lại trước khi thực hiện thao tác.</p>{/if}<Button variant="secondary" onclick={()=>reload++}>Tải lại thông tin</Button>{/if}
<Button variant="secondary" disabled={busy} onclick={receipt}>Tải xác nhận đơn hàng (.json)</Button><small>Không phải hóa đơn thuế hoặc chứng từ thanh toán.</small>
</section>
