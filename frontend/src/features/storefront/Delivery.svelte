<script lang="ts">
 import {fulfillmentOptions,type FulfillmentOption} from './repository';import {formatPrice} from './catalog';
 let {live}:{live:boolean}=$props(),zone=$state(''),method=$state<'delivery'|'pickup'|''>(''),busy=$state(false),error=$state(false),items=$state<FulfillmentOption[]>([]),revision=$state(0);
 const methods=[{id:'delivery',label:'Giao hàng',help:'Chọn khu vực để xem thời gian giao'},{id:'pickup',label:'Nhận tại cửa hàng',help:'Chọn khu vực để xem điểm nhận'}] as const;
 let available=$derived(items.filter(o=>o.method===method));
 $effect(()=>{const z=zone,m=method;void revision;items=[];error=false;busy=false;if(!live||!z||!m)return;const ctl=new AbortController();busy=true;
   fulfillmentOptions(z,ctl.signal).then(r=>{if(!ctl.signal.aborted)items=r.options.filter(o=>o.slots?.length)}).catch(()=>{if(!ctl.signal.aborted)error=true}).finally(()=>{if(!ctl.signal.aborted)busy=false});return()=>ctl.abort()});
 function toggle(id:'delivery'|'pickup'){method=method===id?'':id}
</script>
<section class="delivery" aria-label="Giao hàng và nhận tại điểm">
 {#each methods as item}
  <button class="destination" aria-expanded={method===item.id} aria-controls={'destination-'+item.id} onclick={()=>toggle(item.id)}><strong>{item.label}</strong><span>{item.help}</span><span class="arrow" aria-hidden="true">{method===item.id?'⌃':'→'}</span></button>
  <div id={'destination-'+item.id} class="options" hidden={method!==item.id}>
   {#if method===item.id}
    {#if live}<label>Khu vực <select bind:value={zone}><option value="">Chọn tỉnh thành</option><option value="HCM">TP. Hồ Chí Minh</option><option value="HN">Hà Nội</option><option value="VN">Tỉnh thành khác</option></select></label>
     {#if busy}<small role="status">Đang kiểm tra khu vực…</small>{:else if error}<small>Chưa kiểm tra được dịch vụ. <button class="retry" onclick={()=>revision++}>Thử lại</button></small>{:else if zone}
      {#each available as opt (opt.id)}<div class="option"><b>{opt.label}</b><small>{formatPrice(opt.fee_vnd)} · Từ {new Date(opt.slots[0]+'T12:00:00').toLocaleDateString('vi-VN')}</small></div>{:else}<small>Chưa có lịch phù hợp.</small>{/each}
     {/if}<small>Phí và lịch được xác nhận lại khi thanh toán.</small>
    {:else}<small>Dữ liệu mẫu không xác nhận lịch giao hoặc nhận tại điểm.</small>{/if}
   {/if}
  </div>
 {/each}
</section>
<style>
.delivery{margin:18px 0 0}.destination{min-height:44px;padding:8px 0;width:100%;border:0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:120px minmax(0,1fr) 22px;gap:8px;align-items:center;text-align:left;background:transparent;color:var(--ink);font:400 13px/18px var(--font)}.destination strong{font-weight:500}.destination span:not(.arrow){color:var(--muted)}.destination .arrow{font:500 24px/22px var(--font);text-align:right;color:var(--accent)}.options{padding:12px 0 14px;border-bottom:1px solid var(--line)}.options[hidden]{display:none}.options label,.options small{font-size:13px;color:var(--muted)}.options small{display:block;margin-top:6px}.options select{color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:6px;max-width:100%}.option{padding:10px 0}.option b{font-size:13px;font-weight:500}.retry{background:none;border:0;color:var(--accent);text-decoration:underline;cursor:pointer}
@media(max-width:759px){.destination{grid-template-columns:minmax(0,1fr) 22px;grid-template-rows:auto auto;gap:1px 6px;padding:5px 0}.destination strong{grid-column:1;grid-row:1}.destination span:not(.arrow){grid-column:1;grid-row:2;font-size:11px;line-height:15px}.destination .arrow{grid-column:2;grid-row:1/3}}
</style>
