<script lang="ts">
 import OrderScheduleResult from '../commerce/OrderScheduleResult.svelte';
 import {groupReference} from "../commerce/fulfillment-context";
 import OrderSchedule from "../commerce/OrderSchedule.svelte";
 import {untrack} from 'svelte';import {Button,StatusBadge} from '../../lib/foundation';import {ApiError} from './adminApi';import {staff} from './request';
 type Line={line_id?:string;name:string;variant_label?:string;sku?:string};type Group={id:string;label:string;method:string;slot:string;status:string;version:number;reschedule_slots?:string[];reschedule_blocked_reason?:string|null;allocations:{line_id:string;quantity:number}[];events:{event:string;slot:string;created_at:string}[]};
 type Data={groups:Group[];history:{status:string;created_at:string}[]};
 let {id,reference,status,lines=[],readOnly=false,refresh,onInteraction}:{id:string;reference?:string;status:string;lines?:Line[];readOnly?:boolean;refresh?:(focused?:boolean)=>Promise<boolean>;onInteraction?:()=>void}=$props();
 let d=$state<Data>({groups:[],history:[]}),loading=$state(false),busy=$state(false),err=$state(''),msg=$state(''),gid=$state(''),act=$state(''),slot=$state(''),qty=$state<Record<string,number>>({});
 const labels:Record<string,string>={preparing:'Đang chuẩn bị',in_transit:'Đang vận chuyển',ready:'Sẵn sàng nhận',completed:'Hoàn thành',cancelled:'Đã hủy',created:'Đã tạo',split:'Đã tách nhóm',rescheduled:'Đã đổi lịch',pending:'Chờ xác nhận',confirmed:'Đã xác nhận',shipping:'Đang giao',delivered:'Đã giao'};
 let outcome=$state<{orderId:string;groupId:string;ordinal:string;oldDate:string;acceptedDate:string}|null>(null),verified=$state(false),verifying=$state(false),opening=$state(false),readbackError=$state('');
 const outcomeGroup=$derived(verified&&outcome?d.groups.find(g=>g.id===outcome?.groupId):undefined);
 async function verifyResult(key:string){
   if(verifying||!outcome||outcome.orderId!==key)return false;
   const n=++seq;verifying=true;verified=false;fresh=false;readbackError='';
   try{
    // Always await BOTH read paths; no mutation is sent by verification.
    const [orderRead,groupRead]=await Promise.allSettled([refresh?.(true)??Promise.resolve(false),staff<Data>('orders/'+encodeURIComponent(key)+'/fulfillment')]);
    if(id!==key||n!==seq||!outcome)return false;
    const orderOK=orderRead.status==='fulfilled'&&orderRead.value;
    const groupsOK=groupRead.status==='fulfilled';
    if(groupsOK)d=groupRead.value;
    verified=fresh=!!orderOK&&groupsOK;
    if(!verified)readbackError=!orderOK&&!groupsOK?'Chưa tải lại được đơn hàng và nhóm giao nhận.':!orderOK?'Chưa tải lại được thông tin đơn hàng.':'Chưa tải lại được nhóm giao nhận.';
    return verified;
   }finally{if(id===key&&n===seq)verifying=false}
 }
 async function openCanonicalOrder(){
   if(verifying||!outcome)return;
   const key=id;opening=true;
   // A previously verified result is historical. Another session may have
   // changed it since the result was displayed. Remain focused until the
   // current order AND fulfillment are re-read; stale detail never opens.
   if(await verifyResult(key)&&id===key&&outcome?.orderId===key){
    outcome=null;opening=false;err='';msg='';
   }
 }
 function retryResult(){if(opening)void openCanonicalOrder();else void verifyResult(id)}
 const changing=$derived(gid&&act==="reschedule"?d.groups.find(g=>g.id===gid):null);
 let fresh=$state(false),seq=0;
 async function load(key:string){const n=++seq;loading=true;fresh=false;err='';gid='';try{const v=await staff<Data>('orders/'+encodeURIComponent(key)+'/fulfillment');if(n===seq){d=v;fresh=true;}}catch(e){if(n===seq)err=(e as Error).message;}finally{if(n===seq)loading=false;}}
 $effect(()=>{const key=id;untrack(()=>{outcome=null;opening=false;verifying=false;void load(key);});return ()=>{seq++;};});
 // Resolve allocation identity against immutable purchase-time lines, never
 // current Catalog labels or a ProductModel-only fallback.
 const lineName=(key:string)=>{const line=lines.find(x=>x.line_id===key);return line?[line.name,line.variant_label,line.sku?'SKU '+line.sku:''].filter(Boolean).join(' · '):'Không tìm thấy dòng sản phẩm đã đặt';};
 function next(g:Group){if(!['pending','confirmed','shipping'].includes(status))return '';return g.status==='preparing'?(g.method==='pickup'?'ready':'in_transit'):['in_transit','ready'].includes(g.status)?'completed':'';}
 function choose(g:Group,a:string){onInteraction?.();gid=g.id;act=a;slot='';qty={};err='';msg='';}
 async function apply(g:Group){if(busy||readOnly||!fresh||gid!==g.id)return;const split=act==='split',reschedule=act==='reschedule';if(reschedule&&!g.reschedule_slots?.includes(slot)){err='Chọn lịch khả dụng.';return;}const items=g.allocations.filter(a=>qty[a.line_id]>0).map(a=>({line_id:a.line_id,quantity:qty[a.line_id]}));
 if(split&&(!items.length||items.some(x=>!Number.isSafeInteger(x.quantity)||x.quantity>g.allocations.find(y=>y.line_id===x.line_id)!.quantity)||items.reduce((n,a)=>n+a.quantity,0)>=g.allocations.reduce((n,a)=>n+a.quantity,0))){err='Chọn số lượng hợp lệ và giữ ít nhất một sản phẩm trong nhóm gốc.';return;}
 const key=id,ordinal=groupReference(g,d.groups.findIndex(x=>x.id===g.id)),oldDate=g.slot;busy=true;err='';try{const updated=await staff<Data>('orders/'+encodeURIComponent(id)+'/fulfillments/'+encodeURIComponent(g.id)+'/'+(split?'split':reschedule?'reschedule':'transition'),'POST',{version:g.version,...(split?{items}:reschedule?{slot}:{status:act})});if(id!==key)return;d=updated;gid='';
 if(reschedule){opening=false;outcome={orderId:key,groupId:g.id,ordinal,oldDate,acceptedDate:updated.groups.find(x=>x.id===g.id)?.slot||''};fresh=false;await verifyResult(key);}
 else{msg='Đã cập nhật nhóm giao nhận.';void refresh?.();}}catch(e){err=(e as Error).message;if(e instanceof ApiError&&e.status===409){fresh=false;gid='';slot='';err+=' Tải lại nhóm để kiểm tra trạng thái mới.';}}finally{busy=false;}}
</script>
<section class={["panel",{rescheduling:!!changing||!!outcome,"order-operation-focused":!!changing||!!outcome,"order-result-focused":!!outcome}]}>
{#if outcome}
 <OrderScheduleResult kind="success" reference={reference||id} ordinal={outcome.ordinal} oldDate={outcome.oldDate} acceptedDate={outcome.acceptedDate} current={outcomeGroup} orderStatus={labels[status]||status} {verified} loading={verifying} message={readbackError} openOrder={openCanonicalOrder} openList={()=>{location.hash='/admin/orders'}} retry={retryResult}/>
{:else if changing}
 <OrderSchedule staff reference={reference||id} ordinal={groupReference(changing,d.groups.indexOf(changing))} allocations={changing.allocations.map(a=>lineName(a.line_id)+' × '+a.quantity)} label={changing.label} status={labels[changing.status]||changing.status} current={changing.slot} days={changing.reschedule_slots||[]} bind:value={slot} {busy} keep={()=>gid=''} confirm={()=>changing&&apply(changing)}/>
 {#if err}<p role="alert">{err} <button onclick={()=>load(id)}>Tải lại</button></p>{/if}
{:else}<h2>Nhóm giao nhận</h2>{#if err}<p class="error-msg" role="alert">{err} <button class="textlink" onclick={()=>load(id)}>Tải lại</button></p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#if loading}<p role="status">Đang tải nhóm giao nhận…</p>{:else}{#each d.groups as g,i (g.id)}<article class="variant"><h3>Nhóm {i+1} · {g.label}</h3><StatusBadge>{labels[g.status]??g.status}</StatusBadge><p>Lịch hẹn: {g.slot}</p>{#each g.allocations as a}<p>{lineName(a.line_id)} × {a.quantity}</p>{/each}
<details><summary>Lịch sử nhóm</summary>{#each g.events as e}<p>{labels[e.event]??e.event} · {new Date(e.created_at).toLocaleString('vi-VN')}</p>{/each}</details>
{#if g.reschedule_blocked_reason==='ASSEMBLY_REPLAN_REQUIRED'&&g.status==='preparing'}<p role="status">Nhóm này có dịch vụ lắp đặt cùng ngày đã xác nhận. Cần phối hợp lại dịch vụ trước khi đổi lịch hoặc tách nhóm.</p>{/if}
{#if !readOnly&&fresh}<div class="actions">{#if !g.reschedule_blocked_reason&&g.status==='preparing'&&['pending','confirmed'].includes(status)&&g.allocations.reduce((n,a)=>n+a.quantity,0)>1}<Button compact variant="secondary" onclick={()=>choose(g,'split')}>Tách nhóm</Button>{/if}{#if g.reschedule_slots?.length}<Button compact variant="secondary" onclick={()=>choose(g,'reschedule')}>Đổi lịch giao nhận</Button>{/if}{#if next(g)}<Button compact variant="secondary" onclick={()=>choose(g,next(g))}>{labels[next(g)]}</Button>{/if}</div>
{#if gid===g.id}<div class="preview"><h3>{act==='split'?'Tách sản phẩm sang nhóm mới':'Xác nhận: '+labels[act]}</h3>{#if act==='split'}{#each g.allocations as a}<label>{lineName(a.line_id)} · tối đa {a.quantity}<input type="number" min="0" max={a.quantity} step="1" bind:value={qty[a.line_id]}/></label>{/each}{/if}<div class="actions"><Button compact disabled={busy} onclick={()=>apply(g)}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>gid=''}>Hủy</Button></div></div>{/if}{/if}</article>{:else}<p>Chưa có nhóm giao nhận.</p>{/each}
<details><summary>Lịch sử đơn hàng</summary>{#each d.history as h}<p>{labels[h.status]??h.status} · {new Date(h.created_at).toLocaleString('vi-VN')}</p>{/each}</details>{/if}{/if}</section>

<style>
:global(.admin-page:has(.rescheduling)>.editor-grid),:global(.admin-page:has(.rescheduling)>.page-head),:global(.admin-page:has(.rescheduling)>.back){display:none}.panel.rescheduling{border:0!important;background:none!important;padding:0!important;margin:0!important;box-shadow:none}
</style>