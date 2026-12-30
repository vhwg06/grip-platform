<script lang="ts">
 import {onMount,onDestroy} from 'svelte';import {ApiError} from './adminApi';import {moderateReviewOnce} from './review-moderation-flow';import {staff} from './request';import {Input,Button,StatusBadge} from '../../lib/foundation';
 import {moderationActionLabel,moderationReasonLabel,moderationStateLabel,moderationActor,moderationTime,submittedDayBoundary,moderationReasons,moderationStates,type ModerationEvent} from './review-audit';
 type Review={id:string;product_id:string;product_name?:string|null;rating:number;title:string;body:string;state:string;submitted_at:string;owner_id?:string;order_id?:string;verified_purchase?:boolean};
 let rows=$state<Review[]>([]),selected=$state<Review|null>(null),events=$state<ModerationEvent[]>([]),historyBusy=$state(false),historyError=$state(''),status=$state('pending'),q=$state(''),rating=$state(''),after=$state(''),before=$state(''),offset=$state(0),action=$state(''),reason=$state(''),error=$state(''),busy=$state(false),queueFailed=$state(false),moderating=$state(false),notice=$state('');const names=moderationStates;
 let shown=$derived(rows.map(r=>({review:r,submitted:moderationTime(r.submitted_at)})));let selectedSubmitted=$derived(moderationTime(selected?.submitted_at));const pageSize=100;
 type Applied={state:string;q:string;rating:string;after:string;before:string;offset:number};
 let applied=$state<Applied>();
 let pendingEmpty=$derived(!!applied&&applied.state==='pending'&&applied.offset===0&&!applied.q&&!applied.rating&&!applied.after&&!applied.before);
 let filterContext=$derived(applied?[moderationStateLabel(applied.state),applied.q?'Có từ khóa tìm kiếm':'',applied.rating?applied.rating+' sao':'',applied.after?'Từ '+applied.after:'',applied.before?'Đến '+applied.before:''].filter(Boolean).join(' · '):'');
 let epoch=0,auditEpoch=0,active=true;onDestroy(()=>{active=false;++epoch;++auditEpoch});function closeReview(){selected=null;++auditEpoch;events=[];historyBusy=false;historyError='';action='';reason=''}
 async function load(){const e=++epoch,requested:Applied={state:status,q:q.trim(),rating,after,before,offset};busy=true;queueFailed=false;error='';closeReview();try{
 const params=new URLSearchParams({state:requested.state,limit:String(pageSize),offset:String(requested.offset)});if(requested.rating)params.set('rating',requested.rating);if(requested.q)params.set('q',requested.q);
 const from=submittedDayBoundary(requested.after),to=submittedDayBoundary(requested.before,true);if(from)params.set('submitted_after',from);if(to)params.set('submitted_before',to);
 const data=await staff<Review[]>('engagement/reviews?'+params);if(e===epoch){rows=data;applied=requested;}
 }catch(err){if(e===epoch){queueFailed=true;error=(err as Error).message;}}finally{if(e===epoch)busy=false;}}
 onMount(()=>{void load();});
 async function open(r:Review){if(busy||moderating||!active)return;notice='';const e=++auditEpoch;selected=r;action='';reason='';error='';events=[];historyError='';historyBusy=true;
 try{const data=await staff<ModerationEvent[]>('engagement/reviews/'+r.id+'/history');if(e===auditEpoch&&selected?.id===r.id)events=data;}
 catch(err){if(e===auditEpoch)historyError=(err as Error).message;}
 finally{if(e===auditEpoch)historyBusy=false;}}
 async function apply(){
  if(!selected||busy||moderating||!active)return;
  const intent={id:selected.id,state:selected.state,action,reason};moderating=true;error='';notice='';
  try{
   const result=await moderateReviewOnce(intent,({id,action,reason})=>staff('engagement/reviews/'+id+'/moderate','POST',{action,reason}),e=>e instanceof ApiError?e.status:undefined);
   if(!active)return;
   if(result.kind==='validation'){error=result.message;return}
   // Never let an old detail or confirmation offer a blind repeat after a conflict or uncertain response.
   notice=result.kind==='confirmed'?'Đã cập nhật trạng thái kiểm duyệt.':result.kind==='stale'?'Trạng thái đánh giá đã thay đổi. Kiểm tra lại trạng thái và lịch sử trước khi thực hiện thao tác khác.':'Chưa xác nhận được kết quả kiểm duyệt. Kiểm tra lại trạng thái và lịch sử trước khi thực hiện thao tác khác.';
   await load();
  }finally{if(active)moderating=false}
 }
</script>
<div class="admin-page"><a href="#/admin/products" class="back">← Sản phẩm</a><h1>Kiểm duyệt đánh giá</h1>{#if error}<p class="error-msg" role="alert">{error}</p>{/if}{#if notice}<p role="status">{notice}</p>{/if}
{#if selected}<section class="panel"><button class="textlink" disabled={moderating} onclick={closeReview}>Về danh sách</button><h2>{selected.title||'Đánh giá sản phẩm'}</h2><p>{selected.product_name?.trim()||selected.product_id} · {selected.rating}/5 · {moderationStateLabel(selected.state)}</p><p class="submitted-time">Ngày gửi: {#if selectedSubmitted}<time datetime={selectedSubmitted.iso}>{selectedSubmitted.label}</time>{:else}Không ghi nhận{/if}</p><p>{selected.body}</p>{#if selected.verified_purchase}<p class="muted">Đã xác minh đơn mua hàng.</p>{/if}<div class="actions"><a href={'#/admin/products/'+encodeURIComponent(selected.product_id)} class="textlink">Mở sản phẩm</a>{#if selected.owner_id}<a href={'#/admin/customers/'+selected.owner_id} class="textlink">Mở hồ sơ khách hàng</a>{/if}{#if selected.order_id}<a href={'#/admin/orders/'+selected.order_id} class="textlink">Mở đơn hàng</a>{/if}</div>
<div class="actions">{#if selected.state==='pending'}<Button compact disabled={moderating} onclick={()=>action='approve'}>Phê duyệt</Button><Button compact variant="secondary" disabled={moderating} onclick={()=>action='reject'}>Từ chối</Button>{:else if selected.state==='published'}<Button compact variant="secondary" disabled={moderating} onclick={()=>action='hide'}>Ẩn đánh giá</Button>{/if}</div>
{#if action}<div class="confirmation"><p>Xác nhận thao tác kiểm duyệt này?</p>{#if action!=='approve'}<label>Lý do<select disabled={moderating} bind:value={reason}><option value="">Chọn lý do</option>{#each Object.entries(moderationReasons) as [code,label]}<option value={code}>{label}</option>{/each}</select></label>{/if}
<div class="actions"><Button compact disabled={busy||moderating||action!=='approve'&&!reason} onclick={apply}>{moderating?'Đang cập nhật…':'Xác nhận'}</Button><Button compact variant="ghost" disabled={moderating} onclick={()=>action=''}>Hủy</Button></div></div>{/if}
<h3>Lịch sử kiểm duyệt</h3>
{#if historyBusy}<p role="status">Đang tải lịch sử kiểm duyệt…</p>
{:else if historyError}<p role="alert" class="error-msg">{historyError}</p><Button compact variant="secondary" disabled={moderating} onclick={()=>selected&&open(selected)}>Thử tải lại lịch sử</Button>
{:else}{#each events as e}
<div class="moderation-event">
 <p><strong>{moderationActionLabel(e.action)}</strong>{#if e.reason} · {moderationReasonLabel(e.reason)}{/if}</p>
 <p>Mã người kiểm duyệt: {moderationActor(e.actor_id)}</p>
 <p>Thời gian: {#if moderationTime(e.acted_at)}<time datetime={moderationTime(e.acted_at)?.iso}>{moderationTime(e.acted_at)?.label}</time>{:else}Không ghi nhận{/if}</p>
 {#if e.prior_state||e.new_state}<small>{moderationStateLabel(e.prior_state)} → {moderationStateLabel(e.new_state)}</small>{/if}
 {#if !e.reason&&e.action!=='approve'}<small>{moderationReasonLabel(e.reason)}</small>{/if}
</div>{:else}<p class="muted">Chưa có lịch sử.</p>{/each}{/if}</section>
{:else}<div class="pills">{#each Object.entries(names) as [key,label]}<button class="pill" aria-pressed={status===key} onclick={()=>{status=key;offset=0;void load();}}>{label}</button>{/each}</div><div class="filter-bar"><Input label="Tìm kiếm" hideLabel type="search" placeholder="Tìm đánh giá hoặc sản phẩm" bind:value={q}/><label><span class="grip-sr">Số sao</span><select bind:value={rating}><option value="">Mọi mức sao</option>{#each [1,2,3,4,5] as n}<option value={String(n)}>{n} sao</option>{/each}</select></label><label>Từ ngày<input type="date" bind:value={after}/></label><label>Đến ngày<input type="date" bind:value={before}/></label><Button compact disabled={busy} onclick={()=>{offset=0;void load()}}>Lọc đánh giá</Button></div>
{#if busy}<p>Đang tải…</p>{:else if queueFailed}<Button compact variant="secondary" onclick={()=>void load()}>Thử tải lại danh sách</Button>{:else}{#each shown as {review:r,submitted}}<article class="queue-row"><div><strong>{r.title||'Đánh giá sản phẩm'}</strong><small>{r.product_name?.trim()||r.product_id} · {r.rating}/5</small><small class="submitted-time">Ngày gửi: {#if submitted}<time datetime={submitted.iso}>{submitted.label}</time>{:else}Không ghi nhận{/if}</small></div><StatusBadge>{moderationStateLabel(r.state)}</StatusBadge><button class="textlink" onclick={()=>open(r)}>Xem đánh giá</button></article>{:else}{#if !error&&applied}<section class="review-queue-empty" aria-labelledby="review-queue-empty-heading">
 <div class="review-empty-top"><small>{pendingEmpty?'ĐANG CHỜ':moderationStateLabel(applied.state)}</small>{#if pendingEmpty}<span class="review-empty-count">0 chờ</span>{/if}</div>
 <h2 id="review-queue-empty-heading">{pendingEmpty?'Không có đánh giá nào đang chờ kiểm duyệt.':'Không có đánh giá phù hợp.'}</h2>
 <p>{pendingEmpty?'Hiện không có đánh giá nào cần xử lý.':'Thử thay đổi bộ lọc hoặc quay lại trang trước.'}</p>
 <small class="review-filter-context">Bộ lọc hiện tại: {filterContext}</small>
 </section>{/if}{/each}<div class="actions"><Button compact variant="secondary" disabled={offset===0} onclick={()=>{offset=Math.max(0,offset-pageSize);void load()}}>Trang trước</Button><Button compact variant="secondary" disabled={rows.length<pageSize} onclick={()=>{offset+=pageSize;void load()}}>Trang sau</Button></div>{/if}{/if}</div>

<style>.submitted-time{display:block;overflow-wrap:anywhere}.moderation-event{padding:12px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}.moderation-event p{margin:0 0 4px}.moderation-event small{color:var(--muted)}.admin-page .review-queue-empty{box-sizing:border-box;max-width:720px;min-height:520px;background:var(--surface);padding:32px 39px;border:1px solid var(--line);border-radius:14px;overflow-wrap:anywhere}
.review-empty-top{display:flex;align-items:center;justify-content:space-between;gap:16px}
.admin-page .review-empty-top small{font:400 11px/18px var(--font);color:var(--accent)}
.review-empty-count{font:500 13px/18px var(--font);color:var(--accent);background:var(--subtle);border-radius:8px;padding:6px 12px;white-space:nowrap}
.admin-page .review-queue-empty h2{font:600 28px/36px var(--font);margin:28px 0 12px}
.admin-page .review-queue-empty p{font:400 13px/20px var(--font);color:var(--muted);margin:0}
.admin-page .review-filter-context{display:block;font:400 12px/18px var(--font);color:var(--muted);margin:44px 0 0}
@media(max-width:480px){.admin-page .review-queue-empty{padding:28px 19px;min-height:500px}.admin-page .review-queue-empty h2{font-size:26px;line-height:34px}.admin-page .review-filter-context{margin-top:28px}}
</style>
