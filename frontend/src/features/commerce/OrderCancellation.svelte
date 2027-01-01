<script lang="ts">
  import type {FulfillmentView} from './api';
  import {fulfillmentDate,fulfillmentState,groupReference} from './fulfillment-context';
  let {reference,status,staff=false,eligible,busy,keep,confirm,loadContext,labelAllocation}:{reference:string;status:string;staff?:boolean;eligible:boolean;busy:boolean;keep:()=>void;confirm:()=>void;loadContext?:()=>Promise<FulfillmentView>;labelAllocation?:(a:{line_id:string;quantity:number})=>string}=$props();
  let view=$state<FulfillmentView|null>(null),loading=$state(false),failure=$state(''),retry=$state(0);
  $effect(()=>{const load=loadContext;void reference;void status;void eligible;void retry;
    if(!load){view=null;loading=false;failure='';return}
    let active=true;view=null;loading=true;failure='';
    load().then(v=>{if(active)view=v}).catch(()=>{if(active)failure='Chưa tải được thông tin nhóm giao nhận.'}).finally(()=>{if(active)loading=false});
    return ()=>{active=false}
  });
</script>
<section class={["cancel-card",{staff,"order-operation-focused":staff}]} aria-labelledby="cancel-title">
  {#if staff}<h1 id="cancel-title" tabindex="-1">Xác nhận hủy đơn</h1>{:else}<h1 id="cancel-title">Hủy đơn hàng?</h1>{/if}
  <p class="context">{staff?reference+' · '+status:'Bạn đang hủy đơn '+reference+'.'}</p>
  <div class="notes">
    <p class="muted">{staff?'Trạng thái hiện tại: '+status:'Trước khi xác nhận'}</p>
    <p>Đơn hàng sẽ dừng xử lý. Thao tác này không thể hoàn tác.</p>
    <p>Hủy đơn không phải là xác nhận hoàn tiền.</p>
    <small>{staff?'Hệ thống kiểm tra lại quyền và trạng thái đơn khi gửi.':'Không hiển thị thời gian hoàn tiền cụ thể.'}</small>
  </div>
  {#if loadContext}
  <section class="cancel-context" aria-label="Nhóm giao nhận của đơn hàng">
    <h2>Nhóm giao nhận của đơn hàng</h2>
    {#if loading}<p role="status">Đang tải nhóm giao nhận…</p>
    {:else if failure}<p role="alert">{failure}</p><button type="button" class="retry" onclick={()=>retry++}>Tải lại nhóm giao nhận</button>
    {:else if view}{#each view.groups as g,i(g.id)}
      <div class="cancel-group"><strong>{groupReference(g,i)} · {fulfillmentState[g.status]||g.status}</strong><small>{g.label} · {fulfillmentDate(g.slot)}</small>
      {#if labelAllocation}<small>{g.allocations.map(labelAllocation).join(' · ')}</small>{/if}</div>
      {:else}<p>Chưa có nhóm giao nhận.</p>{/each}
    {/if}
  </section>
  {/if}
  {#if !eligible}<p role="status">Đơn không còn đủ điều kiện hủy hoặc cần tải lại trạng thái.</p>{/if}
  <div class="cancel-actions"><button type="button" disabled={busy} onclick={keep}>Giữ đơn hàng</button>
    {#if eligible}<button type="button" class="destructive" disabled={busy||loading||!!failure} onclick={confirm}>{busy?'Đang hủy…':'Xác nhận hủy đơn'}</button>{/if}
  </div>
</section>
<p class="terminal">{staff?'Trạng thái có thể thay đổi trước khi yêu cầu được xử lý.':'Hủy là thao tác kết thúc đơn.'}</p>
<style>
.cancel-card{max-width:592px;box-sizing:border-box;background:#f3e5e0;border:1px solid #dbcec2;border-radius:14px;padding:28px;min-height:400px;color:var(--ink);overflow-wrap:anywhere}
.cancel-card.staff{background:var(--surface)}.cancel-card h1{font-size:28px;line-height:1.25;font-weight:600;margin:0 0 12px}.cancel-card .context{margin:0}.notes{margin:20px 0}.notes p{font-size:14px;margin:0 0 10px}.notes .muted,.notes small,.terminal{color:var(--muted);font-size:13px}.notes .muted{margin-bottom:18px}.notes small{display:block;margin-top:28px}.cancel-actions{display:flex;justify-content:space-between;gap:8px;margin:24px 0 8px}.cancel-actions button{background:var(--surface);border:1px solid #dbcec2;border-radius:8px;color:var(--ink);font:var(--label);min-height:48px;padding:0 24px;min-width:156px;cursor:pointer}.cancel-actions .destructive{background:#a83d33;color:white;border-color:transparent}.cancel-actions button:disabled{opacity:.6}.terminal{margin:26px 0}
@media(max-width:600px){.cancel-card{padding:22px 19px;min-height:0}.cancel-card h1{font-size:24px}.cancel-actions{flex-direction:column;margin-top:18px}.cancel-actions button{min-height:44px;width:100%}}
.cancel-context{padding:12px 0 4px;border-top:1px solid #dbcec2;border-bottom:1px solid #dbcec2}.cancel-context h2{font-size:16px;line-height:1.25;margin:0 0 8px}.cancel-group{display:grid;gap:4px;margin:0 0 12px;font-size:13px}.cancel-group small{color:var(--muted);font-size:12px}.cancel-context .retry{font:var(--label);color:var(--accent);border:1px solid var(--line);background:var(--surface);padding:8px;border-radius:6px}.staff .cancel-actions{justify-content:flex-start}
</style>
