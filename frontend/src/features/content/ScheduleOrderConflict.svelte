<script lang="ts">
 import {onMount} from 'svelte';
 import {SCHEDULE_ORDER_ERROR} from './domain';
 let {publishAt,unpublishAt,zone,edit,cancel}:{publishAt:string;unpublishAt:string;zone:string|null;edit:()=>void;cancel:()=>void}=$props();
 let dialog:HTMLDialogElement,heading:HTMLElement;
 function dateLabel(value:string,full=false){
  // These are the user's staged wall-clock values, not yet saved UTC instants.
  const [date,time]=value.split('T');const [year,month,day]=date.split('-');
  const displayYear=full||Number(year)!==new Date().getFullYear();
  return `${day}/${month}${displayYear?'/'+year:''} · ${time.slice(0,5)} · ${zone??'Múi giờ không xác định'}`;
 }
 function dismiss(correct:boolean){dialog.close();if(correct)edit();else cancel();}
 onMount(()=>{dialog.showModal();heading.focus({preventScroll:true});});
</script>
<dialog bind:this={dialog} class="schedule-conflict" aria-labelledby="schedule-conflict-title" data-design-reference="882:8589 882:8568" oncancel={event=>{event.preventDefault();dismiss(false);}}>
 <header class="conflict-header"><span>Nội dung / Lịch hành động</span><span class="conflict-badge">Cần chỉnh lịch</span></header>
 <section class="conflict-card">
  <h2 bind:this={heading} id="schedule-conflict-title" tabindex="-1">Lịch hành động chưa hợp lệ</h2>
  <p class="conflict-intro">Chỉnh lại thứ tự thời gian trước khi lưu.</p>
  <div class="conflict-alert" role="alert"><strong>{SCHEDULE_ORDER_ERROR}</strong><p>Hệ thống chưa lưu lịch này.</p></div>
  <dl class="conflict-times">
   <div><dt>Xuất bản</dt><dd><time datetime={publishAt} aria-label={dateLabel(publishAt,true)}>{dateLabel(publishAt)}</time></dd></div>
   <div><dt><span class="wide-label">Gỡ khỏi storefront</span><span class="narrow-label">Gỡ</span></dt><dd><time datetime={unpublishAt} aria-label={dateLabel(unpublishAt,true)}>{dateLabel(unpublishAt)}</time></dd></div>
  </dl>
  <div class="conflict-actions"><button type="button" onclick={()=>dismiss(true)}>Chỉnh lịch</button><button type="button" class="cancel" onclick={()=>dismiss(false)}>Hủy</button></div>
 </section>
</dialog>
<style>
 .schedule-conflict{box-sizing:border-box;width:min(720px,100%);max-width:100%;height:min(700px,100dvh);max-height:100dvh;padding:0;margin:auto;border:0;border-radius:12px;background:var(--surface);box-shadow:inset 0 0 0 1px var(--line);color:var(--ink);font:400 13px/18px var(--font);overflow:auto;overflow-wrap:anywhere}
 .schedule-conflict::backdrop{background:rgb(36 33 29 / .45)}
 .conflict-header{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);align-items:center;background:var(--canvas);min-height:64px;box-sizing:border-box;padding:18px 24px;border-radius:12px 12px 0 0}
 .conflict-badge{justify-self:start;min-width:112px;padding:5px 12px;border-radius:14px;background:#fbedea;color:var(--accent);font-size:12px;line-height:18px;box-sizing:border-box}
 .conflict-card{box-sizing:border-box;min-height:574px;margin:28px 24px 34px;padding:23px;border:1px solid var(--line);border-radius:12px;background:var(--canvas)}
 .conflict-card h2{font:600 22px/28px var(--font);color:var(--danger);margin:0 0 4px}.conflict-card h2:focus-visible{outline:2px solid var(--accent);outline-offset:3px}.conflict-intro{color:var(--muted);margin:0}
 .conflict-alert{box-sizing:border-box;min-height:104px;margin:30px 0 36px;padding:15px 16px;border:1px solid var(--danger);border-radius:10px;background:#fbedea;color:var(--danger)}
 .conflict-alert strong{font:600 14px/20px var(--font)}.conflict-alert p{font:400 12px/18px var(--font);color:var(--muted);margin:8px 0 0}
 .conflict-times{display:grid;gap:12px;margin:0}.conflict-times>div{display:grid;grid-template-columns:minmax(112px,max-content) minmax(0,1fr);align-items:start;gap:0;box-sizing:border-box;min-height:64px;padding:10px 16px;border:1px solid var(--line);border-radius:8px;background:var(--surface)}.conflict-times dt{font:400 12px/18px var(--font);color:var(--muted);margin:0}.conflict-times dd{font:500 13px/18px var(--font);margin:0;min-width:0}.narrow-label{display:none}
 .conflict-actions{display:flex;flex-wrap:wrap;gap:10px;margin:68px 0 0}.conflict-actions button{box-sizing:border-box;min-height:38px;min-width:92px;padding:8px 16px;border:0;border-radius:8px;background:var(--accent);color:var(--surface);font:500 13px/18px var(--font);cursor:pointer}.conflict-actions .cancel{min-width:82px;background:var(--surface);color:var(--ink);text-align:left}.conflict-actions button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
 @media(max-width:600px){
  .schedule-conflict{height:min(760px,100dvh)}.conflict-header{min-height:92px;display:flex;flex-direction:column;align-items:flex-start;gap:10px;padding:16px}.conflict-card{min-height:632px;margin:20px 16px 16px;padding:23px 15px}.conflict-alert{min-height:118px;margin:52px 0 30px;padding:15px}.conflict-times>div{grid-template-columns:80px minmax(0,1fr);padding:10px 15px}.narrow-label{display:inline}.wide-label{display:none}.conflict-actions{margin-top:86px}.conflict-actions button{min-height:44px}
 }
 @media(max-width:359px){.conflict-times>div{grid-template-columns:minmax(0,1fr);gap:4px}.conflict-header{min-height:0}.conflict-card{margin-inline:12px}}
</style>
