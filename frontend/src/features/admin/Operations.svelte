<script lang="ts">
 import {QUEUE_FIRST,ACTIVE_ONLY,activeOrder,visibleAdminOrders} from './order-queue';
 import type {FulfillmentView} from "../commerce/api";
 import OrderCancellation from "../commerce/OrderCancellation.svelte";
 import OrderCancelRecovery from "./OrderCancelRecovery.svelte";
 import Fulfillment from './Fulfillment.svelte';import {ApiError} from './adminApi';
 import {onMount,untrack,tick} from 'svelte';import {Input,Button,StatusBadge} from '../../lib/foundation';
 import {isLive} from '../../lib/api-config';import {staff} from './request';import {money} from './catalog';
 import {orders,afterSaleRequests,updateMockOrderAsAdmin,updateMockAfterSaleAsAdmin,addDeliveredExample} from '../commerce/cart';
 type OrderLine={line_id?:string;product_id?:string;variant_id?:string;sku?:string;variant_label?:string;name:string;quantity:number;unit_price_vnd:number};
 type Commercial={regular_merchandise_vnd?:number;automatic_discount_vnd?:number;coupon_discount_vnd?:number;shipping_vnd?:number;shipping_discount_vnd?:number;coupon?:{code?:string}};
 type Snapshot={commercial?:Commercial;assembly_vnd?:number;fulfillment?:{label?:string;method?:string;slot?:string;alternate_collector?:string|null};business?:{name?:string};handoff?:{handoff_id?:string}};
 type Entry={id:string;can_cancel?:boolean;code?:string;order_id?:string;order_code?:string;customer_name?:string;customer_email?:string|null;phone?:string;delivery_address?:string;payment_method?:string;note?:string;checkout_snapshot?:Snapshot;reason?:string;description?:string;intent?:string;quantity?:number;next_step?:string;line_id?:string;status:string;total_vnd?:number;items?:OrderLine[];created_at?:string};
 let {area,id=''}:{area:'orders'|'checkout'|'aftersales';id?:string}=$props();
 let nextStep=$state('');let q=$state(''),filter=$state(''),choice=$state(''),remote=$state<Entry[]>([]),relatedOrder=$state<Entry|null>(null),error=$state(''),notice=$state(''),busy=$state(false),ready=$state(false),loading=$state(false),projectionFresh=$state(false);
 type CancelRecovery={message:string;previousStatus:string;refreshed:boolean};
 let cancelRecovery=$state<CancelRecovery|null>(null),refreshingRecovery=$state(false);
 let ret=$derived(area==='aftersales'),title=$derived(ret?'Hậu mãi':area==='checkout'?'Đơn hàng · checkout':'Đơn hàng');
 const intents:Record<string,string>={damaged:'Sản phẩm hư hỏng',missing:'Thiếu sản phẩm trong đơn',part:'Thiếu bộ phận sản phẩm',quality:'Vấn đề chất lượng',wrong:'Sai sản phẩm',warranty:'Trợ giúp bảo hành',other:'Yêu cầu khác'};
 const names:Record<string,string>={pending:'Chờ xác nhận',confirmed:'Đã xác nhận',processing:'Đang xử lý',shipping:'Đang giao',delivered:'Đã giao',cancelled:'Đã hủy',submitted:'Đã tiếp nhận',in_review:'Đang xem xét',requested:'Đã tiếp nhận',approved:'Đã duyệt',closed:'Đã đóng',rejected:'Đã từ chối',received:'Đã nhận'};
 let rows=$derived<Entry[]>(isLive?remote:ret?$afterSaleRequests.map(r=>({id:r.id,order_id:r.orderId,order_code:$orders.find(o=>o.id===r.orderId)?.id,status:r.status,reason:r.reason,created_at:r.createdAt})):
  $orders.map(o=>({id:o.id,status:o.status,total_vnd:o.total,created_at:o.createdAt,items:o.lines.map(l=>({name:l.name,quantity:l.quantity,unit_price_vnd:l.price}))})));
 let row=$derived(rows.find(x=>x.id===id)),shown=$derived(area==='orders'?visibleAdminOrders(rows,q,filter):rows.filter(x=>(!filter||x.status===filter)&&(!q||[x.id,x.code,x.order_id,x.order_code,x.customer_name].join(' ').toLowerCase().includes(q.trim().toLowerCase()))));
 let orderQueue=$derived(area==='orders'&&!id);
 let restricted=$derived(Boolean(q.trim())||Boolean(filter&&filter!==QUEUE_FIRST));
 let countKnown=$derived(!isLive||projectionFresh);
 let emptyQueue=$derived(orderQueue&&countKnown&&!shown.length);
 let orderQueueDescription=$derived(emptyQueue?(restricted?(q.trim()?'Không có kết quả cho “'+q.trim()+'”.':'Không có kết quả với bộ lọc hiện tại.'):'Cửa hàng chưa có đơn hàng.'): 'Theo dõi và xử lý đơn hàng.');
 function resetQueue(){q='';filter=QUEUE_FIRST;}
 let next=$derived.by(()=>{const available=area==='checkout'||!row?[]:ret&&row.intent?({submitted:['in_review'],in_review:['closed']} as Record<string,string[]>)[row.status]||[]:ret?({submitted:['approved'],requested:['approved','rejected'],approved:isLive?['received']:['closed']} as Record<string,string[]>)[row.status]||[]:({pending:['confirmed','cancelled'],confirmed:['shipping','cancelled'],processing:['shipping','cancelled'],shipping:['delivered']} as Record<string,string[]>)[row.status]||[];
 // Cancellation eligibility is authoritative on the live order, not inferred
 // from the parent status when individual fulfillment groups have started.
 return isLive?(!projectionFresh?[]:available.filter(action=>action!=='cancelled'||row?.can_cancel===true)):available;});
 const actionName=(s:string)=>s==='cancelled'?'Hủy đơn hàng':names[s]||s;
 // Restore focus only for the active order visit and while the transition still
 // owns focus. A later user focus/navigation must win over async readback.
 let workspace:HTMLElement|null=$state(null),visit=0,focusRevision=0,operation=0;
 const captureFocus=()=>({workspace,visit,focusRevision,area,id,hash:location.hash,owner:document.activeElement});
 type CancelFocus=ReturnType<typeof captureFocus>;
 async function focusAfter(scope:CancelFocus,...selectors:string[]){
  await tick();
  if(!scope.workspace?.isConnected||workspace!==scope.workspace||visit!==scope.visit||area!==scope.area||id!==scope.id||location.hash!==scope.hash||focusRevision!==scope.focusRevision||!document.hasFocus())return;
  if(document.activeElement!==scope.owner&&document.activeElement!==document.body)return;
  for(const selector of selectors){const node=workspace.querySelector<HTMLElement>(selector);if(node&&!node.matches(':disabled')&&node.getClientRects().length){node.focus();return;}}
 }
 function chooseAction(action:string){
  if(busy||!next.includes(action))return;
  if(action!=='cancelled'){cancelRecovery=null;choice=action;return;}
  const scope=captureFocus();cancelRecovery=null;choice=action;void focusAfter(scope,'#cancel-title');
 }
 function keepOrder(){
  if(busy||choice!=='cancelled')return;
  const scope=captureFocus();choice='';void focusAfter(scope,'#admin-cancel-trigger','#admin-order-heading');
 }
 function cancelEscape(event:KeyboardEvent){
  if(event.key!=='Escape'||event.defaultPrevented||busy||choice!=='cancelled'||!next.includes(choice)||!workspace?.contains(document.activeElement))return;
  event.preventDefault();keepOrder();
 }
 let seq=0;async function load(quiet=false,strictCancellationRead=false){const n=++seq;choice='';error='';if(!isLive)return true;projectionFresh=false;if(!quiet)loading=true;try{nextStep='';if(ret){const [returns,cases,allOrders]=await Promise.all([staff<Entry[]>('returns'),staff<Entry[]>('support-cases'),staff<Entry[]>('orders')]);if(n!==seq)return false;const byId=new Map(allOrders.map(o=>[o.id,o]));remote=[...returns,...cases].map(c=>({...c,order_code:byId.get(c.order_id||'')?.code}));const current=remote.find(c=>c.id===id);relatedOrder=current?.order_id?byId.get(current.order_id)||null:null;}else{const list=await staff<Entry[]>('orders');if(n===seq){remote=list;relatedOrder=null;}}if(n===seq){projectionFresh=true;return true;}return false;}catch(e){if(n===seq){error=(e as Error).message;if(strictCancellationRead&&e instanceof ApiError&&(e.status===401||e.status===403)){remote=[];relatedOrder=null;}}return false;}finally{if(n===seq)loading=false;}}
 onMount(()=>{ready=true;const changed=(event:FocusEvent)=>{if(event.target!==document.body)focusRevision++;};document.addEventListener('focusin',changed);return()=>{visit++;document.removeEventListener('focusin',changed);};});
 $effect(()=>{const a=area,k=id;if(ready)untrack(()=>{visit++;operation++;busy=false;cancelRecovery=null;refreshingRecovery=false;q='';filter=a==='orders'?QUEUE_FIRST:'';void load();});});
 async function refreshCancellationRecovery(){
  if(!cancelRecovery||refreshingRecovery||busy||loading)return;
  const scope=captureFocus(),activeRecovery=cancelRecovery,key=id,section=area,actionVisit=visit;
  refreshingRecovery=true;notice='';
  try{
   const refreshed=await load(false,true);
   if(id!==key||area!==section||visit!==actionVisit)return;
   if(refreshed){cancelRecovery=null;error='';await focusAfter(scope,'#admin-order-heading');}
   else{cancelRecovery={...activeRecovery,refreshed:false};error='';await focusAfter(scope,'#admin-order-error');}
  }finally{if(id===key&&area===section&&visit===actionVisit)refreshingRecovery=false;}
 }
 async function apply(){if(!row||!next.includes(choice)||busy)return;const target=id,section=area,selected=choice,previousStatus=row.status,actionVisit=visit,token=++operation,scope=selected==='cancelled'?captureFocus():null;const current=()=>id===target&&area===section&&visit===actionVisit&&operation===token;busy=true;error='';notice='';try{
  if(isLive&&row.intent)await staff('support-cases/'+encodeURIComponent(target)+'/transition','POST',{status:selected,next_step:nextStep.trim()||null});
  else if(isLive)await staff((ret?'returns':'orders')+'/'+encodeURIComponent(target),'PATCH',{status:selected});
  else if(ret)updateMockAfterSaleAsAdmin(id,choice as 'approved'|'closed');else updateMockOrderAsAdmin(id,choice as 'shipping'|'delivered'|'cancelled');
  if(current()){cancelRecovery=null;notice='Đã cập nhật trạng thái.';choice='';await load();if(scope)await focusAfter(scope,'#admin-order-error','#admin-order-heading');}
 }catch(e){if(current()){const message=(e as Error).message;choice='';if(isLive&&e instanceof ApiError&&e.status===409){
   const refreshed=await load(false,section==='orders'&&selected==='cancelled');
   if(current()){
    if(section==='orders'&&selected==='cancelled'){
     cancelRecovery={message,previousStatus,refreshed:refreshed&&!!row};error='';
    }else error=message+(refreshed?' Dữ liệu đơn hàng đã được tải lại.':' Không thể tải lại trạng thái mới; vui lòng thử lại.');
    notice='';
   }
  }else error=message;if(scope)await focusAfter(scope,'#admin-order-error','#admin-order-heading');}}finally{if(operation===token)busy=false;}}
</script>
<svelte:window onkeydown={cancelEscape}/>
<div bind:this={workspace} class={["admin-page",{"cancel-focused":choice==="cancelled"&&next.includes(choice),"cancel-recovery-focused":!!cancelRecovery,"order-queue-empty":emptyQueue}]}><a class="back" href={cancelRecovery?'#/admin/orders/'+id:id?'#/admin/'+area:'#/admin/products'} onclick={(e)=>{if(cancelRecovery){e.preventDefault();void refreshCancellationRecovery();}else if(choice==="cancelled"&&next.includes(choice)){e.preventDefault();keepOrder();}}}>{cancelRecovery?'Quay lại đơn hàng':'← '+(choice==="cancelled"&&next.includes(choice)?"Quay lại đơn hàng":id?title:'Sản phẩm')}</a>
 {#if cancelRecovery}<OrderCancelRecovery message={cancelRecovery.message} status={projectionFresh&&row?(names[row.status]||row.status):null} previousStatus={names[cancelRecovery.previousStatus]||cancelRecovery.previousStatus} refreshed={cancelRecovery.refreshed&&projectionFresh} loading={refreshingRecovery||loading} refresh={()=>void refreshCancellationRecovery()}/>{/if}
 <div class="page-head"><div><h1 id="admin-order-heading" tabindex="-1">{id?(ret?'Hồ sơ hậu mãi'+(row?.order_code?' · '+row.order_code:''):(row?.code||row?.id||'Chi tiết')):title}</h1><p class="muted">{ret?'Tìm hồ sơ bằng mã yêu cầu hoặc mã đơn hàng.':area==='checkout'?'Tra cứu đơn hàng; màn này chỉ đọc.':orderQueue?orderQueueDescription:'Theo dõi và xử lý đơn hàng.'}</p></div></div>
 {#if error&&!cancelRecovery}<p id="admin-order-error" tabindex="-1" class="error-msg" role="alert">{error} <button class="textlink" onclick={()=>load()}>Thử lại</button></p>{/if}{#if notice}<p class="success-msg" role="status">{notice}</p>{/if}{#if cancelRecovery&&!projectionFresh&&row}<p class="cached-order-note" role="status">Chi tiết đơn hàng bên dưới là dữ liệu đã tải trước đó, chưa được xác nhận lại. Không thể tiếp tục thao tác cho đến khi tải lại.</p>{/if}
 {#if loading}<p role="status">Đang tải…</p>{:else if !id}
 <div class="filter-bar"><Input label="Tìm kiếm" hideLabel type="search" placeholder={area==='orders'?'Tìm theo mã, tên, email hoặc SĐT…':'Tìm theo mã hoặc tên…'} bind:value={q}/><label><span class="grip-sr">Lọc trạng thái</span><select bind:value={filter}>{#if area==='orders'}<option value={QUEUE_FIRST}>Ưu tiên đơn đang xử lý</option><option value={ACTIVE_ONLY}>Chỉ đơn đang xử lý</option>{/if}<option value="">Tất cả trạng thái</option>{#each [...new Set(rows.map(x=>x.status))] as s}<option value={s}>{names[s]||s}</option>{/each}</select></label><span class="count">{shown.length} kết quả</span></div>
 {#if area==='orders'&&filter===QUEUE_FIRST&&shown.some(row=>activeOrder(row.status))}<p class="muted queue-hint">Đơn cần xử lý hiển thị trước; lịch sử vẫn có trong danh sách.</p>{/if}
 {#each shown as x}<article class="queue-row"><div><a class="row-name" href={'#/admin/'+area+'/'+x.id}>{ret?(x.order_code||'Hồ sơ hậu mãi'):(x.code||x.id)}</a><small>{ret?((x.intent?intents[x.intent]||'Yêu cầu hỗ trợ':x.reason||'Yêu cầu trả hàng')):(x.order_id||x.customer_name||(x.total_vnd!=null?money(x.total_vnd):''))}</small></div><StatusBadge>{names[x.status]||x.status}</StatusBadge><a href={'#/admin/'+area+'/'+x.id}>Xem chi tiết</a></article>{:else}
 {#if orderQueue}
  {#if !countKnown}<div class="empty"><h2>Chưa tải được danh sách đơn hàng</h2><p class="muted">Tải lại để xác định có đơn hàng phù hợp hay không.</p></div>
  {:else if restricted}
   <section class="empty order-no-results" aria-label="Kết quả tìm kiếm đơn hàng" data-design-reference="968:5922 968:5923">
    <h2>Không tìm thấy đơn hàng</h2><p class="muted">Thử xóa bộ lọc hoặc tìm bằng mã đơn, tên, email hay số điện thoại khác.</p>
    <Button onclick={resetQueue}>Xóa tìm kiếm và bộ lọc</Button>
   </section>
  {:else if !rows.length}
   <section class="empty order-true-empty" aria-label="Danh sách đơn hàng trống" data-design-reference="970:6906 970:6923">
    <div class="empty-lead"><span class="zero-count" aria-hidden="true">0</span><div><h2>Không có đơn hàng để hiển thị.</h2><p class="muted">Khi có đơn đầu tiên, danh sách sẽ xuất hiện tại đây.</p></div></div>
    <p class="empty-state-note">Đây là trạng thái cửa hàng trống, không phải kết quả tìm kiếm không khớp.</p><p class="muted">Bộ lọc và tìm kiếm sẽ hữu ích khi có dữ liệu.</p>
    {#if !isLive}<Button compact variant="secondary" onclick={addDeliveredExample}>Thêm đơn hàng minh họa đã giao</Button>{/if}
   </section>
  {/if}
 {:else}<div class="empty"><h2>{rows.length?'Không tìm thấy kết quả':'Chưa có dữ liệu'}</h2>{#if !isLive&&!ret&&!rows.length}<Button compact variant="secondary" onclick={addDeliveredExample}>Thêm đơn hàng minh họa đã giao</Button>{/if}</div>{/if}
 {/each}
 {:else if row&&choice==="cancelled"&&next.includes(choice)}<OrderCancellation staff reference={row.code||row.id} status={names[row.status]||row.status} eligible={true} {busy} loadContext={isLive?()=>staff<FulfillmentView>('orders/'+encodeURIComponent(id)+'/fulfillment'):undefined} labelAllocation={a=>{const l=row?.items?.find(x=>x.line_id===a.line_id);return l?[l.name,l.variant_label,l.sku].filter(Boolean).join(' · ')+' × '+a.quantity:'Dòng sản phẩm đã mua × '+a.quantity}} keep={keepOrder} confirm={apply}/>{:else if row}<div class="editor-grid"><section class="panel"><h2>{ret?'Thông tin hồ sơ':'Chi tiết đơn hàng'}</h2><StatusBadge>{names[row.status]||row.status}</StatusBadge>{#if row.order_id}<p>Đơn hàng: <a href={'#/admin/orders/'+row.order_id}>{row.order_code||relatedOrder?.code||'Xem đơn hàng'}</a></p>{/if}{#if row.intent}<p>Yêu cầu: {intents[row.intent]||'Hỗ trợ'} · {row.quantity} sản phẩm</p><p>{row.description}</p>{#if row.next_step}<p>Bước tiếp theo: {row.next_step}</p>{/if}{/if}{#if row.reason}<p>Lý do: {row.reason}</p>{/if}
 {#if !ret&&row.customer_name}<h3>Người mua</h3><p>{row.customer_name}{row.phone?' · '+row.phone:''}</p>{#if row.customer_email}<p>Email đặt hàng: {row.customer_email}</p>{/if}{#if row.delivery_address}<p>{row.delivery_address}</p>{/if}{#if row.note}<p>Ghi chú: {row.note}</p>{/if}{/if}
 {#if row.created_at}<p>Thời gian: {new Date(row.created_at).toLocaleString('vi-VN')}</p>{/if}{#each row.items||[] as line}<p>{line.name} × {line.quantity} · {money(line.unit_price_vnd*line.quantity)}<small>{line.variant_label||''} {line.sku?'· SKU '+line.sku:''} · {money(line.unit_price_vnd)} / sản phẩm</small></p>{/each}
 {#if row.checkout_snapshot?.fulfillment}<h3>Giao nhận đã chọn</h3><p>{row.checkout_snapshot.fulfillment.label||row.checkout_snapshot.fulfillment.method} · {row.checkout_snapshot.fulfillment.slot||'Chưa có lịch'}</p>{#if row.checkout_snapshot.fulfillment.alternate_collector}<p>Người nhận thay: {row.checkout_snapshot.fulfillment.alternate_collector}</p>{/if}{/if}
 {#if row.checkout_snapshot?.commercial}<h3>Tổng hợp tại thời điểm đặt hàng</h3><p>Tiền sản phẩm: {money(row.checkout_snapshot.commercial.regular_merchandise_vnd??0)}</p>{#if row.checkout_snapshot.commercial.automatic_discount_vnd}<p>Ưu đãi sản phẩm: −{money(row.checkout_snapshot.commercial.automatic_discount_vnd)}</p>{/if}{#if row.checkout_snapshot.commercial.coupon_discount_vnd}<p>Mã ưu đãi {row.checkout_snapshot.commercial.coupon?.code||''}: −{money(row.checkout_snapshot.commercial.coupon_discount_vnd)}</p>{/if}<p>Giao nhận: {money(row.checkout_snapshot.commercial.shipping_vnd??0)}</p>{#if row.checkout_snapshot.commercial.shipping_discount_vnd}<p>Giảm phí giao: −{money(row.checkout_snapshot.commercial.shipping_discount_vnd)}</p>{/if}{#if row.checkout_snapshot.assembly_vnd}<p>Lắp đặt: {money(row.checkout_snapshot.assembly_vnd)}</p>{/if}{/if}
 {#if row.payment_method}<p>Phương thức đã chọn: {row.payment_method==='cod'?'Thanh toán khi nhận':row.payment_method}</p>{/if}
 {#if relatedOrder}<h3>Sản phẩm từ đơn hàng</h3>{#each relatedOrder.items?.filter(l=>!row.line_id||l.line_id===row.line_id)||[] as l}<p>{l.name} · {l.variant_label||l.sku||''}</p>{/each}<p>Trạng thái giao nhận của đơn: {names[relatedOrder.status]||relatedOrder.status}</p>{/if}{#if row.total_vnd!=null}<p><strong>Tổng thanh toán: {money(row.total_vnd)}</strong></p>{/if}</section>
 <aside class="panel"><h2>Thao tác</h2>{#each next as s}<Button id={s==='cancelled'?'admin-cancel-trigger':undefined} compact variant="secondary" onclick={()=>chooseAction(s)}>{actionName(s)}</Button>{:else}<p class="muted">Không có thao tác ở trạng thái này.</p>{/each}
 {#if choice&&next.includes(choice)}{#if row.intent}<label>Hướng dẫn cho khách hàng<textarea rows="3" maxlength="1000" bind:value={nextStep}></textarea></label>{/if}<p>{choice==='cancelled'?'Xác nhận hủy đơn hàng?':'Xác nhận chuyển sang “'+names[choice]+'”?'}</p><div class="actions"><Button compact disabled={busy} onclick={apply}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>choice=''}>Hủy</Button></div>{/if}</aside></div>{#if isLive&&!ret}<Fulfillment {id} reference={row.code||row.id} status={row.status} lines={row.items||[]} readOnly={area==='checkout'||!projectionFresh} onInteraction={()=>{if(cancelRecovery){cancelRecovery=null;error='';}}} refresh={(focused=false)=>{if(!focused)notice='Đã cập nhật nhóm giao nhận.';return load(focused);}}/>{/if}
 {:else}<p class="empty">Không tìm thấy hồ sơ này.</p>{/if}</div>

<style>
 .order-queue-empty{max-width:720px;padding-inline:clamp(24px,8.9vw,64px);overflow-wrap:anywhere}
 .order-queue-empty .page-head{margin-bottom:24px}.order-queue-empty .page-head h1{font-size:28px;line-height:34px}.order-queue-empty .page-head p{font-size:14px;line-height:20px;margin:6px 0 0}
 .order-queue-empty .filter-bar{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px 12px;margin:18px 0 24px}.order-queue-empty .filter-bar>:first-child{grid-column:1/-1}.order-queue-empty .filter-bar .count{justify-self:end;align-self:center}
 .order-queue-empty .empty{border-radius:12px;padding:24px;background:var(--subtle);min-width:0}
 .order-queue-empty .empty h2{font:600 21px/27px var(--font);margin:0 0 10px}.order-queue-empty .empty p{font-size:14px;line-height:21px;margin:0 0 16px}.order-no-results :global(button){margin-top:16px;min-height:44px;white-space:normal;text-align:left}
 .order-true-empty{border:1px solid var(--line)}.empty-lead{display:flex;align-items:flex-start;gap:18px}.zero-count{display:grid;place-items:center;flex:0 0 52px;height:52px;border-radius:10px;background:var(--accent);color:#fff;font:600 34px/40px var(--font)}
 .empty-lead>div{min-width:0}.order-true-empty .empty-state-note{color:var(--accent);font-size:13px;margin:20px 0!important}
 @media(max-width:600px){.order-queue-empty{padding-inline:24px}}
 @media(max-width:760px){.order-queue-empty .page-head{margin-bottom:18px}.order-queue-empty .filter-bar{grid-template-columns:minmax(0,1fr) auto;gap:8px 10px;margin:12px 0 24px}.order-queue-empty .filter-bar label{min-width:0}.order-queue-empty .filter-bar select{max-width:100%;min-width:0}.order-queue-empty .empty{padding:20px}.order-queue-empty .empty h2{font-size:19px;line-height:25px}.empty-lead{gap:12px}.order-true-empty .empty-state-note{margin:16px 0!important}}

:global(.admin-page:has(.order-operation-focused)),.cancel-focused,.cancel-recovery-focused{max-width:720px!important;padding:24px 64px 80px!important;background:var(--surface)}
:global(.admin-mode:has(~.admin-page.cancel-focused)),:global(.admin-navigation:has(~.admin-page.cancel-focused)),:global(.admin-mode:has(~.admin-page.cancel-recovery-focused)),:global(.admin-navigation:has(~.admin-page.cancel-recovery-focused)),:global(.admin-mode:has(~.admin-page .order-operation-focused)),:global(.admin-navigation:has(~.admin-page .order-operation-focused)),.cancel-focused>.page-head{display:none!important}
@media(max-width:600px){:global(.admin-page:has(.order-operation-focused)),.cancel-focused,.cancel-recovery-focused{padding:24px 24px 60px!important}}
.cancel-recovery-focused>.page-head{margin:34px 0 24px}.cached-order-note{background:var(--subtle);padding:12px;border-radius:8px;color:var(--muted);font:var(--label)}.cancel-recovery-focused .editor-grid{grid-template-columns:minmax(0,1fr)}.cancel-recovery-focused .editor-grid+:global(.panel){margin-top:16px}
:global(.admin-page:has(.order-result-focused)>.error-msg){display:none!important}
</style>