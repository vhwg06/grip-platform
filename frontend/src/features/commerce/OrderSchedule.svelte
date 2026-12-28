<script lang="ts">
 let {label,status,current,days,value=$bindable(''),busy,keep,confirm}:{label:string;status:string;current:string;days:string[];value?:string;busy:boolean;keep:()=>void;confirm:()=>void}=$props();
 const fmt=(s:string)=>/^\d{4}-\d{2}-\d{2}$/.test(s)?s.split('-').reverse().join('/'):s;
</script>
<section class="schedule" aria-label="Đổi lịch giao nhận">
  <button type="button" class="backlink" onclick={keep} disabled={busy}>Quay lại đơn hàng</button>
  <h2>Đổi ngày giao nhận</h2><p class="intro">Chọn ngày giao nhận hiện còn hiệu lực.</p>
  <div class="context"><small>NHÓM GIAO NHẬN</small><strong>{label} · {status}</strong><span>Lịch hiện tại: {fmt(current)}</span></div>
  <fieldset disabled={busy}><legend>Ngày khả dụng</legend>
    {#each days as day}<label class={{chosen:value===day}}><input type="radio" name="offered-date" bind:group={value} value={day}/><strong>{fmt(day)}</strong><span>{value===day?'Đã chọn':'Chọn'}</span></label>{/each}
  </fieldset>
  <button type="button" class="confirm" disabled={busy||!days.includes(value)} onclick={confirm}>{busy?'Đang cập nhật…':'Xác nhận đổi lịch'}</button><small>Lịch hiện tại được giữ cho tới khi xác nhận thành công.</small>
</section>
<style>
.schedule{max-width:720px;min-width:0;margin:0 auto 32px;color:var(--ink)}.schedule .backlink{border:0;background:none;color:var(--accent);padding:0;min-height:28px;cursor:pointer;margin:0 0 14px;font:var(--label)}.schedule h2{margin:0 0 8px;font-size:26px;line-height:1.25}.schedule .intro,.schedule small{color:var(--muted)}.context{margin:24px 0;background:#f0ebe4;padding:16px;border-radius:10px;display:grid;gap:8px}.context small,.context span,.schedule>small{font-size:13px}.schedule fieldset{border:0;padding:0;margin:24px 0}.schedule legend{font-size:18px;font-weight:600;margin-bottom:14px}.schedule label{position:relative;display:flex;justify-content:space-between;align-items:center;min-height:48px;border:1px solid #dbcec2;border-radius:8px;padding:6px 16px;margin-bottom:12px;cursor:pointer}.schedule label.chosen{background:#f0ebe4;border-color:var(--accent)}.schedule label:focus-within{outline:2px solid var(--accent);outline-offset:2px}.schedule label input{position:absolute;width:1px;height:1px;opacity:0}.schedule label span{font-size:13px;color:var(--muted)}.schedule .confirm{min-height:44px;width:min(100%,172px);border:0;border-radius:8px;background:var(--accent);color:white;font:var(--label);cursor:pointer}.schedule .confirm:disabled{opacity:.55}.schedule>small{display:block;margin-top:16px}
</style>
