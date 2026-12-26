<script lang="ts">
 import {onMount} from 'svelte';import {staff} from './request';import {Input,Button,StatusBadge} from '../../lib/foundation';
 import {moderationActionLabel,moderationReasonLabel,moderationStateLabel,moderationActor,moderationTime,moderationReasons,moderationStates,type ModerationEvent} from './review-audit';
 type Review={id:string;product_id:string;rating:number;title:string;body:string;state:string;submitted_at:string;owner_id?:string;order_id?:string;verified_purchase?:boolean};
 let rows=$state<Review[]>([]),selected=$state<Review|null>(null),events=$state<ModerationEvent[]>([]),historyBusy=$state(false),historyError=$state(''),status=$state('pending'),q=$state(''),rating=$state(''),after=$state(''),before=$state(''),offset=$state(0),action=$state(''),reason=$state(''),error=$state(''),busy=$state(false);const names=moderationStates;
 let shown=$derived(rows);const pageSize=100;
 let epoch=0,auditEpoch=0;function closeReview(){selected=null;++auditEpoch;events=[];historyBusy=false;historyError='';action='';reason=''}
 async function load(){const e=++epoch;busy=true;error='';closeReview();try{const params=new URLSearchParams({state:status,limit:String(pageSize),offset:String(offset)});if(rating)params.set('rating',rating);if(q.trim())params.set('q',q.trim());if(after)params.set('submitted_after',new Date(after+'T00:00:00Z').toISOString());if(before){const day=new Date(before+'T00:00:00Z');day.setUTCDate(day.getUTCDate()+1);params.set('submitted_before',day.toISOString())}const data=await staff<Review[]>('engagement/reviews?'+params);if(e===epoch)rows=data;}catch(err){error=(err as Error).message;}finally{if(e===epoch)busy=false;}}
 onMount(()=>{void load();});
 async function open(r:Review){const e=++auditEpoch;selected=r;action='';reason='';error='';events=[];historyError='';historyBusy=true;
 try{const data=await staff<ModerationEvent[]>('engagement/reviews/'+r.id+'/history');if(e===auditEpoch&&selected?.id===r.id)events=data;}
 catch(err){if(e===auditEpoch)historyError=(err as Error).message;}
 finally{if(e===auditEpoch)historyBusy=false;}}
 async function apply(){if(!selected)return;busy=true;try{await staff('engagement/reviews/'+selected.id+'/moderate','POST',{action,reason:reason||null});await load();}catch(e){error=(e as Error).message;}finally{busy=false;}}
</script>
<div class="admin-page"><a href="#/admin/products" class="back">← Sản phẩm</a><h1>Kiểm duyệt đánh giá</h1>{#if error}<p class="error-msg" role="alert">{error}</p>{/if}
{#if selected}<section class="panel"><button class="textlink" onclick={closeReview}>Về danh sách</button><h2>{selected.title||'Đánh giá sản phẩm'}</h2><p>{selected.product_id} · {selected.rating}/5 · {moderationStateLabel(selected.state)}</p><p>{selected.body}</p>{#if selected.verified_purchase}<p class="muted">Đã xác minh đơn mua hàng.</p>{/if}<div class="actions"><a href={'#/admin/products/'+encodeURIComponent(selected.product_id)} class="textlink">Mở sản phẩm</a>{#if selected.owner_id}<a href={'#/admin/customers/'+selected.owner_id} class="textlink">Mở hồ sơ khách hàng</a>{/if}{#if selected.order_id}<a href={'#/admin/orders/'+selected.order_id} class="textlink">Mở đơn hàng</a>{/if}</div>
<div class="actions">{#if selected.state==='pending'}<Button compact onclick={()=>action='approve'}>Phê duyệt</Button><Button compact variant="secondary" onclick={()=>action='reject'}>Từ chối</Button>{:else if selected.state==='published'}<Button compact variant="secondary" onclick={()=>action='hide'}>Ẩn đánh giá</Button>{/if}</div>
{#if action}<div class="confirmation"><p>Xác nhận thao tác kiểm duyệt này?</p>{#if action!=='approve'}<label>Lý do<select bind:value={reason}><option value="">Chọn lý do</option>{#each Object.entries(moderationReasons) as [code,label]}<option value={code}>{label}</option>{/each}</select></label>{/if}
<div class="actions"><Button compact disabled={busy||action!=='approve'&&!reason} onclick={apply}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>action=''}>Hủy</Button></div></div>{/if}
<h3>Lịch sử kiểm duyệt</h3>
{#if historyBusy}<p role="status">Đang tải lịch sử kiểm duyệt…</p>
{:else if historyError}<p role="alert" class="error-msg">{historyError}</p><Button compact variant="secondary" onclick={()=>selected&&open(selected)}>Thử tải lại lịch sử</Button>
{:else}{#each events as e}
<div class="moderation-event">
 <p><strong>{moderationActionLabel(e.action)}</strong>{#if e.reason} · {moderationReasonLabel(e.reason)}{/if}</p>
 <p>Mã người kiểm duyệt: {moderationActor(e.actor_id)}</p>
 <p>Thời gian: {#if moderationTime(e.acted_at)}<time datetime={moderationTime(e.acted_at)?.iso}>{moderationTime(e.acted_at)?.label}</time>{:else}Không ghi nhận{/if}</p>
 {#if e.prior_state||e.new_state}<small>{moderationStateLabel(e.prior_state)} → {moderationStateLabel(e.new_state)}</small>{/if}
 {#if !e.reason&&e.action!=='approve'}<small>{moderationReasonLabel(e.reason)}</small>{/if}
</div>{:else}<p class="muted">Chưa có lịch sử.</p>{/each}{/if}</section>
{:else}<div class="pills">{#each Object.entries(names) as [key,label]}<button class="pill" aria-pressed={status===key} onclick={()=>{status=key;offset=0;void load();}}>{label}</button>{/each}</div><div class="filter-bar"><Input label="Tìm kiếm" hideLabel type="search" placeholder="Tìm đánh giá hoặc sản phẩm" bind:value={q}/><label><span class="grip-sr">Số sao</span><select bind:value={rating}><option value="">Mọi mức sao</option>{#each [1,2,3,4,5] as n}<option value={String(n)}>{n} sao</option>{/each}</select></label><label>Từ ngày<input type="date" bind:value={after}/></label><label>Đến ngày<input type="date" bind:value={before}/></label><Button compact disabled={busy} onclick={()=>{offset=0;void load()}}>Lọc đánh giá</Button></div>
{#if busy}<p>Đang tải…</p>{:else}{#each shown as r}<article class="queue-row"><div><strong>{r.title||r.product_id}</strong><small>{r.product_id} · {r.rating}/5</small></div><StatusBadge>{moderationStateLabel(r.state)}</StatusBadge><button class="textlink" onclick={()=>open(r)}>Xem đánh giá</button></article>{:else}<p class="empty">Không có đánh giá phù hợp.</p>{/each}<div class="actions"><Button compact variant="secondary" disabled={offset===0} onclick={()=>{offset=Math.max(0,offset-pageSize);void load()}}>Trang trước</Button><Button compact variant="secondary" disabled={rows.length<pageSize} onclick={()=>{offset+=pageSize;void load()}}>Trang sau</Button></div>{/if}{/if}</div>

<style>.moderation-event{padding:12px 0;border-top:1px solid var(--line);overflow-wrap:anywhere}.moderation-event p{margin:0 0 4px}.moderation-event small{color:var(--muted)}</style>
