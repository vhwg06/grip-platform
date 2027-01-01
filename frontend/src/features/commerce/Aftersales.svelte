<script lang="ts">
  import {groupReference,fulfillmentDate} from './fulfillment-context';
  import {ServiceError} from './api';
  import {viewer} from '../accountbiz/session';
  import {createOrderActionScope} from './order-action-scope';
  import {captureAftersalesSubmission,matchesAftersalesDraft,matchesAftersalesResponse} from './aftersales-submission';
  import {aftersalesEligibility,aftersalesQuantityLimit,aftersalesReasonMinimum,aftersalesReasonValid} from './aftersales-eligibility';
  import {readAftersalesCaseIndex,readAftersalesCaseSource} from './aftersales-case-context';
  import {aftersalesStatusLabel} from './aftersales-status';
  import type {ApiOrder, ApiReturn, ApiCase, FulfillmentView, OrderService} from './api';
  import {orders,afterSaleRequests,submitMockAfterSale} from './cart';
  import {toView,toRequest,navigate,dateText,errText} from './order-view';
  import AftersalesEntry from './AftersalesEntry.svelte';
  import Button from '../../lib/foundation/Button.svelte';
  import StatusBadge from '../../lib/foundation/StatusBadge.svelte';
  let {api,path}:{api:OrderService|null;path:string}=$props();
  const bits=$derived(path.split('/').filter(Boolean));const creating=$derived(bits[1]==='new');const orderId=$derived(creating?bits[2]||'':'');const caseId=$derived(!creating?bits[1]||'':'');
  let liveOrders=$state<ApiOrder[]>([]),liveCases=$state<ApiReturn[]>([]),pending=$state(false),busy=$state(false),error=$state(''),failure=$state(''),nonce=$state(0);
  let supportCases=$state<ApiCase[]>([]),fulfill=$state<FulfillmentView|null>(null);
  let caseSourceOrder=$state<ApiOrder|null>(null),caseSourcePending=$state(false),caseSourceError=$state(''),caseSourceNonce=$state(0);
  let refreshRequired=$state(false),stale=$state(false),unconfirmed=$state(false);
  const actorId=$derived($viewer?.id??null),submissionScope=createOrderActionScope();
  let selected=$state(0),quantity=$state(1),reason=$state('');
  const availableOrders=$derived(api?liveOrders:$orders.map(toView));const returns=$derived(api?liveCases:$afterSaleRequests.map(toRequest));
  const cases=$derived([...returns.map(r=>({...r,intent:'return',next_step:''})),...supportCases.map(r=>({...r,reason:r.description}))].sort((a,b)=>b.created_at.localeCompare(a.created_at)));
  const order=$derived(availableOrders.find(o=>o.id===orderId));const item=$derived(order?.items[selected]);
  const card=$derived(cases.find(r=>r.id===caseId));const remaining=$derived(item?Math.max(0,item.quantity-returns.filter(r=>r.order_id===orderId&&r.line_id===item.line_id&&r.status!=='rejected').reduce((n,r)=>n+(r.quantity||0),0)):0);
  const caseSourceId=$derived(!creating?card?.order_id??'':'');
  const cardOrder=$derived(api?(caseSourceOrder?.id===caseSourceId?caseSourceOrder:null):availableOrders.find(o=>o.id===card?.order_id));const cardItem=$derived(cardOrder?.items.find(l=>l.line_id===card?.line_id));
  const activeGroups=$derived((fulfill?.groups||[]).filter(g=>g.allocations.some(a=>a.line_id===item?.line_id)&&!['completed','cancelled'].includes(g.status)));
  const intents=[['return','Trả sản phẩm'],['damaged','Sản phẩm hư hỏng'],['missing','Thiếu sản phẩm trong đơn'],['part','Thiếu bộ phận sản phẩm'],['quality','Vấn đề chất lượng'],['warranty','Trợ giúp bảo hành']];
  const copy:Record<string,[string,string,string]>={return:['Trả hàng','Chọn sản phẩm, số lượng và lý do cần trả.','Sản phẩm muốn trả'],damaged:['Sản phẩm bị hư hỏng','Xác nhận sản phẩm và mô tả điều đã xảy ra.','Sản phẩm bị hư hỏng'],missing:['Thiếu sản phẩm','Kiểm tra các đợt giao trước khi yêu cầu hỗ trợ.','Sản phẩm chưa thấy trong đơn'],part:['Thiếu bộ phận','Cho biết bộ phận còn thiếu.','Sản phẩm đã nhận'],quality:['Vấn đề chất lượng','Nói cho chúng tôi biết điều đã xảy ra.','Sản phẩm đã mua'],warranty:['Hỗ trợ bảo hành','Xem thông tin đã mua và mô tả vấn đề cần hỗ trợ.','Sản phẩm đã mua']};
  const groupLabels:Record<string,string>={preparing:'Đang chuẩn bị',in_transit:'Đang vận chuyển',ready:'Sẵn sàng nhận',completed:'Hoàn thành',cancelled:'Đã hủy'};
  const intent=$derived(intents.some(i=>i[0]===bits[3])?bits[3]:'');
  const eligibility=$derived(aftersalesEligibility({live:!!api,intent,orderStatus:order?.status,canReturn:order?.can_return,
    item,remaining,fulfillmentKnown:!!fulfill,hasActiveFulfillment:activeGroups.length>0}));
  const permitted=$derived(eligibility.allowed);
  const limit=$derived(aftersalesQuantityLimit(intent,remaining,item?.quantity||0,!!api));
  const minimumReasonLength=$derived(aftersalesReasonMinimum(intent,!!api));
  const canSend=$derived(permitted&&!busy&&!refreshRequired&&!unconfirmed&&Number.isSafeInteger(quantity)&&quantity>0&&quantity<=limit&&aftersalesReasonValid(reason,intent,!!api));
  // Only a confirmed return-unavailable read owns this presentation. Stale,
  // failed, unknown, cancelled and mock flows keep their own existing states.
  const returnIneligible=$derived(!!api&&intent==='return'&&eligibility.reason==='return-unavailable'&&typeof order?.can_return==='boolean'&&!refreshRequired&&!failure&&!stale&&!unconfirmed);
  const trackingBlocked=$derived(eligibility.reason==='active-fulfillment');
  const blockedHeading=$derived(eligibility.reason==='cancelled'?'Đơn hàng đã hủy':eligibility.reason==='missing-line'?'Chưa xác định được sản phẩm':
    eligibility.reason==='fulfillment-unknown'?'Chưa tải được thông tin giao nhận':intent==='return'?'Chưa đủ điều kiện trả hàng':trackingBlocked?'Theo dõi giao hàng':'Chưa thể gửi yêu cầu này');
  const blockedText=$derived(eligibility.reason==='cancelled'?'Đơn hàng đã hủy nên không thể gửi yêu cầu sau mua này.':
    eligibility.reason==='missing-line'?'Đơn hàng thiếu định danh dòng sản phẩm. Vui lòng kiểm tra lại thông tin đơn hàng.':
    eligibility.reason==='fulfillment-unknown'?'Cần kiểm tra lại thông tin giao nhận trước khi báo thiếu.':
    intent==='return'?(order?.status==='delivered'?'Không còn số lượng đủ điều kiện trả cho sản phẩm này.':'Theo trạng thái hiện tại, đơn này chưa hỗ trợ trả hàng.'):
    trackingBlocked?'Kiểm tra các nhóm đang hoạt động trước khi báo thiếu.':'Loại hỗ trợ này khả dụng sau khi giao nhận hoàn tất.');
  $effect(()=>{void path;void actorId;selected=0;quantity=1;reason='';failure='';stale=false;unconfirmed=false;return()=>submissionScope.invalidate();});
  $effect(()=>{
    const id=orderId,actor=actorId;void nonce;error='';refreshRequired=false;
    if(!api)return;
    let active=true;pending=true;liveOrders=[];liveCases=[];supportCases=[];fulfill=null;
    const current=()=>active&&actorId===actor;
    // Only intake needs an exact order and fulfillment. The existing case index
    // is independently available; its detail loads only that case's source.
    Promise.all([id?api.detail(id).then(o=>[o]):Promise.resolve([]),readAftersalesCaseIndex(api),id?api.fulfillment(id):Promise.resolve(null)]).then(([o,index,f])=>{
      if(current()){
        if(id&&o[0]?.id!==id){error='Không xác nhận được đơn hàng hiện tại.';return;}
        liveOrders=o;liveCases=index.returns;supportCases=index.support;fulfill=f;
      }
    }).catch(e=>{if(current())error=errText(e)}).finally(()=>{if(current())pending=false});
    return()=>{active=false};
  });
  $effect(()=>{
    const service=api,source=caseSourceId,ref=caseId,actor=actorId;void caseSourceNonce;
    caseSourceOrder=null;caseSourceError='';caseSourcePending=false;
    if(!service||!source||!ref)return;
    let active=true;caseSourcePending=true;
    const current=()=>active&&api===service&&caseId===ref&&caseSourceId===source&&actorId===actor;
    void readAftersalesCaseSource(source,key=>service.detail(key))
      .then(o=>{if(current())caseSourceOrder=o})
      .catch(e=>{if(current())caseSourceError=errText(e)})
      .finally(()=>{if(current())caseSourcePending=false});
    return()=>{active=false};
  });
  const currentDraft=()=>captureAftersalesSubmission(actorId,order?.id,item?.line_id,intent,quantity,reason);
  async function send(e:SubmitEvent){
    e.preventDefault();if(!order||!item||!canSend||(!api&&intent!=='return'))return;
    const submitted=currentDraft();if(!submitted){failure='Đơn hàng thiếu định danh dòng sản phẩm, chưa thể gửi.';return;}
    const attempt=submissionScope.start(submitted.orderId,path),service=api;
    const current=()=>submissionScope.current(attempt,path,order?.id)&&api===service&&matchesAftersalesDraft(submitted,currentDraft());
    busy=true;failure='';stale=false;unconfirmed=false;
    try{
      let result:ApiReturn|ApiCase;
      if(service){
        result=submitted.intent==='return'?await service.requestReturn(submitted.orderId,submitted.reason,submitted.lineId,submitted.quantity):
          await service.support(submitted.orderId,submitted.lineId,submitted.quantity,submitted.intent,submitted.reason);
      }else{
        const local=$orders.find(o=>o.id===submitted.orderId),line=local?.lines.find(l=>l.key===submitted.lineId);
        if(!local||!line)throw Error('Không tìm thấy sản phẩm đã mua.');
        result=toRequest(submitMockAfterSale(local.id,line.key,'return',submitted.reason,submitted.quantity));
      }
      if(!current())return;
      if(!matchesAftersalesResponse(submitted,result)){unconfirmed=true;throw Error('Chưa xác minh được mã yêu cầu cho sản phẩm đã chọn.');}
      nonce++;navigate('/aftersales/'+encodeURIComponent(result.id));
    }catch(e){
      if(!current())return;
      failure=errText(e);stale=e instanceof ServiceError&&e.status===409;
      if(service){
        unconfirmed=unconfirmed||!(e instanceof ServiceError)||e.status===0||e.status>=500;
        refreshRequired=true;
        try{
          const [o,r,c,f]=await Promise.all([service.detail(submitted.orderId),service.returns(),service.cases(),service.fulfillment(submitted.orderId)]);
          if(current()&&o.id===submitted.orderId){liveOrders=[o];liveCases=r;supportCases=c;fulfill=f;refreshRequired=false;}
        }catch{/* Keep submission blocked until canonical eligibility can be refreshed. */}
      }
    }finally{busy=false;}
  }
</script>
<div class={["gr-commerce",{narrow:!creating||!!intent,"aftersales-focused":!!intent||!!caseId}]}>
  {#if creating&&intent&&order}<a class="back intake-back" href={'#/aftersales/new/'+encodeURIComponent(order.id)}>Hỗ trợ sau mua</a>{:else}<a class="back" href={order?'#/orders/'+encodeURIComponent(order.id):'#/orders'}>← {order?'Quay về đơn hàng':'Đơn hàng của tôi'}</a>{/if}
  {#if pending}<h1>Đang tải yêu cầu…</h1>
  {:else if error}<div class="case-detail"><h1>{caseId?'Không thể tải hồ sơ':'Chưa tải được thông tin'}</h1>
    <section class="next-panel"><h2>{caseId?'Hồ sơ hỗ trợ chưa sẵn sàng':'Không tải được'}</h2><p class="error" role="alert">{error}</p>{#if caseId}<small>Mã yêu cầu</small><strong class="case-ref">{caseId}</strong>{/if}</section>
    <Button onclick={()=>nonce++}>Thử lại</Button> <a href="#/aftersales">Về hỗ trợ sau mua</a></div>
  {:else if creating}
    {#if !order}<div class="empty"><h2>Không tìm thấy đơn hàng</h2><a href="#/orders">Chọn đơn hàng</a></div>
    {:else if !intent}<AftersalesEntry {order}/>
    {:else}
      <div class={["intake",returnIneligible&&"return-ineligible"]}>
       <header><h1>{returnIneligible?'Không đủ điều kiện trả':intent==='missing'&&!activeGroups.length&&order.status==='delivered'?'Hỗ trợ thiếu sản phẩm':copy[intent][0]}</h1><p>{returnIneligible?'Sản phẩm hiện không thể tạo yêu cầu trả hàng.':copy[intent][1]}</p></header>
       <form class="intake-grid" onsubmit={send}>
        {#if item}
        <section class="item-card"><h2>{copy[intent][2]}</h2>
          {#if order.items.length>1}<label class="field">Sản phẩm<select bind:value={selected} disabled={busy||unconfirmed} onchange={()=>{quantity=1;failure='';reason=''}}>{#each order.items as l,i}<option value={i}>{l.name}{l.variant_label?' · '+l.variant_label:''}</option>{/each}</select></label>
          {:else}<strong>{item.name}</strong>{#if item.variant_label}<p>{item.variant_label}</p>{/if}{/if}
          <p class="order-meta">Đơn hàng {order.code||order.id} · {dateText(order.created_at)}</p>
          <dl><div><dt>Số lượng đã mua</dt><dd>{item.quantity}</dd></div>{#if intent==='return'}<div><dt>Có thể trả</dt><dd>{order.can_return?remaining:0}</dd></div>{/if}</dl>
          {#if permitted&&(api||intent==='return')}<div class="qty-field"><label for="aftersales-quantity">{intent==='return'?'Số lượng trả':'Số lượng bị ảnh hưởng'}</label><div class="stepper"><button type="button" aria-label="Giảm số lượng" disabled={busy||unconfirmed||quantity<=1} onclick={()=>quantity=Math.max(1,(quantity||1)-1)}>−</button><input id="aftersales-quantity" type="number" min="1" max={limit} bind:value={quantity} step="1" required disabled={busy||unconfirmed}/><button type="button" aria-label="Tăng số lượng" disabled={busy||unconfirmed||quantity>=limit} onclick={()=>quantity=Math.min(limit,(quantity||0)+1)}>+</button></div></div>{/if}
        </section>
        {/if}
        <div class="next-stack">
         {#if !item}<section class="next-panel"><h2>Chưa có sản phẩm</h2><a href={'#/orders/'+encodeURIComponent(order.id)}>Về đơn hàng</a></section>
         {:else if intent!=='return'&&!api}
          <section class="next-panel"><h2>Chưa thể gửi trực tuyến</h2><p>Giữ lại mã đơn khi liên hệ hỗ trợ. Chưa có yêu cầu nào được gửi.</p></section>
         {:else}
          {#if intent==='missing'}<section class="group-panel"><h2>Các đợt giao của đơn hàng</h2>
           {#each fulfill?.groups||[] as g,i(g.id)}<div class="group-line"><strong>{groupReference(g,i)} · {g.label}</strong><span class={{complete:g.status==='completed'}}>{groupLabels[g.status]||g.status}{g.slot?' · '+fulfillmentDate(g.slot):''}</span>
           {#if g.allocations.some(a=>a.line_id===item?.line_id)}<small>Có sản phẩm đã chọn · Số lượng: {g.allocations.filter(a=>a.line_id===item?.line_id).reduce((total,a)=>total+a.quantity,0)}</small>{/if}</div>{:else}<p>Chưa có nhóm giao nhận được ghi nhận.</p>{/each}
           {#if activeGroups.length}<p>Sản phẩm này vẫn thuộc nhóm đang giao nhận.</p>{/if}
          </section>{/if}
          {#if !permitted}
           {#if returnIneligible}
            <section class="next-panel return-ineligible-note"><h2>{blockedHeading}</h2><p>{blockedText}</p></section>
            <div class="return-ineligible-actions"><a class="action-link" href={'#/orders/'+encodeURIComponent(order.id)}>Về đơn hàng</a></div>
           {:else}
            <section class="next-panel"><h2>{blockedHeading}</h2>
            <p>{blockedText}</p>
            {#if eligibility.reason==='fulfillment-unknown'}<Button variant="secondary" disabled={busy} onclick={()=>nonce++}>Tải lại thông tin</Button>{/if}
            <a class="action-link" href={'#/orders/'+encodeURIComponent(order.id)}>{trackingBlocked?'Theo dõi giao hàng':'Về đơn hàng'}</a></section>
           {/if}
          {:else}
           {#if intent==='part'}<section class="next-panel"><h2>Đường hỗ trợ hiện tại</h2><p>Gửi mô tả bộ phận còn thiếu. Chưa có đường dẫn tự phục vụ.</p></section>
           {:else if intent==='warranty'}<section class="next-panel"><h2>Phạm vi bảo hành</h2><p>Chưa có quyết định bảo hành. Ngày mua không tự động phê duyệt.</p></section>{/if}
           <section class="reason-panel"><label class="field"><strong>{intent==='return'?'Lý do trả hàng':'Mô tả vấn đề'}</strong>
            <span>{intent==='return'?(minimumReasonLength===2?'Nhập lý do ít nhất 2 ký tự trước khi gửi.':'Nhập lý do trước khi gửi.'):intent==='part'?'Bộ phận nào còn thiếu?':'Cho biết điều đã xảy ra với sản phẩm.'}</span>
            <textarea required minlength={minimumReasonLength} maxlength="500" disabled={busy||unconfirmed} bind:value={reason} rows="2" placeholder={intent==='return'?'Nhập lý do':'Nhập mô tả'}></textarea></label></section>
           {#if intent==='damaged'||intent==='warranty'}<section class="next-panel"><h2>{intent==='damaged'?'Kênh hỗ trợ khả dụng':'Tiếp theo'}</h2><p>Theo dõi bước tiếp theo trong hồ sơ sau mua sau khi gửi mô tả.</p></section>{/if}
           <div class="intake-actions"><Button type="submit" disabled={!canSend}>{busy?'Đang gửi…':intent==='return'?'Gửi yêu cầu trả hàng':'Gửi yêu cầu hỗ trợ'}</Button>
           <small>{intent==='return'?'Gửi yêu cầu không đồng nghĩa với việc hoàn tiền.':'Thông tin sản phẩm lấy từ lịch sử đơn hàng.'}</small></div>
          {/if}
         {/if}
         {#if failure}<section class="failure-panel"><h2>{unconfirmed?'Chưa xác nhận được yêu cầu':stale?'Kiểm tra lại yêu cầu':'Chưa gửi được yêu cầu'}</h2>{#if stale}<p>Trạng thái đã thay đổi. Kiểm tra lại điều kiện trước khi gửi.</p>{/if}<p class="error" role="alert">{failure}</p>{#if unconfirmed}<p>Kiểm tra danh sách yêu cầu trước khi gửi lại để tránh tạo thêm hồ sơ.</p><a href="#/aftersales">Xem yêu cầu đã gửi</a>{/if}{#if refreshRequired}<p>Chưa tải được điều kiện mới nhất. Nội dung đã nhập được giữ lại.</p><Button variant="secondary" disabled={busy} onclick={()=>nonce++}>Tải lại điều kiện</Button>{/if}</section>{/if}
        </div>
       </form>
      </div>
    {/if}
  {:else if caseId}
    {#if card}<div class="case-detail"><header><h1>{card.intent==='return'?'Yêu cầu trả hàng':'Hồ sơ hỗ trợ sau mua'}</h1><p class="muted">Mã này liên kết với đơn hàng và sản phẩm.</p></header>
      <section class="next-panel case-status"><small>Mã yêu cầu</small><strong class="case-ref">{card.id}</strong><small>Trạng thái yêu cầu</small><StatusBadge>{aftersalesStatusLabel(card.intent,card.status,!!api)}</StatusBadge><small>Ngày gửi: {dateText(card.created_at)}</small></section>
      <section class="reason-panel"><h2>Sản phẩm liên quan</h2>{#if caseSourcePending}<p role="status">Đang tải thông tin đơn hàng nguồn…</p>{:else if caseSourceError}<p class="error" role="alert">Chưa tải được thông tin đơn hàng nguồn. {caseSourceError}</p><Button variant="secondary" onclick={()=>caseSourceNonce++}>Tải lại thông tin đơn hàng</Button>{:else if cardItem}<p>{cardItem.name} · {cardItem.variant_label||''}{card.quantity?' · Số lượng: '+card.quantity:''}</p>{:else}<p>Thông tin sản phẩm chưa khả dụng.</p>{/if}
        {#if cardOrder}<p class="muted">Đơn hàng {cardOrder.code||cardOrder.id}</p>{/if}<dl><dt>Loại yêu cầu</dt><dd>{intents.find(i=>i[0]===card.intent)?.[1]||'Yêu cầu hỗ trợ'}</dd><dt>{card.intent==='return'?'Lý do trả hàng':'Mô tả vấn đề'}</dt><dd>{card.reason}</dd></dl>
      </section>{#if card.next_step}<section class="next-panel"><h2>Bước tiếp theo</h2><p>{card.next_step}</p></section>{/if}
      <a class="action-link" href={'#/orders/'+encodeURIComponent(card.order_id)}>Về đơn hàng</a></div>
    {:else}<h1>Yêu cầu không khả dụng</h1><p>Chưa tìm thấy mã yêu cầu {caseId} trong phiên này.</p><a href="#/aftersales">Về danh sách yêu cầu</a>{/if}
  {:else}
    <h1>Yêu cầu sau mua</h1><p class="muted">Tra cứu yêu cầu liên quan đến đơn đã mua.</p>
    {#if !cases.length}<div class="empty"><h2>Chưa có yêu cầu</h2><p>Mở một đơn hàng để xem hỗ trợ và điều kiện trả sản phẩm.</p><a class="call" href="#/orders">Xem đơn hàng</a></div>
    {:else}<ul class="case-list">{#each cases as c(c.id)}<li><a href={'#/aftersales/'+encodeURIComponent(c.id)}>{c.id}</a><span>{aftersalesStatusLabel(c.intent,c.status,!!api)}</span><small>{dateText(c.created_at)}</small></li>{/each}</ul>{/if}
  {/if}
</div>

<style>
.intake{min-width:0}.intake header p,.intake small,.case-detail .muted{color:var(--muted)}.intake-grid{margin:36px 0;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(20px,5vw,72px);align-items:start}.intake-grid section,.case-detail section{padding:20px 24px;border-radius:10px;min-width:0;overflow-wrap:anywhere}.item-card,.next-panel{background:#f0ebe4}.reason-panel,.failure-panel{background:#faf4eb}.group-panel{border:1px solid #dbcec2}.intake-grid h2,.case-detail h2{font-size:18px;margin:0 0 10px}.intake-grid .order-meta{font-size:14px;color:var(--muted);margin:20px 0}.item-card dl{margin:20px 0}.item-card dl>div{display:flex;justify-content:space-between;gap:12px;padding:6px 0}.intake-grid dt,.reason-panel label span,.case-detail dt{font-size:14px;color:var(--muted)}.next-stack,.case-detail{display:grid;gap:20px;min-width:0}.intake-grid .field{margin:12px 0 0}.reason-panel textarea{resize:vertical;background:var(--surface)}.group-line{display:grid;gap:4px;margin:16px 0 24px}.group-line span{color:var(--accent)}.group-line .complete{color:#27674d}.action-link{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 20px;background:var(--accent);border-radius:8px;color:white!important;text-decoration:none}.case-detail dt{margin:16px 0 4px}.case-detail dd{overflow-wrap:anywhere}.intake-grid .failure-panel{border-left:3px solid #a83d33}.next-stack>:global(button){justify-self:start;max-width:100%}
@media(max-width:760px){.intake-grid{grid-template-columns:1fr;gap:20px;margin-top:32px}.intake-grid section,.case-detail section{padding:20px}.next-stack>:global(button){width:100%}}

.gr-commerce.aftersales-focused{max-width:720px;padding:24px 64px 80px;background:var(--surface)}
.aftersales-focused .intake-grid{grid-template-columns:minmax(0,1fr);margin:20px 0;gap:18px}
.aftersales-focused .item-card,.aftersales-focused .next-panel,.aftersales-focused .reason-panel{padding:20px}
.aftersales-focused .item-card .order-meta{margin:10px 0;font-size:13px}.aftersales-focused .item-card dl{margin:10px 0}.aftersales-focused .item-card dl>div{padding:3px 0}.aftersales-focused .item-card select{min-height:40px;padding:8px 10px;font-size:14px}.aftersales-focused .item-card .field{margin:8px 0 0}
.qty-field{display:grid;gap:6px;font:var(--label);margin-top:8px}.stepper{display:grid;grid-template-columns:44px 1fr 44px;min-height:44px;border:1px solid var(--line);border-radius:8px;background:var(--surface)}.stepper button,.stepper input{font:var(--body);border:0;color:var(--ink);background:transparent;min-width:0;text-align:center}.stepper button{cursor:pointer}.stepper button:last-child{color:var(--accent)}.stepper button:disabled{opacity:.5}.stepper input{width:100%;appearance:textfield}.stepper input::-webkit-inner-spin-button,.stepper input::-webkit-outer-spin-button{appearance:none}
.aftersales-focused .group-line{margin:12px 0 16px;display:grid;gap:4px}.group-line strong{font-size:14px}.group-line span{font-size:14px}.case-status{display:grid;gap:8px;justify-items:start}.case-status small{color:var(--muted);font-size:13px}.case-ref{display:block;max-width:100%;font-size:24px;font-weight:600;line-height:1.2;overflow-wrap:anywhere;margin:2px 0 12px}.case-detail{gap:16px}.case-detail .action-link{justify-self:start}.case-detail .reason-panel dd{margin-bottom:8px}
@media(max-width:600px){.gr-commerce.aftersales-focused{padding:24px 24px 60px}.aftersales-focused .intake-grid{margin:18px 0}.case-detail .action-link{width:100%}}

.aftersales-focused .intake-grid{gap:12px;margin:14px 0}.aftersales-focused .next-stack{gap:12px}
.aftersales-focused .intake-back{margin-bottom:16px;font-size:14px}.aftersales-focused .intake header p{font-size:14px;line-height:1.45}
.aftersales-focused .intake-grid section,.aftersales-focused .case-detail section{padding:16px}
.aftersales-focused .intake-grid h2{font-size:17px;margin:0 0 8px}.aftersales-focused .intake-grid .field{margin:6px 0 0;gap:5px}.aftersales-focused .item-card select{min-height:40px;padding:6px 10px}.aftersales-focused .item-card .order-meta{margin:8px 0;font-size:12px;line-height:1.35;overflow-wrap:anywhere}.aftersales-focused .item-card dl{margin:6px 0}.aftersales-focused .item-card dl>div{padding:2px 0;line-height:1.35}.aftersales-focused .item-card dt,.aftersales-focused .item-card dd{font-size:13px}.qty-field{margin-top:6px}.aftersales-focused .reason-panel textarea{min-height:74px;line-height:1.4;padding:10px;font-size:14px}.aftersales-focused .next-stack section p{font-size:14px;line-height:1.45;margin:0 0 6px}
.intake-actions{display:grid;gap:8px;justify-items:start}.aftersales-focused .intake-actions small{font-size:12px;line-height:1.3}
.aftersales-focused .group-line{margin:8px 0 12px}.case-status{gap:5px}.aftersales-focused .case-ref{font-size:21px;margin:2px 0 8px;font-variant-numeric:tabular-nums}.aftersales-focused .case-detail{gap:12px}.aftersales-focused .case-detail .reason-panel dd{margin-bottom:4px}.aftersales-focused .case-detail dt{margin:8px 0 2px}.aftersales-focused .case-detail .reason-panel p{margin:4px 0}.case-detail .action-link{width:auto}
@media(max-width:600px){.aftersales-focused .intake-actions{position:sticky;bottom:0;z-index:1;background:var(--surface);padding:8px 0;justify-items:stretch}.aftersales-focused .case-detail .action-link{width:100%}}
/* Confirmed return-ineligible state, source 987:8613 / 987:8657.
   Keep the historical item, explicit eligibility reason and canonical back;
   this is not a submission or an inferred cancellation. */
.aftersales-focused .return-ineligible .intake-grid{gap:20px;margin-top:28px}
.aftersales-focused .return-ineligible .next-stack{gap:20px}
.aftersales-focused .return-ineligible .item-card{background:var(--subtle);padding:24px}
.aftersales-focused .return-ineligible .item-card dl>div{display:grid;grid-template-columns:minmax(0,180px) minmax(0,1fr);gap:0;padding:4px 0}
.aftersales-focused .return-ineligible .item-card dl>div:last-child dd{color:var(--muted)}
.aftersales-focused .return-ineligible .return-ineligible-note{padding:24px;background:#fbf4e9}
.aftersales-focused .return-ineligible .return-ineligible-note h2{font:600 16px/22px var(--font)}
.aftersales-focused .return-ineligible .return-ineligible-note p{padding:12px 16px;margin:10px 0 0;border-radius:8px;background:var(--subtle);color:var(--muted)}
.return-ineligible-actions{margin-top:20px}
.return-ineligible-actions .action-link{width:min(124px,100%);min-height:48px;padding:0 16px;justify-content:flex-start;font:var(--label)}
@media(max-width:600px){
 .aftersales-focused .return-ineligible .item-card,.aftersales-focused .return-ineligible .return-ineligible-note{padding:20px}
 .aftersales-focused .return-ineligible .item-card dl>div{grid-template-columns:minmax(0,1fr) 72px}
 .return-ineligible-actions{margin-top:24px}
 .return-ineligible-actions .action-link{width:100%}
}
</style>
