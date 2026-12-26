<script lang="ts">
 import {pendingAdds,retryAdd,dismissAdd} from './pending-add';
 import Button from '../../lib/foundation/Button.svelte';
 let detached=$derived($pendingAdds.filter(r=>!r.locallyPresented));
</script>
{#if detached.length}
<aside class="pending-add-notice" aria-label="Yêu cầu thêm sản phẩm chưa hoàn tất">
 {#each detached as row (row.id)}
  <div class={['entry',{failed:row.phase==='failed'}]} role={row.phase==='failed'?'alert':'status'}>
   <div class="details"><strong>{row.message}</strong><span>{row.name}{row.configuration?' · '+row.configuration:''} · Số lượng {row.quantity}</span></div>
   <div class="actions">
    {#if row.phase==='failed'}<Button compact variant="secondary" onclick={()=>retryAdd(row.id)}>Thử lại</Button><Button compact variant="secondary" onclick={()=>dismissAdd(row.id)}>Bỏ yêu cầu</Button>{/if}
    <a href="#/cart">Xem giỏ hàng</a>
   </div>
  </div>
 {/each}
</aside>
{/if}
<style>
.pending-add-notice{max-width:1440px;margin:auto;padding:12px 24px;color:var(--ink);box-sizing:border-box}.entry{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border:1px solid var(--line);border-radius:8px;background:var(--canvas);padding:12px 16px}.entry+.entry{margin-top:8px}.entry.failed{border-color:var(--danger)}.details{display:grid;gap:5px;overflow-wrap:anywhere}.details strong{font-size:14px;font-weight:600}.details span{font-size:12px;color:var(--muted)}.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.actions a{color:var(--accent);font-size:13px;font-weight:600}
@media(min-width:760px){.pending-add-notice{padding:12px clamp(30px,3.333vw,48px)}}
</style>
