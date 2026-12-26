<script lang="ts">
 import {onMount} from 'svelte'; import {get} from 'svelte/store'; import Button from '../../lib/foundation/Button.svelte'; import Input from '../../lib/foundation/Input.svelte';
 import {LIVE,messageOf} from './api';import {viewer} from './session'; import {requests,refreshRequests,submitRequest,requestRevision,demoDecision,statusName,type Intake} from './business';
 import {formatPrice} from '../storefront/catalog';
 let {url}:{url:URL}=$props();let parts=$derived(url.pathname.split('/').filter(Boolean));
 let page=$derived(parts[1]??'list'),entry=$derived($requests.find(x=>x.id===parts[2]));
 let company=$state(''),contact=$state(''),email=$state(''),brief=$state(''),usage=$state(''),qty=$state(''),budget=$state(''),notes=$state(''),revision=$state(''),action=$state(''),busy=$state(false),err=$state(''),loading=$state(LIVE);
 let formType=$derived(url.searchParams.get('type')),source=$derived(url.searchParams.get('source')??''),contextTitle=$derived(source==='product'?'Sản phẩm':source==='guide'?'Cẩm nang':'Yêu cầu trực tiếp');
 let activeQuote=$derived(entry?.status==='quoted'||entry?.status==='quotation_issued');let quoteTotal=$derived(entry?.quote?.items.reduce((s,it)=>s+it.quantity*it.unit_price_vnd,0)??0);
 onMount(()=>{if(source==='product'){usage=[url.searchParams.get('product'),url.searchParams.get('variant')].filter(Boolean).join(' · ').slice(0,160);qty=(url.searchParams.get('qty')??'').slice(0,100)}const user=get(viewer);if(user){contact=user.display_name;email=user.email}if(!LIVE){company='GRIP Studio';contact=contact||'Minh Anh';email=email||'hien@example.test';return}void refreshRequests().catch(e=>err=messageOf(e)).finally(()=>loading=false)});
 async function send(e:SubmitEvent){e.preventDefault();if(busy)return;err='';busy=true;
  try{const body:Intake={company:company.trim(),contact_name:contact.trim(),email:email.trim(),brief:[formType==='planning'?'Tư vấn không gian':'Hỗ trợ đơn hàng',brief.trim(),usage.trim()&&'Không gian: '+usage.trim(),qty.trim()&&'Quy mô: '+qty.trim(),budget.trim()&&'Ngân sách: '+budget.trim(),notes.trim()&&'Ghi chú: '+notes.trim(),source&&'Nguồn: '+contextTitle].filter(Boolean).join('\n')};
   if(!company.trim()||!contact.trim()||!brief.trim())return void(err='Vui lòng nhập đủ thông tin bắt buộc.');
   const result=await submitRequest(body);location.hash='/business/sent/'+encodeURIComponent(result.id);
  }catch(e){err=messageOf(e)}finally{busy=false}}
 async function revise(e:SubmitEvent){e.preventDefault();if(!entry||!revision.trim()||busy)return;err='';busy=true;try{await requestRevision(entry.id,revision.trim());revision='';action=''}catch(e){err=messageOf(e)}finally{busy=false}}
</script>
<section class="ab"><div class="stack">
 <a class="link" href={page==='list'?'#/account':'#/business'}>← {page==='list'?'Tài khoản của tôi':'Danh sách yêu cầu'}</a>
 {#if page==='list'}
  <div class="between"><div class="stack sm"><h1>Giải pháp doanh nghiệp</h1><p class="muted">Theo dõi yêu cầu tư vấn và báo giá của doanh nghiệp.</p></div><a class="cta" href="#/business/new">Tạo yêu cầu</a></div>
  {#if !LIVE}<div class="panel between"><div><small>Doanh nghiệp đang hoạt động</small><h3>GRIP Studio</h3></div><span class="pill">Dữ liệu mẫu</span></div>{/if}
  <h2>Yêu cầu của tôi</h2>
  {#if loading}<p aria-busy="true">Đang tải yêu cầu…</p>{/if}
  {#each $requests as row (row.id)}<article class="panel between"><div class="stack sm"><h3>Yêu cầu {row.id}</h3><span class="pill">{statusName(row.status)}</span><p class="muted">{row.brief.split('\n')[0]}</p></div><a class="cta secondary" href={'#/business/request/'+row.id}>Mở yêu cầu</a></article>{:else}{#if !loading&&!err}<p class="panel">Chưa có yêu cầu tư vấn.</p>{/if}{/each}
 {:else if page==='new'}
  <header class="stack sm"><h1>{formType==='planning'?'Tư vấn không gian':formType==='order'?'Hỗ trợ đơn hàng':'Tạo yêu cầu tư vấn'}</h1><p class="muted">Chọn loại yêu cầu và cung cấp thông tin liên hệ.</p></header>
  <div class="wide"><div class="stack">
  {#if formType!=='planning'&&formType!=='order'}<div class="panel stack"><small>Ngữ cảnh</small><h3>{contextTitle}</h3></div>
   <div class="two">{#each [['planning','Tư vấn không gian','Lên kế hoạch, ngân sách và lựa chọn sản phẩm.'],['order','Hỗ trợ đơn hàng','Tư vấn số lượng và phương án đặt hàng.']] as option}<div class="panel stack"><h2>{option[1]}</h2><p>{option[2]}</p><a class="cta secondary" href={'#/business/new?type='+option[0]+(source?'&source='+encodeURIComponent(source):'')}>Chọn loại này</a></div>{/each}</div>
  {:else}<form class="panel stack" onsubmit={send}><h2>Thông tin yêu cầu</h2>
   <Input label="Doanh nghiệp" bind:value={company} required maxlength={180}/><div class="two"><Input label="Người liên hệ" bind:value={contact} required maxlength={120}/><Input label="Email liên hệ" type="email" bind:value={email} required maxlength={254}/></div>
   <label>Nhu cầu của bạn<textarea bind:value={brief} required maxlength={1200} placeholder="Mô tả yêu cầu"></textarea></label>
   <div class="two"><Input label={formType==='planning'?'Không gian / mục đích sử dụng':'Sản phẩm quan tâm'} bind:value={usage} maxlength={160}/><Input label="Số lượng / quy mô" bind:value={qty} maxlength={100}/><Input label="Ngân sách" bind:value={budget} maxlength={100}/><Input label="Ghi chú bổ sung" bind:value={notes} maxlength={300}/></div>
   <Button type="submit" disabled={busy}>{busy?'Đang gửi…':'Gửi yêu cầu'}</Button></form>{/if}</div>
   <aside class="panel stack"><h3>Phạm vi tư vấn</h3><p>Nội dung yêu cầu không phải là đơn đặt hàng. Giá và khả năng cung ứng cần được xác nhận.</p>{#if !LIVE}<small>Bản demo: chỉ dùng dữ liệu giả lập.</small>{/if}</aside></div>
 {:else if page==='sent'&&entry}<div class="panel stack"><span class="pill">Đã gửi</span><h1>Đã tiếp nhận yêu cầu</h1><p>Mã yêu cầu: {entry.id}</p><a class="cta" href={'#/business/request/'+entry.id}>Xem chi tiết</a></div>
 {:else if page==='request'&&entry}
  <header class="stack sm"><h1>Chi tiết yêu cầu {entry.id}</h1><p class="muted">{statusName(entry.status)}</p></header>
  <div class="panel between"><div><small>Doanh nghiệp</small><h3>{entry.company}</h3></div><small>{entry.contact_name}</small></div>
  <div class="wide"><section class="panel stack"><h2>Nội dung yêu cầu</h2><p style="white-space:pre-line">{entry.brief}</p><small>Liên hệ: {entry.email}</small></section>
   <aside class="panel stack"><h2>Báo giá</h2><span class="pill">{statusName(entry.status)}</span>
    {#if entry.quote}<div class="stack sm">{#each entry.quote.items as item}<div class="between"><span>{item.name} × {item.quantity}</span><strong>{formatPrice(item.unit_price_vnd*item.quantity)}</strong></div>{/each}<hr/><div class="between"><small>Phí giao hàng dự kiến</small><span>{formatPrice(entry.quote.delivery_vnd)}</span></div><div class="between"><strong>Tổng báo giá</strong><strong>{formatPrice(quoteTotal+entry.quote.delivery_vnd)}</strong></div></div>
    {:else}<p class="muted">{activeQuote?'Liên hệ phụ trách để nhận chi tiết báo giá.':'Chưa có bảng báo giá cho yêu cầu này.'}</p>{/if}
   </aside></div>
  <div class="row">{#if activeQuote&&!LIVE}<Button onclick={()=>action='accept'}>Chấp nhận báo giá mẫu</Button><Button variant="secondary" onclick={()=>action='decline'}>Từ chối báo giá</Button>{/if}
  {#if activeQuote||entry.status==='declined'}<Button variant="secondary" onclick={()=>action='revise'}>Yêu cầu điều chỉnh</Button>{/if}</div>
  {#if action==='revise'}<form class="panel stack" onsubmit={revise}><h3>Yêu cầu điều chỉnh báo giá</h3><label>Nội dung cần thay đổi<textarea required maxlength={1200} bind:value={revision}></textarea></label><div class="row"><Button type="submit" disabled={busy}>Gửi yêu cầu điều chỉnh</Button><Button variant="ghost" onclick={()=>action=''}>Hủy</Button></div></form>
  {:else if action==='accept'||action==='decline'}<div class="panel stack"><h3>Xác nhận {action==='accept'?'chấp nhận':'từ chối'} báo giá mẫu?</h3><div class="row"><Button onclick={()=>{if(entry)demoDecision(entry.id,action==='accept'?'accepted':'declined');action=''}}>Xác nhận</Button><Button variant="secondary" onclick={()=>action=''}>Hủy</Button></div></div>{/if}
 {:else if !loading}<p class="panel">Không tìm thấy yêu cầu.</p>{/if}
 {#if err}<p role="alert" class="warning">{err}</p>{/if}
</div></section>
