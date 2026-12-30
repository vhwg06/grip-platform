<script lang="ts">
 import type {ApiOrder} from './api';
 import {dateText,statusLabel} from './order-view';
 let {order}:{order:ApiOrder}=$props();
 const link=(key:string)=>'#/aftersales/new/'+encodeURIComponent(order.id)+'/'+key;
 const problems=[['missing','Thiếu sản phẩm trong đơn hàng'],['damaged','Sản phẩm bị hư hỏng'],['part','Thiếu bộ phận của sản phẩm'],['quality','Sản phẩm có vấn đề về chất lượng'],['warranty','Hỗ trợ bảo hành']];
</script>
<header><h1>Hỗ trợ sau mua</h1><p>Chọn vấn đề cần giải quyết cho đơn hàng này.</p></header>
<div class="landing">
 <div class="intents">
  <section><h2>Trả hàng</h2><p>Đổi ý hoặc không còn cần sản phẩm đã mua.</p><a href={link('return')} class="start">Bắt đầu trả hàng <span aria-hidden="true">→</span></a></section>
  <section><h2>Sự cố sản phẩm hoặc giao hàng</h2><p>Chọn mô tả gần nhất với điều đang xảy ra.</p><div class="rows">{#each problems as prob}<a href={link(prob[0])}>{prob[1]} <span aria-hidden="true">→</span></a>{/each}</div></section>
 </div>
 <aside><h2>Đơn hàng</h2><strong class="order-code">{order.code||order.id}</strong><small>Đặt ngày {dateText(order.created_at)}</small>
  <ul>{#each order.items as l}<li>{l.name}<small>{l.variant_label?l.variant_label+' · ':''}Số lượng: {l.quantity}</small></li>{/each}</ul>
  <strong class="state">{statusLabel[order.status]||order.status}</strong><small>Thông tin này lấy từ lịch sử đơn hàng.</small>
 </aside>
</div>
<style>
header p,.landing p,.landing small{color:var(--muted)}.landing{display:grid;grid-template-columns:minmax(0,760fr) minmax(240px,416fr);gap:clamp(32px,8.9vw,128px);margin-top:42px}
section,aside{min-width:0;padding:20px 24px;overflow-wrap:anywhere}.intents{display:grid;gap:32px;align-content:start}.landing h2{font-size:20px;line-height:1.3;margin-bottom:8px}.landing p,.landing small{font-size:14px}.landing .rows{display:grid;gap:12px}.landing a{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:40px;padding:8px 16px;border:1px solid #dbcec2;border-radius:8px;color:var(--ink);text-decoration:none}.landing .start{min-height:56px;font-weight:600;margin-top:20px}.landing a span,.landing .state{color:var(--accent)}.landing a:focus-visible,.landing a:hover{border-color:var(--accent)}.order-code{display:block;font-size:28px;margin-top:18px}.landing ul{padding:0;list-style:none;margin:40px 0 30px}.landing li+li{margin-top:12px}.landing .state+small{margin-top:20px}
@media(max-width:720px){.landing{display:block;margin-top:44px}.intents{gap:6px}section,aside{padding:14px 16px}.landing h2{font-size:18px}.landing .start{min-height:48px}.landing aside{margin:65px 0 20px}.landing .order-code{font-size:24px}}
</style>
