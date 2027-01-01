<script lang="ts">
 let {message,status,previousStatus,refreshed,loading,refresh}:{message:string;status:string|null;previousStatus:string;refreshed:boolean;loading:boolean;refresh:()=>void}=$props();
</script>

<section class="cancel-recovery-card" aria-labelledby="cancel-recovery-title" data-design-reference="968:5934 968:5935">
 <div id="admin-order-error" role="alert" tabindex="-1">
  <h1 id="cancel-recovery-title">Không thể hủy đơn</h1>
  <p class="intro">Yêu cầu hủy không còn hợp lệ.</p>
  {#if refreshed&&status}<p class="current-status">{status!==previousStatus?'Đơn hàng đã chuyển sang':'Trạng thái đơn hàng hiện tại:'} <strong>{status}</strong>{status!==previousStatus?'.':''}</p>{/if}
  <p class="reason">{message}</p>
  <p class="readback">{loading?'Đang tải lại thông tin đơn hàng…':refreshed?'Dữ liệu đơn hàng đã được tải lại.':'Không thể tải lại trạng thái mới; vui lòng thử lại.'}</p>
 </div>
 <div class="recovery-actions">
  <button type="button" disabled={loading} onclick={refresh}>Làm mới đơn hàng</button>
  <a href="#/admin/orders">Quay lại danh sách</a>
 </div>
 <p class="detail-note">{refreshed?'Xem chi tiết đơn hàng và các nhóm giao nhận ở bên dưới.':'Tải lại đơn hàng để kiểm tra trạng thái mới nhất trước khi tiếp tục.'}</p>
</section>

<style>
 .cancel-recovery-card{box-sizing:border-box;width:100%;min-height:420px;border:1px solid var(--line);border-radius:16px;background:var(--surface);padding:27px;color:var(--ink);overflow-wrap:anywhere}
 .cancel-recovery-card h1{font:600 24px/30px var(--font);color:var(--danger);margin:0 0 18px;letter-spacing:0}
 .cancel-recovery-card .intro{font:400 15px/22px var(--font);margin:0 0 18px}
 .cancel-recovery-card .current-status,.cancel-recovery-card .reason,.cancel-recovery-card .readback,.cancel-recovery-card .detail-note{font:400 13px/18px var(--font);color:var(--muted);margin:0 0 12px}
 .cancel-recovery-card .current-status strong{font-weight:600;color:var(--ink)}
 .recovery-actions{display:flex;align-items:flex-start;flex-wrap:wrap;gap:16px 18px;margin:44px 0 30px}
 .recovery-actions button,.recovery-actions a{box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:8px 15px;border:1px solid var(--accent);border-radius:8px;font:500 13px/18px var(--font);background:var(--accent);color:var(--surface);text-decoration:none}
 .recovery-actions a{color:var(--ink);background:var(--surface);border-color:var(--line)}.recovery-actions button:disabled{opacity:.6}
 [role="alert"]:focus-visible,.recovery-actions :is(button,a):focus-visible{outline:2px solid var(--accent);outline-offset:3px}
 .cancel-recovery-card .detail-note{font-size:12px;margin:0}
 @media(max-width:600px){.cancel-recovery-card{min-height:520px;padding:22px 19px}.cancel-recovery-card h1{font-size:22px;line-height:28px;margin-bottom:18px}.cancel-recovery-card .intro{font-size:14px;line-height:20px;margin-bottom:20px}.cancel-recovery-card .current-status,.cancel-recovery-card .reason,.cancel-recovery-card .readback{font-size:12px;line-height:18px}.recovery-actions{flex-direction:column;gap:12px;margin:36px 0 36px}.recovery-actions button,.recovery-actions a{min-height:44px}}
</style>
