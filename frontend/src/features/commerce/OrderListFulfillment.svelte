<script lang="ts">
 import type {FulfillmentView,OrderService} from './api';
 import {fulfillmentState,fulfillmentDate,groupReference} from './fulfillment-context';
 let {api,orderId}:{api:OrderService|null;orderId:string}=$props();
 let view=$state<FulfillmentView|null>(null),loading=$state(false),failed=$state(false),retry=$state(0);
 $effect(()=>{
  const source=api,key=orderId;void retry;
  view=null;failed=false;
  if(!source){loading=false;return}
  let active=true;loading=true;
  source.fulfillment(key).then(result=>{if(active)view=result;}).catch(()=>{if(active)failed=true;}).finally(()=>{if(active)loading=false;});
  return ()=>{active=false};
 });
 const method=(value:string)=>value==='pickup'?'Nhận tại điểm':value==='delivery'?'Giao hàng':'Phương thức giao nhận chưa xác định';
</script>
<div class="fulfillment-summary" aria-label="Tóm tắt giao nhận">
 <small>Giao nhận</small>
 {#if !api}<p>Chưa có dữ liệu giao nhận thực tế.</p>
 {:else if loading}<small role="status">Đang tải giao nhận…</small>
 {:else if failed}<small role="alert">Chưa tải được giao nhận.</small><button type="button" onclick={()=>retry++}>Tải lại giao nhận</button>
 {:else if view}
  {#if view.groups.length}
   {#if view.groups.length>1}<strong>{view.groups.length} nhóm giao nhận</strong>{/if}
   {#each view.groups as group,i(group.id)}
    <div class="group-summary">
     <strong>{view.groups.length>1?groupReference(group,i)+' · ':''}{method(group.method)}</strong>
     <small>{fulfillmentState[group.status]||'Trạng thái chưa xác định'}{group.slot?' · '+fulfillmentDate(group.slot):''}</small>
    </div>
   {/each}
  {:else}<small>Chưa có nhóm giao nhận.</small>{/if}
 {/if}
</div>
<style>
.fulfillment-summary{min-width:0;max-width:100%;overflow-wrap:anywhere;display:grid;gap:4px}.fulfillment-summary strong{font-size:13px;font-weight:600;display:block}.fulfillment-summary>small,.group-summary small{font-size:12px;line-height:1.4;color:var(--muted)}.group-summary+.group-summary{margin-top:4px}.fulfillment-summary p{font-size:12px;color:var(--muted);margin:0}.fulfillment-summary button{justify-self:start;color:var(--accent);background:none;border:0;padding:4px 0;text-decoration:underline;cursor:pointer;font:var(--label);font-size:12px}
</style>
