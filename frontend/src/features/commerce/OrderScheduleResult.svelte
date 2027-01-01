<script lang="ts">
 import {tick} from 'svelte';
 import {fulfillmentDate,fulfillmentState} from './fulfillment-context';
 type CurrentGroup={slot:string;status:string;reschedule_slots?:string[];events:{event:string;slot:string;created_at:string}[]};
 let {kind,reference,ordinal,oldDate,acceptedDate='',current,orderStatus,verified,loading=false,message='',openOrder,openList,retry,selectDate}:{kind:'success'|'stale';reference:string;ordinal:string;oldDate:string;acceptedDate?:string;current?:CurrentGroup;orderStatus:string;verified:boolean;loading?:boolean;message?:string;openOrder:()=>void;openList?:()=>void;retry:()=>void;selectDate?:()=>void}=$props();
 let heading=$state<HTMLHeadingElement>();
 const label=$derived(current&&(fulfillmentState[current.status]||current.status));
 const events=$derived(current?.events.filter(e=>e.event==='rescheduled')||[]);
 const date=(iso:string)=>{const d=new Date(iso);return Number.isNaN(d.getTime())?iso:d.toLocaleString('vi-VN')};
 $effect(()=>{if(heading)void tick().then(()=>{heading?.focus({preventScroll:true});heading?.closest('.result')?.scrollIntoView({block:'start'});});});
</script>
<section class={["result",{stale:kind==='stale'}]} aria-label="Kết quả đổi lịch giao nhận" aria-busy={loading}>
 <button class="text-button" type="button" disabled={kind==='success'&&loading} onclick={openOrder}>Quay lại đơn hàng</button>
 {#if kind==='success'}
  <div class="result-card">
   <h1 tabindex="-1" bind:this={heading} aria-live="polite">Đã cập nhật lịch giao</h1>
   <p class="reference">{reference} · {ordinal}</p>
   {#if acceptedDate}<p class="new-date">Lịch mới: {fulfillmentDate(acceptedDate)}</p>{/if}
   <p class="muted">{verified?'Đã đọc lại trạng thái mới nhất sau khi cập nhật.':loading?'Đang đọc lại trạng thái mới nhất…':'Lệnh đã thành công, chưa xác nhận được trạng thái mới nhất.'}</p>
   {#if verified}<p class="success-text">Đơn: {orderStatus}{#if label} · {ordinal}: {label}{/if}</p>{#if current?.slot&&current.slot!==acceptedDate}<p>Lịch hiện tại: {fulfillmentDate(current.slot)}</p>{/if}{/if}
   {#if !verified&&!loading&&message}<p role="alert" class="readback-error">{message} Hãy thử tải lại trước khi mở đơn hàng.</p>{/if}
   {#if !verified&&!loading}<button type="button" class="neutral" onclick={retry}>Tải lại trạng thái</button>{/if}
   <div class="actions"><button type="button" class="primary" onclick={openOrder} disabled={loading}>Mở đơn hàng</button>{#if openList}<button class="neutral" type="button" onclick={openList}>Quay lại danh sách</button>{/if}</div>
   <small>Cập nhật chỉ áp dụng cho {ordinal}.</small>
  </div>
  <section class="activity"><h2>Lịch sử đổi lịch</h2><p>Lịch cũ: {fulfillmentDate(oldDate)}</p>{#if acceptedDate}<p class="accent">Lịch mới: {fulfillmentDate(acceptedDate)}</p>{/if}
   {#if verified&&events.length}<ol>{#each events as e}<li>{date(e.created_at)} · {e.slot?fulfillmentDate(e.slot):'Đã đổi lịch'}</li>{/each}</ol>{:else if !verified}<p>Chưa xác nhận lại nhật ký hiện tại.</p>{/if}
  </section>
 {:else}
  <div class="warning" role="alert">
   <small>ĐƠN HÀNG ĐÃ THAY ĐỔI</small>
   <h1 tabindex="-1" bind:this={heading}>{verified&&current&&!current.reschedule_slots?.length?'Thao tác không còn khả dụng':'Không thể cập nhật lịch đã chọn'}</h1>
   <p>{message||'Thông tin giao nhận đã thay đổi trước khi yêu cầu được xử lý.'}</p>
   <p class="warning-note">{verified?'Trạng thái mới nhất đã được tải lại.':loading?'Đang tải lại trạng thái…':'Chưa tải lại được trạng thái mới nhất. Không thể gửi lại lúc này.'}</p>
  </div>
  <section class="current">
    <strong>{reference}</strong>{#if verified}<p class="accent">{orderStatus}</p>
      {#if current}<p><strong>{ordinal} · {label}</strong> · Lịch hiện tại: {fulfillmentDate(current.slot)}</p>
        {#if current.reschedule_slots?.length}<p>Vẫn có ngày khả dụng. Cần chọn lại từ lịch mới nhất.</p>{:else}<p>Nhóm này hiện không có ngày đổi lịch khả dụng.</p>{/if}
      {:else}<p>Không tìm thấy nhóm giao nhận trước đó trong trạng thái mới.</p>{/if}
    {:else}<p>Trạng thái đang được xác minh.</p>{/if}
  </section>
  <div class="actions">{#if verified&&current?.reschedule_slots?.length&&selectDate}<button type="button" class="primary" onclick={selectDate}>Chọn lại ngày giao nhận</button>{/if}{#if !verified&&!loading}<button type="button" class="neutral" onclick={retry}>Tải lại trạng thái</button>{/if}<button type="button" class="text-button" onclick={openOrder}>Xem lại đơn hàng</button></div>
 {/if}
</section>
<style>
.result{width:100%;max-width:592px;margin:0 auto;min-width:0;overflow-wrap:anywhere;scroll-margin-top:70px;color:var(--ink)}.result h1{font-size:24px;line-height:1.3;letter-spacing:-.3px;margin:0 0 12px}.result h2{font-size:18px;line-height:1.3;margin:0 0 16px}.result p{margin:0 0 16px;font-size:14px}.result-card,.warning,.current,.activity{border-radius:14px;padding:24px;margin:16px 0 28px}.result-card{background:var(--surface);border:1px solid var(--line);min-height:380px}.result-card h1,.success-text{color:#27674d}.reference,.accent{color:var(--accent)}.result-card .new-date{margin-top:28px;font-size:16px;font-weight:600}.result-card small,.activity p,.muted{color:var(--muted);font-size:13px}.actions{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:22px 0}.result-card .actions{margin-top:44px}.result button{font:var(--label);cursor:pointer;padding:0 16px;min-height:44px;max-width:100%;border-radius:8px;border:1px solid var(--line);background:var(--surface);color:var(--ink)}.result .text-button{background:none;color:var(--accent);padding:0;border:0;min-height:28px;text-align:left}.result button:disabled{opacity:.55;cursor:not-allowed}.readback-error{color:#a83d33}.result .primary{background:var(--accent);color:white;border-color:transparent}.activity,.current{background:#f0ebe4}.activity{max-width:400px}.activity ol{padding-left:18px;margin:0;font-size:13px;color:var(--muted)}.warning{background:#f3e5e0;min-height:210px}.warning small,.warning-note{color:#a83d33}.warning h1{margin-top:10px}.warning .warning-note{margin-top:24px}.current p{margin:6px 0 0}.stale .actions{margin-top:20px}
@media(max-width:600px){.result-card,.warning,.current,.activity{padding:20px;margin:12px 0 24px}.result h1{font-size:22px}.result-card{min-height:0}.result-card .actions{margin-top:32px;align-items:flex-start;flex-direction:column}.warning{min-height:200px}.result .actions{gap:8px}.result button{min-height:40px}}
/* Public stale result reference 968:5291/5292. Use minimums, not a fixed
   height: real messages, current group and slot may require more space. */
.stale .warning{background:#f3e4df;min-height:218px;margin-top:22px;margin-bottom:42px}
.stale .current{background:#f1ece4;border-radius:10px;padding:20px}
@media(max-width:600px){.stale .warning{min-height:250px;margin-top:16px;margin-bottom:28px}.stale .current{padding:16px}}
</style>
