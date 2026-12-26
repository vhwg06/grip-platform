<script lang="ts">
 import {fulfillmentOptions,type FulfillmentOption} from './repository';import {formatPrice} from './catalog';
 let {live}:{live:boolean}=$props(), zone=$state(''),busy=$state(false),error=$state(false),items=$state<FulfillmentOption[]>([]),revision=$state(0);
 $effect(()=>{const z=zone;void revision;items=[];error=false;busy=false;if(!live||!z)return;const ctl=new AbortController();busy=true;
   fulfillmentOptions(z,ctl.signal).then(r=>{if(!ctl.signal.aborted)items=r.options.filter(o=>o.slots?.length)}).catch(()=>{if(!ctl.signal.aborted)error=true}).finally(()=>{if(!ctl.signal.aborted)busy=false});return()=>ctl.abort()});
</script>
<section class="delivery"><h3>Giao hàng và nhận tại điểm</h3>
{#if live}<label>Khu vực <select bind:value={zone}><option value="">Chọn tỉnh thành</option><option value="HCM">TP. Hồ Chí Minh</option><option value="HN">Hà Nội</option><option value="VN">Tỉnh thành khác</option></select></label>
 {#if busy}<small>Đang kiểm tra khu vực…</small>{:else if error}<small>Chưa kiểm tra được dịch vụ. <button onclick={()=>revision++}>Thử lại</button></small>{:else if zone}{#each ['delivery','pickup'] as m}<small><b>{m==='delivery'?'Giao hàng':'Nhận tại điểm'}:</b> {#each items.filter(o=>o.method===m) as opt}{opt.label} · {formatPrice(opt.fee_vnd)} · Từ {new Date(opt.slots[0]+'T12:00:00').toLocaleDateString('vi-VN')}{:else}Chưa có lịch phù hợp.{/each}</small>{/each}{/if}
{:else}<small>Dữ liệu mẫu không xác nhận lịch giao hoặc nhận tại điểm.</small>{/if}<small>Phí và lịch được xác nhận lại khi thanh toán.</small></section>
<style>.delivery{border-block:1px solid var(--line);margin:16px 0;padding:14px 0}.delivery h3{font-size:15px;margin:0 0 8px}.delivery label,.delivery small{font-size:13px;color:var(--muted)}.delivery small{display:block;margin-top:6px}.delivery select{color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:6px}.delivery button{background:none;border:0;color:var(--accent);text-decoration:underline;cursor:pointer}</style>
