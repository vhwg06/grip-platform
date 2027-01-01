<script lang="ts">
 import {tick} from 'svelte';
 import {fulfillmentDate as fmt} from './fulfillment-context';
 let {reference,ordinal,label,status,current,allocations,days,value=$bindable(''),busy,staff=false,keep,confirm}:{reference:string;ordinal:string;label:string;status:string;current:string;allocations:string[];days:string[];value?:string;busy:boolean;staff?:boolean;keep:()=>void;confirm:()=>void}=$props();
 let heading=$state<HTMLHeadingElement>();
 $effect(()=>{if(heading)void tick().then(()=>{heading?.focus({preventScroll:true});heading?.closest('.schedule')?.scrollIntoView({block:'start'});});});
 /** The public list can be taller than the viewport. Native radio focus
  * alone may expose its 1px input but leave the date row under the sticky
  * confirmation. Reveal only the still-interacting date, never transfer focus. */
 async function revealDate(input:HTMLInputElement){
  if(staff)return;
  const route=location.hash;
  await tick();
  if(location.hash!==route||!input.isConnected||document.activeElement!==input)return;
  const row=input.closest('label'),strip=input.closest('.schedule')?.querySelector('.action-strip');
  if(!row||!strip)return;
  const rect=row.getBoundingClientRect(),action=strip.getBoundingClientRect();
  const top=Math.max(0,document.querySelector('header')?.getBoundingClientRect().bottom??0);
  const occluded=rect.bottom+4>action.top&&rect.top-4<action.bottom&&rect.left<action.right&&rect.right>action.left;
  if(rect.top<top+4||rect.bottom>window.innerHeight-4||occluded)row.scrollIntoView({block:'center',inline:'nearest'});
 }
</script>
<section class={["schedule",{staff}]} aria-label="Đổi lịch giao nhận">
  <button type="button" class="backlink" onclick={keep} disabled={busy}>Quay lại đơn hàng</button>
  <h2 tabindex="-1" bind:this={heading}>Đổi ngày giao nhận</h2><p class="intro">Chọn ngày giao nhận hiện còn hiệu lực cho {ordinal}.</p>
  <div class="context"><small>NHÓM GIAO NHẬN · {reference}</small><strong>{ordinal} · {status}</strong><span>{label} · Lịch hiện tại: {fmt(current)}</span>
    {#if allocations.length}<ul aria-label="Sản phẩm của nhóm">{#each allocations as line}<li>{line}</li>{/each}</ul>{/if}
  </div>
  <fieldset disabled={busy}><legend>Ngày khả dụng ({days.length})</legend>
    <div class="dates">{#each days as day}<label class={{chosen:value===day}}><input type="radio" name="offered-date" bind:group={value} value={day} onfocus={e=>void revealDate(e.currentTarget)} onchange={e=>void revealDate(e.currentTarget)}/><strong>{fmt(day)}</strong><span>{value===day?'Đã chọn':'Chọn'}</span></label>{/each}</div>
  </fieldset>
  <div class="action-strip">{#if value}<p class="selection">Đang chọn: {fmt(value)} · {ordinal}</p>{/if}
    <button type="button" class="confirm" disabled={busy||!days.includes(value)} onclick={confirm}>{busy?'Đang cập nhật…':'Xác nhận đổi lịch'}</button>
  </div>
  <small>Lịch hiện tại được giữ cho tới khi xác nhận thành công. Chỉ {ordinal} được đổi lịch.</small>
</section>
<style>
.schedule{width:100%;box-sizing:border-box;max-width:592px;min-width:0;margin:0 auto 32px;color:var(--ink);scroll-margin-top:80px;overflow-wrap:anywhere}
.schedule .backlink{border:0;background:none;color:var(--accent);padding:0;min-height:28px;cursor:pointer;margin:0 0 14px;font:var(--label)}
.schedule h2{margin:0 0 8px;font-size:26px;line-height:1.25}.schedule .intro,.schedule small{color:var(--muted)}.context{margin:20px 0;background:#f0ebe4;padding:14px 16px;border-radius:10px;display:grid;gap:6px}.context small,.context span,.schedule>small{font-size:13px}.context ul{padding:0 0 0 18px;margin:3px 0;font-size:13px}
.schedule fieldset{border:0;padding:0;margin:20px 0;min-inline-size:0}.schedule legend{font-size:18px;font-weight:600;margin-bottom:12px}.dates{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}
.schedule label{position:relative;display:flex;justify-content:space-between;align-items:center;min-height:44px;border:1px solid #dbcec2;border-radius:8px;padding:4px 12px;cursor:pointer;gap:8px;margin:0;min-width:0}
.schedule label.chosen{background:#f0ebe4;border-color:var(--accent)}.schedule label:focus-within{outline:2px solid var(--accent);outline-offset:2px}.schedule label input{position:absolute;width:1px!important;height:1px!important;padding:0!important;opacity:0}.schedule label span{font-size:13px;color:var(--muted)}
.schedule .confirm{min-height:44px;width:min(100%,172px);border:0;border-radius:8px;background:var(--accent);color:white;font:var(--label);cursor:pointer}.schedule .confirm:disabled{opacity:.55}.schedule>small{display:block;margin-top:12px}
.action-strip{position:sticky;bottom:0;background:var(--surface);padding:8px 0;z-index:1}.selection{color:var(--accent);font-size:13px}
@media(max-width:600px){.dates{grid-template-columns:repeat(auto-fit,minmax(140px,1fr))}.schedule label{padding:4px 8px;font-size:13px;gap:4px}.schedule label span{font-size:11px}.schedule .confirm{width:100%}}
/* Public reschedule references 968:5287/5288 use one full-width row per
   available date. Real offered dates remain a growing list, not a sample
   count; the sticky action and native radio keyboard behavior stay intact. */
.schedule:not(.staff) .dates{grid-template-columns:minmax(0,1fr);gap:16px}
.schedule:not(.staff) .dates label{min-height:48px;padding:4px 16px;font-size:14px;border-color:var(--line)}
.schedule:not(.staff) .dates label.chosen{background:#f1ece4;border-color:var(--accent)}
.schedule:not(.staff) .dates label span{font-size:13px}
.schedule:not(.staff) .dates label input{scroll-margin-block:84px 120px}
.schedule:not(.staff) .confirm{width:min(100%,172px);min-height:48px}
@media(max-width:600px){.schedule:not(.staff) .confirm{min-height:44px}}
</style>
