<script lang="ts">
 import Fulfillment from './Fulfillment.svelte';
 import {onMount,untrack} from 'svelte';import {Input,Button,StatusBadge} from '../../lib/foundation';
 import {isLive} from '../../lib/api-config';import {staff} from './request';import {money} from './catalog';
 import {orders,afterSaleRequests,updateMockOrderAsAdmin,updateMockAfterSaleAsAdmin,addDeliveredExample} from '../commerce/cart';
 type Entry={id:string;code?:string;order_id?:string;customer_name?:string;reason?:string;description?:string;intent?:string;quantity?:number;next_step?:string;line_id?:string;status:string;total_vnd?:number;items?:{line_id?:string;name:string;quantity:number;unit_price_vnd:number}[];created_at?:string};
 let {area,id=''}:{area:'orders'|'checkout'|'aftersales';id?:string}=$props();
 let nextStep=$state('');let q=$state(''),filter=$state(''),choice=$state(''),remote=$state<Entry[]>([]),error=$state(''),notice=$state(''),busy=$state(false),ready=$state(false),loading=$state(false);
 let ret=$derived(area==='aftersales'),title=$derived(ret?'Hậu mãi':area==='checkout'?'Đơn hàng · checkout':'Đơn hàng');
 const names:Record<string,string>={pending:'Chờ xác nhận',confirmed:'Đã xác nhận',processing:'Đang xử lý',shipping:'Đang giao',delivered:'Đã giao',cancelled:'Đã hủy',submitted:'Đã tiếp nhận',in_review:'Đang xem xét',requested:'Đã tiếp nhận',approved:'Đã duyệt',closed:'Đã đóng',rejected:'Đã từ chối',received:'Đã nhận'};
 let rows=$derived<Entry[]>(isLive?remote:ret?$afterSaleRequests.map(r=>({id:r.id,order_id:r.orderId,status:r.status,reason:r.reason,created_at:r.createdAt})):
  $orders.map(o=>({id:o.id,status:o.status,total_vnd:o.total,created_at:o.createdAt,items:o.lines.map(l=>({name:l.name,quantity:l.quantity,unit_price_vnd:l.price}))})));
 let row=$derived(rows.find(x=>x.id===id)),shown=$derived(rows.filter(x=>(!filter||x.status===filter)&&(!q||[x.id,x.code,x.order_id,x.customer_name].join(' ').toLowerCase().includes(q.toLowerCase()))));
 let next=$derived(area==='checkout'||!row?[]:ret&&row.intent?({submitted:['in_review'],in_review:['closed']} as Record<string,string[]>)[row.status]||[]:ret?({submitted:['approved'],requested:['approved','rejected'],approved:isLive?['received']:['closed']} as Record<string,string[]>)[row.status]||[]:({pending:['confirmed','cancelled'],confirmed:['shipping','cancelled'],processing:['shipping','cancelled'],shipping:['delivered']} as Record<string,string[]>)[row.status]||[]);
 let seq=0;async function load(){const n=++seq;choice='';error='';if(!isLive)return;loading=true;try{nextStep='';const list=ret?(await Promise.all([staff<Entry[]>('returns'),staff<Entry[]>('support-cases')])).flat():await staff<Entry[]>('orders');if(n===seq)remote=list;}catch(e){if(n===seq)error=(e as Error).message;}finally{if(n===seq)loading=false;}}
 onMount(()=>{ready=true;});$effect(()=>{const a=area,k=id;if(ready)untrack(()=>{q='';filter='';void load();});});
 async function apply(){if(!row||!next.includes(choice)||busy)return;busy=true;error='';try{
  if(isLive&&row.intent)await staff('support-cases/'+encodeURIComponent(id)+'/transition','POST',{status:choice,next_step:nextStep.trim()||null});
  else if(isLive)await staff((ret?'returns':'orders')+'/'+encodeURIComponent(id),'PATCH',{status:choice});
  else if(ret)updateMockAfterSaleAsAdmin(id,choice as 'approved'|'closed');else updateMockOrderAsAdmin(id,choice as 'shipping'|'delivered'|'cancelled');
  notice='Đã cập nhật trạng thái.';choice='';await load();
 }catch(e){error=(e as Error).message;}finally{busy=false;}}
</script>
<div class="admin-page"><a class="back" href={id?'#/admin/'+area:'#/admin/products'}>← {id?title:'Sản phẩm'}</a>
 <div class="page-head"><div><h1>{id?(row?.code||row?.id||'Chi tiết'):title}</h1><p class="muted">{ret?'Tìm hồ sơ bằng mã yêu cầu hoặc mã đơn hàng.':area==='checkout'?'Tra cứu đơn hàng; màn này chỉ đọc.':'Theo dõi và xử lý đơn hàng.'}</p></div></div>
 {#if error}<p class="error-msg" role="alert">{error} <button class="textlink" onclick={load}>Thử lại</button></p>{/if}{#if notice}<p class="success-msg" role="status">{notice}</p>{/if}
 {#if loading}<p role="status">Đang tải…</p>{:else if !id}
 <div class="filter-bar"><Input label="Tìm kiếm" hideLabel type="search" placeholder="Tìm theo mã hoặc tên…" bind:value={q}/><label><span class="grip-sr">Lọc trạng thái</span><select bind:value={filter}><option value="">Tất cả trạng thái</option>{#each [...new Set(rows.map(x=>x.status))] as s}<option value={s}>{names[s]||s}</option>{/each}</select></label><span class="count">{shown.length} kết quả</span></div>
 {#each shown as x}<article class="queue-row"><div><a class="row-name" href={'#/admin/'+area+'/'+x.id}>{x.code||x.id}</a><small>{x.order_id||x.customer_name||(x.total_vnd!=null?money(x.total_vnd):'')}</small></div><StatusBadge>{names[x.status]||x.status}</StatusBadge><a href={'#/admin/'+area+'/'+x.id}>Xem chi tiết</a></article>{:else}<div class="empty"><h2>{rows.length?'Không tìm thấy kết quả':'Chưa có dữ liệu'}</h2>{#if !isLive&&!ret&&!rows.length}<Button compact variant="secondary" onclick={addDeliveredExample}>Thêm đơn hàng minh họa đã giao</Button>{/if}</div>{/each}
 {:else if row}<div class="editor-grid"><section class="panel"><h2>{ret?'Thông tin hồ sơ':'Chi tiết đơn hàng'}</h2><StatusBadge>{names[row.status]||row.status}</StatusBadge>{#if row.order_id}<p>Đơn hàng: <a href={'#/admin/orders/'+row.order_id}>{row.order_id}</a></p>{/if}{#if row.intent}<p>Yêu cầu: {row.intent} · {row.quantity} sản phẩm</p><p>{row.description}</p>{#if row.next_step}<p>Bước tiếp theo: {row.next_step}</p>{/if}{/if}{#if row.reason}<p>Lý do: {row.reason}</p>{/if}
 {#if row.created_at}<p>Thời gian: {new Date(row.created_at).toLocaleString('vi-VN')}</p>{/if}{#each row.items||[] as line}<p>{line.name} × {line.quantity} · {money(line.unit_price_vnd)}</p>{/each}{#if row.total_vnd!=null}<p><strong>Tổng thanh toán: {money(row.total_vnd)}</strong></p>{/if}</section>
 <aside class="panel"><h2>Thao tác</h2>{#each next as s}<Button compact variant="secondary" onclick={()=>choice=s}>{names[s]||s}</Button>{:else}<p class="muted">Không có thao tác ở trạng thái này.</p>{/each}
 {#if choice}{#if row.intent}<label>Hướng dẫn cho khách hàng<textarea rows="3" maxlength="1000" bind:value={nextStep}></textarea></label>{/if}<p>Xác nhận chuyển sang “{names[choice]}”?</p><div class="actions"><Button compact disabled={busy} onclick={apply}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>choice=''}>Hủy</Button></div>{/if}</aside></div>{#if isLive&&!ret}<Fulfillment {id} status={row.status} lines={row.items||[]} readOnly={area==='checkout'} refresh={load}/>{/if}
 {:else}<p class="empty">Không tìm thấy hồ sơ này.</p>{/if}</div>
