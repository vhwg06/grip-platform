<script lang="ts">
  import type {ApiOrder, ApiReturn, ApiCase, FulfillmentView, OrderService} from './api';
  import {orders,afterSaleRequests,submitMockAfterSale} from './cart';
  import {statusLabel,toView,toRequest,navigate,dateText,errText} from './order-view';
  import AftersalesEntry from './AftersalesEntry.svelte';
  import Button from '../../lib/foundation/Button.svelte';
  import StatusBadge from '../../lib/foundation/StatusBadge.svelte';
  let {api,path}:{api:OrderService|null;path:string}=$props();
  const bits=$derived(path.split('/').filter(Boolean));const creating=$derived(bits[1]==='new');const orderId=$derived(creating?bits[2]||'':'');const caseId=$derived(!creating?bits[1]||'':'');
  let liveOrders=$state<ApiOrder[]>([]),liveCases=$state<ApiReturn[]>([]),pending=$state(false),busy=$state(false),error=$state(''),failure=$state(''),nonce=$state(0);
  let supportCases=$state<ApiCase[]>([]),fulfill=$state<FulfillmentView|null>(null);
  let refreshRequired=$state(false);
  let selected=$state(0),quantity=$state(1),reason=$state('');
  const availableOrders=$derived(api?liveOrders:$orders.map(toView));const returns=$derived(api?liveCases:$afterSaleRequests.map(toRequest));
  const cases=$derived([...returns.map(r=>({...r,intent:'return',next_step:''})),...supportCases.map(r=>({...r,reason:r.description}))].sort((a,b)=>b.created_at.localeCompare(a.created_at)));
  const order=$derived(availableOrders.find(o=>o.id===orderId));const item=$derived(order?.items[selected]);
  const card=$derived(cases.find(r=>r.id===caseId));const remaining=$derived(item?Math.max(0,item.quantity-returns.filter(r=>r.order_id===orderId&&r.line_id===item.line_id&&r.status!=='rejected').reduce((n,r)=>n+(r.quantity||0),0)):0);
  const cardOrder=$derived(availableOrders.find(o=>o.id===card?.order_id));const cardItem=$derived(cardOrder?.items.find(l=>l.line_id===card?.line_id));
  const activeGroups=$derived((fulfill?.groups||[]).filter(g=>g.allocations.some(a=>a.line_id===item?.line_id)&&!['completed','cancelled'].includes(g.status)));
  const intents=[['return','Trả sản phẩm'],['damaged','Sản phẩm hư hỏng'],['missing','Thiếu sản phẩm trong đơn'],['part','Thiếu bộ phận sản phẩm'],['quality','Vấn đề chất lượng'],['warranty','Trợ giúp bảo hành']];
  const intent=$derived(intents.some(i=>i[0]===bits[3])?bits[3]:'');
  $effect(()=>{void path;selected=0;quantity=1;reason='';failure='';});
  $effect(()=>{const id=orderId;void nonce;error='';refreshRequired=false;if(!api)return;let active=true;pending=true;
    Promise.all([id?api.detail(id).then(o=>[o]):api.list(),api.returns(),api.cases(),id?api.fulfillment(id):Promise.resolve(null)]).then(([o,c,k,f])=>{if(active){liveOrders=o;liveCases=c;supportCases=k;fulfill=f}}).catch(e=>{if(active)error=errText(e)}).finally(()=>{if(active)pending=false});return ()=>{active=false};
  });
  async function send(e:SubmitEvent){
    e.preventDefault();if(!order||!item||busy)return;busy=true;failure='';
    try{
      let ref='';
      if(api){if(!item.line_id)throw new Error('Đơn hàng thiếu định danh dòng sản phẩm, chưa thể gửi.');const r=intent==='return'?await api.requestReturn(order.id,reason,item.line_id,quantity):await api.support(order.id,item.line_id,quantity,intent,reason);ref=r.id;nonce++;}
      else {const local=$orders.find(o=>o.id===order.id);if(!local)throw new Error('Không tìm thấy đơn hàng.');
        ref=submitMockAfterSale(local.id,local.lines[selected].key,'return',reason,quantity).id;}
      navigate('/aftersales/'+encodeURIComponent(ref));
    }catch(e){failure=errText(e);if(api){try{liveOrders=[await api.detail(order.id)];liveCases=await api.returns();supportCases=await api.cases()}catch{refreshRequired=true;}}}finally{busy=false;}
  }
</script>
<div class={["gr-commerce",{narrow:!creating||!!intent}]}>
  {#if creating&&intent&&order}<a class="back" href={'#/aftersales/new/'+encodeURIComponent(order.id)}>Hỗ trợ sau mua</a>{:else}<a class="back" href={order?'#/orders/'+encodeURIComponent(order.id):'#/orders'}>← {order?'Quay về đơn hàng':'Đơn hàng của tôi'}</a>{/if}
  {#if pending}<h1>Đang tải yêu cầu…</h1>
  {:else if error}<h1>Chưa tải được thông tin</h1>{#if caseId}<p>Mã yêu cầu: {caseId}</p>{/if}<p class="error" role="alert">{error}</p><Button onclick={()=>nonce++}>Thử lại</Button>
  {:else if creating}
    {#if !order}<div class="empty"><h2>Không tìm thấy đơn hàng</h2><a href="#/orders">Chọn đơn hàng</a></div>
    {:else if !intent}<AftersalesEntry {order}/>
    {:else}
      <h1>{intents.find(i=>i[0]===intent)?.[1]}</h1><p class="muted">Đơn hàng {order.code||order.id} · {dateText(order.created_at)}</p>
      <form class="stack" onsubmit={send}>
        {#if intent!=='return'&&!api}
          <div class="panel"><h2>{intents.find(i=>i[0]===intent)?.[1]}</h2><p>Đối chiếu thông tin sản phẩm và giữ lại mã đơn {order.code||order.id} khi liên hệ bộ phận chăm sóc khách hàng.</p><p class="muted">Hệ thống hiện chưa tiếp nhận trực tuyến loại yêu cầu này. Chưa có yêu cầu nào được gửi.</p></div>
        {:else if intent==='return'&&!order.can_return}
          <div class="panel"><h2>Chưa đủ điều kiện trả hàng</h2><p>{order.status==='delivered'?'Không còn số lượng sản phẩm đủ điều kiện gửi yêu cầu trả hàng.':'Theo trạng thái hiện tại, đơn này không hỗ trợ gửi yêu cầu trả hàng.'}</p></div>
        {:else if item}
          <h2>{intent==='return'?'Chọn sản phẩm cần trả':'Chọn sản phẩm cần hỗ trợ'}</h2>
          <label class="field">Sản phẩm<select bind:value={selected} onchange={()=>quantity=1}>{#each order.items as l,i}<option value={i}>{l.name}{l.variant_label?' · '+l.variant_label:''}</option>{/each}</select></label>
          <div class="panel"><dl class="rows"><div><dt>Số lượng đã mua</dt><dd>{item.quantity}</dd></div></dl>{#if intent==='return'}<small>Còn có thể yêu cầu: {remaining}</small>{/if}<label class="field">{intent==='return'?'Số lượng muốn trả':'Số lượng bị ảnh hưởng'}<input type="number" min="1" max={intent==='return'?remaining:item.quantity} bind:value={quantity} step="1" required/></label></div>
          {#if intent==='missing'&&activeGroups.length}<p class="panel">Sản phẩm vẫn có nhóm đang giao nhận: {activeGroups.map(g=>g.label+' ('+g.slot+')').join(', ')}. <a href={'#/orders/'+encodeURIComponent(order.id)}>Kiểm tra nhóm giao nhận</a> trước khi báo thiếu.</p>
          {:else if intent!=='return'&&intent!=='missing'&&order.status!=='delivered'}<p>Loại hỗ trợ này khả dụng sau khi giao nhận hoàn tất.</p>
          {:else}
          <label class="field">{intent==='return'?'Lý do trả sản phẩm':'Mô tả vấn đề'}<textarea required minlength={intent==='return'?1:2} maxlength="500" bind:value={reason} rows="4" placeholder="Mô tả ngắn gọn lý do của bạn"></textarea></label>
          <p class="muted">Gửi yêu cầu không đồng nghĩa với việc hoàn tiền. Bạn có thể theo dõi trạng thái sau khi gửi.</p>
          <Button type="submit" disabled={busy||refreshRequired||!reason.trim()||!quantity||quantity>(intent==='return'?remaining:item.quantity)}>{busy?'Đang gửi…':intent==='return'?'Gửi yêu cầu trả hàng':'Gửi yêu cầu hỗ trợ'}</Button>
          {/if}
        {/if}
        {#if failure}<p class="error" role="alert">{failure}</p>{#if refreshRequired}<p>Chưa tải được điều kiện mới nhất.</p><Button variant="secondary" onclick={()=>nonce++}>Tải lại điều kiện</Button>{/if}{/if}
      </form>
    {/if}
  {:else if caseId}
    {#if card}<h1>Chi tiết yêu cầu sau mua</h1><p class="muted">{card.id} · {dateText(card.created_at)}</p>
      <div class="panel"><div class="block-title"><h2>Trạng thái yêu cầu</h2><StatusBadge>{statusLabel[card.status]||card.status}</StatusBadge></div><p>{intents.find(i=>i[0]===card.intent)?.[1]}</p>{#if cardItem}<p>{cardItem.name} · {cardItem.variant_label||''}</p>{/if}<p>{card.reason}</p>{#if card.next_step}<strong>Bước tiếp theo</strong><p>{card.next_step}</p>{/if}{#if card.quantity}<small>Số lượng: {card.quantity}</small>{/if}<a href={'#/orders/'+encodeURIComponent(card.order_id)}>Đơn hàng gốc →</a></div>
    {:else}<h1>Yêu cầu không khả dụng</h1><p>Chưa tìm thấy mã yêu cầu {caseId} trong phiên này.</p><a href="#/aftersales">Về danh sách yêu cầu</a>{/if}
  {:else}
    <h1>Yêu cầu sau mua</h1><p class="muted">Tra cứu yêu cầu liên quan đến đơn đã mua.</p>
    {#if !cases.length}<div class="empty"><h2>Chưa có yêu cầu</h2><p>Mở một đơn hàng để xem hỗ trợ và điều kiện trả sản phẩm.</p><a class="call" href="#/orders">Xem đơn hàng</a></div>
    {:else}<ul class="case-list">{#each cases as c(c.id)}<li><a href={'#/aftersales/'+encodeURIComponent(c.id)}>{c.id}</a><span>{statusLabel[c.status]||c.status}</span><small>{dateText(c.created_at)}</small></li>{/each}</ul>{/if}
  {/if}
</div>
