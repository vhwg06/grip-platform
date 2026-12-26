<script lang="ts">
 import {onMount} from 'svelte';import {get} from 'svelte/store';import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {viewer} from './session'; import {messageOf} from './api';import * as mem from './membership';import * as svc from './b2b-api';
 import {formatPrice} from '../storefront/catalog';import {purchaseHandoff} from '../commerce/checkout-state';import {cartLines} from '../commerce/cart';
 let {url}:{url:URL}=$props();let parts=$derived(url.pathname.split('/').filter(Boolean)),page=$derived(parts[1]??'list'),id=$derived(parts[2]??'');
 let type=$derived(url.searchParams.get('type')),source=$derived(url.searchParams.get('source')??'');
 let businesses=$state<mem.Business[]>([]),active=$state<mem.Business|null>(null), rows=$state<svc.RequestDto[]>([]),detail=$state<svc.Detail|null>(null),ready=$state(false),busy=$state(false),err=$state(''),action=$state('');
 let title=$state(''),requirements=$state(''),budget=$state(''),contact=$state(''),revision=$state(''),usage=$state(''),qty=$state('');
 let quotation=$derived(detail?.quotations?.at(-1));
 let seq=0, mounted=$state(false);
 async function load(p:string,rid:string,business:string){const turn=++seq;ready=false;err='';action='';
  try{let list:svc.RequestDto[]=[],d:svc.Detail|null=null;if(p==='request'||p==='sent'){if(!rid)throw Error('missing');d=await svc.readRequest(rid)}
   else if(business&&p==='list')list=await svc.listRequests(business);if(turn!==seq)return;rows=list;detail=d;}
  catch(e){if(turn===seq)err=messageOf(e)}finally{if(turn===seq)ready=true}}
 onMount(()=>{void mem.myBusinesses().then(bs=>{businesses=bs;active=$viewer&&mem.readContext($viewer.id,bs);mounted=true;contact=$viewer?.email??'';if(source==='product'){usage=[url.searchParams.get('product'),url.searchParams.get('variant')].filter(Boolean).join(' · ').slice(0,200);qty=(url.searchParams.get('qty')??'').slice(0,120);}}).catch(e=>{err=messageOf(e);ready=true})});
 $effect(()=>{if(mounted)void load(page,id,active?.id??'')});
 function choose(v:string){active=businesses.find(b=>b.id===v)??null;if($viewer&&active)mem.chooseContext($viewer.id,active.id)}
 async function submit(e:SubmitEvent){e.preventDefault();if(!active||busy)return;busy=true;err='';
  try {const result=await svc.createRequest({business_id:active.id,request_type:type==='order'?'order_assistance':'planning_help',summary:title.trim(),requirements:[requirements.trim(),usage&&'Không gian / sản phẩm: '+usage,qty&&'Quy mô: '+qty,source&&'Ngữ cảnh: '+source].filter(Boolean).join('\n'),budget_note:budget.trim(),preferred_contact:contact.trim()});location.hash='/business/sent/'+result.id;}catch(e){err=messageOf(e)}finally{busy=false}}
 async function confirm(){if(!detail||busy)return;busy=true;err='';try{if(action==='revision')detail=await svc.reviseRequest(detail.request.id,revision.trim());else if(quotation)detail=await svc.decide(detail.request.id,quotation.id,action==='accept');revision='';action='';}catch(e){err=messageOf(e)}finally{busy=false}}
 function checkout(confirmed:boolean){if(!detail?.handoff||!quotation||detail.handoff.order_id)return;
  const h=detail.handoff;const quote=detail.quotations.find(q=>q.id===h.quotation_id);if(!quote||quote.status!=='accepted')return;
  if(get(cartLines).length&&!confirmed){action='replace';return}
  try{purchaseHandoff({businessId:h.business_id,businessName:businesses.find(b=>b.id===h.business_id)?.name,handoffId:h.id,quotationRef:quote.id},quote.lines.map(l=>({id:l.product_id,variantId:l.variant_id,name:l.name,price:l.quoted_unit_price_vnd,quantity:l.quantity,variant:l.label})),confirmed)}catch(e){err=e instanceof Error?e.message:messageOf(e)}}
</script>
<section class="ab"><div class="stack">
 <a class="link" href={page==='list'?'#/account':'#/business'}>← {page==='list'?'Tài khoản của tôi':'Danh sách yêu cầu'}</a>
 {#if err}<p class="warning" role="alert">{err}</p>{/if}
 {#if !ready}<p aria-busy="true">Đang tải yêu cầu doanh nghiệp…</p>
 {:else if page==='list'||page==='new'}
  <h1>{page==='list'?'Giải pháp doanh nghiệp':'Tạo yêu cầu tư vấn'}</h1>
  {#if businesses.filter(b=>b.status==='active').length>1}<label>Doanh nghiệp đang hoạt động<select value={active?.id??''} onchange={e=>choose(e.currentTarget.value)}><option value="">Chọn doanh nghiệp</option>{#each businesses.filter(b=>b.status==='active') as b}<option value={b.id}>{b.name}</option>{/each}</select></label>
  {:else if active}<div class="panel"><small>Doanh nghiệp đang hoạt động</small><h3>{active.name}</h3></div>{/if}
  {#if !active}<div class="panel stack"><p>Chọn doanh nghiệp đang hoạt động để gửi hoặc theo dõi yêu cầu.</p><a href="#/account/membership" class="link">Quản lý doanh nghiệp</a></div>
  {:else if page==='list'}<div class="between"><h2>Yêu cầu của doanh nghiệp</h2><a class="cta" href="#/business/new">Tạo yêu cầu</a></div>{#each rows as r}<article class="panel between"><div class="stack sm"><h3>{r.summary}</h3><span class="pill">{svc.displayStatus(r.status)}</span><small>{new Date(r.created_at).toLocaleDateString('vi-VN')}</small></div><a class="cta secondary" href={'#/business/request/'+r.id}>Mở yêu cầu</a></article>{:else}<p class="panel">Chưa có yêu cầu tư vấn.</p>{/each}
  {:else if type!=='planning'&&type!=='order'}<div class="wide"><div class="two">{#each [['planning','Tư vấn không gian'],['order','Hỗ trợ đơn hàng']] as opt}<div class="panel stack"><h2>{opt[1]}</h2><a class="cta secondary" href={'#/business/new?type='+opt[0]+(source?'&source='+encodeURIComponent(source):'')}>Chọn loại này</a></div>{/each}</div><aside class="panel">Yêu cầu tư vấn không phải đơn đặt hàng.</aside></div>
  {:else}<form class="panel stack" onsubmit={submit}><h2>{type==='planning'?'Tư vấn không gian':'Hỗ trợ đơn hàng'}</h2><Input label="Nhu cầu chính" required minlength={2} maxlength={200} bind:value={title}/><label>Yêu cầu chi tiết<textarea required minlength={2} maxlength={4000} bind:value={requirements}></textarea></label><div class="two"><Input label={type==='planning'?'Không gian / mục đích sử dụng':'Sản phẩm quan tâm'} maxlength={200} bind:value={usage}/><Input label="Số lượng / quy mô" maxlength={120} bind:value={qty}/><Input label="Ngân sách dự kiến" maxlength={300} bind:value={budget}/><Input label="Liên hệ ưu tiên" maxlength={200} bind:value={contact}/></div><Button type="submit" disabled={busy}>Gửi yêu cầu</Button></form>{/if}
 {:else if page==='sent'&&detail}<div class="panel stack"><span class="pill">Đã gửi</span><h1>Đã tiếp nhận yêu cầu</h1><p>{detail.request.summary}</p><a class="cta" href={'#/business/request/'+detail.request.id}>Xem chi tiết</a></div>
 {:else if detail}<header class="stack sm"><h1>{detail.request.summary}</h1><span class="pill">{svc.displayStatus(detail.request.status)}</span></header><div class="wide"><div class="stack"><div class="panel stack"><h2>Nội dung yêu cầu</h2><p style="white-space:pre-line">{detail.request.requirements}</p><small>{detail.request.budget_note}</small></div>
 {#if detail.consultations.length}<section class="panel stack"><h2>Trao đổi tư vấn</h2>{#each detail.consultations as c}<div><p>{c.outcome}</p><small>{c.channel} · {new Date(c.created_at).toLocaleDateString('vi-VN')}</small></div>{/each}</section>{/if}
 {#if detail.proposals.length}<section class="panel stack"><h2>Phương án đã chia sẻ</h2>{#each [...detail.proposals].reverse() as prop}<article class="line-item stack sm"><div class="between"><h3>Phiên bản {prop.version}</h3><span class="pill">{svc.displayStatus(prop.status)}</span></div><p>{prop.summary}</p>{#each prop.lines as l}<small>{l.name} · {l.label} × {l.quantity}</small>{/each}{#if prop.shared_at}<small>{new Date(prop.shared_at).toLocaleDateString('vi-VN')}</small>{/if}</article>{/each}{#if detail.request.status==='proposal_shared'}<Button variant="secondary" onclick={()=>action='revision'}>Yêu cầu điều chỉnh phương án</Button>{/if}</section>{/if}
 {#if detail.revisions.length}<section class="panel stack"><h3>Lịch sử điều chỉnh</h3>{#each detail.revisions as r}<p>{r.note}</p>{/each}</section>{/if}
 </div><aside class="panel stack"><h2>Báo giá</h2>{#if quotation}<span class="pill">{svc.displayStatus(quotation.status)}</span>{#each quotation.lines as l}<div class="between"><span>{l.name} · {l.label} × {l.quantity}</span><strong>{formatPrice(l.quoted_unit_price_vnd*l.quantity)}</strong></div>{/each}<hr/><div class="between"><strong>Tổng báo giá</strong><strong>{formatPrice(quotation.total_vnd)}</strong></div><small>Hiệu lực đến {new Date(quotation.valid_until).toLocaleString('vi-VN')}. Giá và tồn kho sẽ được xác nhận lại ở bước thanh toán.</small>
 {#if quotation.status==='issued'}<Button onclick={()=>action='accept'}>Chấp nhận báo giá</Button><Button variant="secondary" onclick={()=>action='decline'}>Từ chối báo giá</Button><Button variant="secondary" onclick={()=>action='revision'}>Yêu cầu điều chỉnh</Button>
 {:else if detail.handoff&&!detail.handoff.order_id}<Button onclick={()=>checkout(false)}>Tiếp tục mua từ báo giá</Button>
 {:else if detail.handoff?.order_id}<a href={'#/orders/'+detail.handoff.order_id} class="link">Xem đơn hàng</a>{/if}
 {:else}<p class="muted">Chưa có báo giá được phát hành.</p>{/if}</aside></div>
 {#if action==='revision'}<form class="panel stack" onsubmit={e=>{e.preventDefault();void confirm()}}><label>Nội dung cần điều chỉnh<textarea required minlength={2} maxlength={2000} bind:value={revision}></textarea></label><div class="row"><Button disabled={busy} type="submit">Gửi yêu cầu điều chỉnh</Button><Button variant="secondary" onclick={()=>action=''}>Hủy</Button></div></form>
 {:else if action}<div class="panel stack"><h3>{action==='replace'?'Thay giỏ hàng hiện tại bằng sản phẩm trong báo giá?':action==='accept'?'Chấp nhận báo giá?':'Từ chối báo giá?'}</h3><p>Thao tác này không tự động tạo hoặc thanh toán đơn hàng.</p><div class="row"><Button disabled={busy} onclick={()=>action==='replace'?checkout(true):confirm()}>Xác nhận</Button><Button variant="secondary" onclick={()=>action=''}>Hủy</Button></div></div>{/if}
 {:else}<p>Không tìm thấy yêu cầu.</p>{/if}
</div></section>
