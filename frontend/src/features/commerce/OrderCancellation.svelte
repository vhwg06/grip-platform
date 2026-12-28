<script lang="ts">
  let {reference,status,staff=false,eligible,busy,keep,confirm}:{reference:string;status:string;staff?:boolean;eligible:boolean;busy:boolean;keep:()=>void;confirm:()=>void}=$props();
</script>
<section class={["cancel-card",{staff}]} aria-labelledby="cancel-title">
  <h1 id="cancel-title">{staff?'Xác nhận hủy đơn':'Hủy đơn hàng?'}</h1>
  <p class="context">{staff?reference+' · '+status:'Bạn đang hủy đơn '+reference+'.'}</p>
  <div class="notes">
    <p class="muted">{staff?'Trạng thái hiện tại: '+status:'Trước khi xác nhận'}</p>
    <p>Đơn hàng sẽ dừng xử lý. Thao tác này không thể hoàn tác.</p>
    <p>Hủy đơn không phải là xác nhận hoàn tiền.</p>
    <small>{staff?'Hệ thống kiểm tra lại quyền và trạng thái đơn khi gửi.':'Không hiển thị thời gian hoàn tiền cụ thể.'}</small>
  </div>
  {#if !eligible}<p role="status">Đơn không còn đủ điều kiện hủy hoặc cần tải lại trạng thái.</p>{/if}
  <div class="cancel-actions"><button type="button" disabled={busy} onclick={keep}>Giữ đơn hàng</button>
    {#if eligible}<button type="button" class="destructive" disabled={busy} onclick={confirm}>{busy?'Đang hủy…':'Xác nhận hủy đơn'}</button>{/if}
  </div>
</section>
<p class="terminal">{staff?'Trạng thái có thể thay đổi trước khi yêu cầu được xử lý.':'Hủy là thao tác kết thúc đơn.'}</p>
<style>
.cancel-card{max-width:592px;box-sizing:border-box;background:#f3e5e0;border:1px solid #dbcec2;border-radius:14px;padding:28px;min-height:476px;color:var(--ink);overflow-wrap:anywhere}
.cancel-card.staff{background:var(--surface);max-width:680px}.cancel-card h1{font-size:28px;line-height:1.25;font-weight:600;margin:0 0 12px}.cancel-card .context{margin:0}.notes{margin:32px 0}.notes p{font-size:14px;margin:0 0 10px}.notes .muted,.notes small,.terminal{color:var(--muted);font-size:13px}.notes .muted{margin-bottom:18px}.notes small{display:block;margin-top:28px}.cancel-actions{display:flex;justify-content:space-between;gap:8px;margin:56px 0 8px}.cancel-actions button{background:var(--surface);border:1px solid #dbcec2;border-radius:8px;color:var(--ink);font:var(--label);min-height:48px;padding:0 24px;min-width:156px;cursor:pointer}.cancel-actions .destructive{background:#a83d33;color:white;border-color:transparent}.cancel-actions button:disabled{opacity:.6}.terminal{margin:26px 0}
@media(max-width:600px){.cancel-card{padding:22px 19px;min-height:500px}.cancel-card h1{font-size:24px}.cancel-actions{flex-direction:column;margin-top:52px}.cancel-actions button{min-height:44px;width:100%}}
</style>
