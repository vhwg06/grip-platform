<script lang="ts">
 import './business-visual.css';
 import {onMount,tick} from 'svelte';import {get} from 'svelte/store';import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {viewer} from './session'; import {ApiError,messageOf} from './api';import * as mem from './membership';import * as svc from './b2b-api';
 import {formatPrice,type CatalogProduct} from '../storefront/catalog';import {getCatalogDetail} from '../storefront/repository';import {contentApi} from '../content/repository';import type {PublicItem} from '../content/domain';import {purchaseHandoff} from '../commerce/checkout-state';import {cartLines} from '../commerce/cart';
 import {businessLineLabel,businessSelectionLabel,handoffSelections} from './business-pack';import {parseHandoffShortages,shortageUnit,type HandoffShortage} from './handoff-availability';import {requestTimeline} from './business-timeline';
 import {consultationSchedule} from './consultation-schedule';
 import {requestRecency} from './request-recency';
 import {quotationIdentity} from './quotation-identity';
 import {businessRevisionPresentation} from './business-revision-presentation';
 import {acceptedHandoffExpired} from './accepted-handoff-expiry';
 import {savedProjection} from './product-projection';
 import {resolveProposalDestination} from './proposal-destination';
 import {proposalCommercialReference} from './proposal-commercial-reference';
 import {createBusinessRequestLoader} from './business-request-loader';
 import {cartReplacementSnapshot,handoffCartGate,createHandoffAttemptGuard} from './handoff-cart-guard';
 import {pendingAdds} from '../storefront/pending-add';
 import {captureRequestDecision,matchesDecisionContext,matchesDecisionResponse,handleDecisionFailure} from './request-decision';
 import {intakeScopeKey,initialIntakeDraft,intakeDraftFingerprint,buildIntakePayload,matchesCreatedIntake,type IntakeDraft} from './business-intake-scope';
 let {url}:{url:URL}=$props();let parts=$derived(url.pathname.split('/').filter(Boolean)),page=$derived(parts[1]??'list'),id=$derived(parts[2]??'');
 let type=$derived(url.searchParams.get('type')),source=$derived(url.searchParams.get('source')??'');
 let contextProduct=$state<CatalogProduct|undefined>(undefined),contextGuide=$state<PublicItem|undefined>(undefined),productLoading=$state(false),guideLoading=$state(false);
 let productId=$derived(url.searchParams.get('product')??''),productSlug=$derived(url.searchParams.get('slug')??productId),guideSlug=$derived(url.searchParams.get('slug')??''),purpose=$derived(url.searchParams.get('step')==='purpose'),productStarted=$derived(url.searchParams.get('step')==='intake'),sourceQuantity=$derived(Number(url.searchParams.get('qty')));
 let productVariant=$derived(contextProduct?.variants?.find(v=>v.id===url.searchParams.get('variant')));
 let formType=$derived(type==='planning'?'Lên phương án':'Hỗ trợ đặt hàng');
 let intakeSubtitle=$derived(type==='order'?'Cho GRIP biết bạn đang muốn hoàn thiện đơn hàng nào.':'Cho GRIP biết nhu cầu để bắt đầu tư vấn.');
 let isIntake=$derived(page==='new'&&(type==='planning'||type==='order'));
 let originHref=$derived(source==='product'&&contextProduct?'#/products/'+encodeURIComponent(contextProduct.slug??productSlug):source==='guide'&&contextGuide?'#/content/'+encodeURIComponent(contextGuide.slug):'#/business');
 let originText=$derived(source==='product'&&contextProduct?'Quay lại sản phẩm':source==='guide'&&contextGuide?'Quay lại hướng dẫn':'Quay lại yêu cầu');
 let directProduct=$derived(source==='product'&&type==='order'&&!purpose);
 let verifiedSelection=$derived(!!productVariant&&Number.isSafeInteger(sourceQuantity)&&sourceQuantity>0&&sourceQuantity<=99);
 let sourcePending=$derived(page==='new'&&!purpose&&!productStarted&&(source==='product'&&(!isIntake||directProduct)&&productLoading||source==='guide'&&!isIntake&&guideLoading));
 let prestart=$derived(page==='new'&&!purpose&&!productStarted&&(source==='product'&&!!contextProduct&&(!isIntake||directProduct&&verifiedSelection)||source==='guide'&&!isIntake&&!!contextGuide));
 let heading=$derived(page==='list'?'Giải pháp doanh nghiệp':purpose||productStarted?(isIntake?formType:'Bắt đầu yêu cầu'):source==='product'?'Nhận tư vấn cho sản phẩm':source==='guide'?'Nhận tư vấn theo nhu cầu':isIntake?formType:'Bắt đầu yêu cầu');
 function startLink(){const q=new URLSearchParams(url.search);if(directProduct)q.set('step','intake');else{q.delete('type');q.set('step','purpose')}return '#/business/new?'+q.toString()}
 function prestartLink(keepType=false){const q=new URLSearchParams(url.search);if(!keepType)q.delete('type');q.delete('step');return '#/business/new'+(q.size?'?'+q.toString():'')}
 function intakeLink(kind?:string){const q=new URLSearchParams(url.search);q.delete('type');if(kind)q.set('type',kind);return '#/business/new'+(q.size?'?'+q.toString():'')}
 $effect(()=>{const p=productId,slug=productSlug,src=source;contextProduct=undefined;productLoading=false;if(src!=='product'||!p||!slug)return;productLoading=true;const ctl=new AbortController();void getCatalogDetail(slug,ctl.signal).then(found=>{if(!ctl.signal.aborted&&found?.id===p)contextProduct=found}).catch(()=>{}).finally(()=>{if(!ctl.signal.aborted)productLoading=false});return()=>ctl.abort()});
 let businesses=$state<mem.Business[]>([]),active=$state<mem.Business|null>(null), rows=$state<svc.RequestDto[]>([]),detail=$state<svc.Detail|null>(null),ready=$state(false),busy=$state(false),err=$state(''),action=$state('');
 let businessName=$derived(businesses.find(b=>b.id===detail?.request.business_id)?.name??'Doanh nghiệp của yêu cầu');
 let requestRows=$derived(rows.map(r=>({...r,recency:requestRecency(r)})));
 const sharedProposals=$derived((detail?.proposals??[]).map(p=>{
  const commercial=proposalCommercialReference(p.lines);
  return {...p,merchandiseReference:commercial.merchandiseVnd,lines:p.lines.map((l,i)=>({...l,referencePrice:commercial.lines[i]}))};
 }).reverse());
 $effect(()=>{const src=source,slug=guideSlug;contextGuide=undefined;guideLoading=false;if(src!=='guide'||!slug)return;guideLoading=true;const ctl=new AbortController();void contentApi.public(ctl.signal).then(items=>{if(!ctl.signal.aborted)contextGuide=items.find(item=>item.slug===slug&&item.kind==='guide')}).catch(()=>{}).finally(()=>{if(!ctl.signal.aborted)guideLoading=false});return()=>ctl.abort()});
 let title=$state(''),requirements=$state(''),budget=$state(''),contact=$state(''),revision=$state(''),usage=$state(''),qty=$state('');
 let intakeOrigin=$derived({source,product:url.searchParams.get('product'),variant:url.searchParams.get('variant'),qty:url.searchParams.get('qty'),slug:url.searchParams.get('slug')});
 let intakeScope=$derived(page==='new'&&active&&$viewer?intakeScopeKey($viewer.id,active.id,intakeOrigin):null);
 let lastIntakeScope:string|null=null;
 function currentIntakeDraft():IntakeDraft{return {title,requirements,budget,contact,usage,qty};}
 function setIntakeDraft(next:IntakeDraft){title=next.title;requirements=next.requirements;budget=next.budget;contact=next.contact;usage=next.usage;qty=next.qty;}
 $effect(()=>{
  const scope=intakeScope;
  if(scope===null){lastIntakeScope=null;return;}
  if(scope!==lastIntakeScope){lastIntakeScope=scope;setIntakeDraft(initialIntakeDraft(intakeOrigin,$viewer?.email??''));}
 });
 $effect(()=>{void url.pathname;void url.search;void $viewer?.id;void active?.id;return()=>intakeAttempt.invalidate();});
 let quotation=$derived(detail?.quotations?.at(-1));let timeline=$derived(detail?requestTimeline(detail):[]);
 let quotationSource=$derived(quotation&&detail?quotationIdentity(quotation,detail.proposals):null);
 let revisionPresentation=$derived(businessRevisionPresentation(detail?.request.status??'',quotation,detail?.proposals??[],detail?.quotations??[]));
 let consultationRows=$derived(detail?.consultations.map(c=>({...c,planned:consultationSchedule(c.scheduled_at)}))??[]);
 type HandoffProblem={title:string;message:string;shortages:HandoffShortage[]};
 let handoffProblem=$state<HandoffProblem|null>(null);let handoffAlert=$state<HTMLElement|undefined>(undefined);
 let mounted=$state(false),readError=$state(''),membershipError=$state('');
 const requestLoader=createBusinessRequestLoader<{rows:svc.RequestDto[];detail:svc.Detail|null}>(state=>{
  ready=state.status!=='loading';readError=state.status==='error'?state.message:'';
  rows=state.status==='ready'?state.data.rows:[];detail=state.status==='ready'?state.data.detail:null;
 },messageOf);
 const membershipLoader=createBusinessRequestLoader<mem.Business[]>(state=>{
  if(state.status==='loading'){ready=false;membershipError='';mounted=false;}
  else if(state.status==='error'){membershipError=state.message;ready=true;}
  else{businesses=state.data;active=$viewer&&mem.readContext($viewer.id,state.data);mounted=true;contact=$viewer?.email??'';}
 },messageOf);
 function loadMembership(){void membershipLoader.load(()=>mem.myBusinesses());}
 let proposalNavigation=$state<{key:string;status:'loading'|'unavailable'|'error'}|null>(null);
 const proposalNavigationAttempt=createHandoffAttemptGuard();
 function resetProposalNavigation(){proposalNavigationAttempt.invalidate();proposalNavigation=null;}
 async function openProposalProduct(proposalId:string,lineIndex:number,productId:string){
  if(!detail||!$viewer||!productId||busy||proposalNavigation?.status==='loading')return;
  const requestId=detail.request.id,route=url.pathname+url.search,actor=$viewer.id,business=active?.id??'',key=proposalId+':'+lineIndex;
  const token=proposalNavigationAttempt.start();
  const current=()=>proposalNavigationAttempt.current(token)&&url.pathname+url.search===route&&$viewer?.id===actor&&(active?.id??'')===business&&
   !busy&&detail?.request.id===requestId&&detail.proposals.find(p=>p.id===proposalId)?.lines[lineIndex]?.product_id===productId;
  proposalNavigation={key,status:'loading'};
  try{
   const result=await resolveProposalDestination(productId,savedProjection,current);
   if(!current())return;
   if(result.status==='available'){proposalNavigation=null;location.hash=result.href;}
   else if(result.status==='unavailable')proposalNavigation={key,status:'unavailable'};
  }catch{if(current())proposalNavigation={key,status:'error'};}
  finally{if(proposalNavigationAttempt.current(token)&&proposalNavigation?.key===key&&proposalNavigation?.status==='loading')proposalNavigation=null;}
 }
 function load(p:string,rid:string,business:string,priorError='',recoveryActor?:string){err=priorError;cancelHandoffConfirmation();decisionAttempt.invalidate();intakeAttempt.invalidate();resetProposalNavigation();handoffProblem=null;
  return requestLoader.load(async()=>{
   let list:svc.RequestDto[]=[],d:svc.Detail|null=null;
   if(p==='request'||p==='sent'){if(!rid)throw Error('Thiếu mã yêu cầu.');d=await svc.readRequest(rid);if(d?.request?.id!==rid||(recoveryActor!==undefined&&$viewer?.id!==recoveryActor))throw Error('Chưa xác minh được yêu cầu hiện tại.');}
   else if(business&&p==='list')list=await svc.listRequests(business);
   return {rows:list,detail:d};
  });
 }
 onMount(()=>{loadMembership();return()=>{membershipLoader.cancel();requestLoader.cancel();handoffAttempt.invalidate();handoffImageRead?.abort();decisionAttempt.invalidate();intakeAttempt.invalidate();resetProposalNavigation();};});
 $effect(()=>{if(mounted){void load(page,id,active?.id??'');return()=>requestLoader.cancel();}});
 function choose(v:string){if(busy)return;active=businesses.find(b=>b.id===v)??null;if($viewer&&active)mem.chooseContext($viewer.id,active.id)}
 async function submit(e:SubmitEvent){
  e.preventDefault();
  const actor=$viewer,requestType=type,scope=intakeScope;
  if(!active||!actor||!scope||busy||!isIntake||(requestType!=='planning'&&requestType!=='order'))return;
  const submitted=currentIntakeDraft(),fingerprint=intakeDraftFingerprint(submitted),route=url.pathname+url.search;
  const payload=buildIntakePayload(active.id,requestType,submitted,source,contextGuide?.slug),token=intakeAttempt.start();
  const current=()=>intakeAttempt.current(token)&&page==='new'&&url.pathname+url.search===route&&intakeScope===scope&&
   $viewer?.id===actor.id&&active?.id===payload.business_id&&intakeDraftFingerprint(currentIntakeDraft())===fingerprint;
  busy=true;err='';
  try{
   const result=await svc.createRequest(payload);
   if(!current())return;
   if(!matchesCreatedIntake(actor.id,payload,result)){err='Chưa xác minh được yêu cầu đã gửi. Vui lòng xem lại danh sách yêu cầu trước khi gửi lại.';return;}
   setIntakeDraft({title:'',requirements:'',budget:'',contact:$viewer?.email??actor.email,usage:'',qty:''});
   location.hash='/business/sent/'+encodeURIComponent(result.id);
  }catch(e){if(current())err=messageOf(e)}finally{busy=false}
 }
 async function openRevision(){if(busy)return;action='revision';await tick();document.querySelector<HTMLTextAreaElement>('.business-revision textarea')?.focus()}
 async function confirm(){
  if(!detail||busy||!$viewer)return;
  const actorId=$viewer.id,businessId=active?.id??'',decisionPage=page,route=url.pathname+url.search;
  const intent=captureRequestDecision(action,detail.request.id,quotation?.id,revision);
  if(!intent){err=action==='revision'?'Vui lòng nhập nội dung điều chỉnh hợp lệ.':'Không thể xác nhận thao tác này. Vui lòng kiểm tra lại yêu cầu.';return;}
  const token=decisionAttempt.start(),origin=id;
  const current=()=>decisionAttempt.current(token)&&id===origin&&page===decisionPage&&url.pathname+url.search===route&&$viewer?.id===actorId&&(active?.id??'')===businessId&&action===intent.kind&&matchesDecisionContext(intent,detail?.request.id,quotation?.id);
  busy=true;err='';
  try{
   const result=intent.kind==='revision'?await svc.reviseRequest(intent.requestId,intent.note):
    await svc.decide(intent.requestId,intent.quotationId,intent.kind==='accept');
   if(!current())return;
   if(!matchesDecisionResponse(intent,result?.request?.id)){err='Chưa xác nhận được kết quả cho yêu cầu hiện tại. Vui lòng tải lại yêu cầu.';return;}
   detail=result;revision='';action='';
  }catch(e){await handleDecisionFailure(e instanceof ApiError?e.status:undefined,current,()=>{err=messageOf(e)},()=>{
   // Close the stale confirmation and use the existing canonical read loader.
   // It removes the old projection while loading and offers only read retry on failure.
   revision='';
   return load(decisionPage,origin,businessId,'Yêu cầu hoặc báo giá đã thay đổi. Vui lòng kiểm tra trạng thái mới nhất trước khi xác nhận lại.',actorId);
  })}finally{busy=false}
 }
 let replacementSnapshot=$state<string|null>(null);
 const handoffAttempt=createHandoffAttemptGuard();
 let handoffImageRead:AbortController|null=null;
 const decisionAttempt=createHandoffAttemptGuard();
 const intakeAttempt=createHandoffAttemptGuard();
 function cancelHandoffConfirmation(){handoffAttempt.invalidate();handoffImageRead?.abort();action='';replacementSnapshot=null;}
 function checkHandoffCart(confirmation:string|null){
  const lines=get(cartLines);
  const decision=handoffCartGate(lines,get(pendingAdds).length,confirmation);
  if(decision==='pending'){
   cancelHandoffConfirmation();handoffProblem=null;
   err='Giỏ hàng còn yêu cầu thêm sản phẩm chưa xử lý. Vui lòng vào giỏ hàng để hoàn tất hoặc bỏ yêu cầu trước khi chuyển báo giá.';return false;
  }
  if(decision==='confirm'){
   replacementSnapshot=cartReplacementSnapshot(lines);action='replace';handoffProblem=null;
   if(confirmation!==null)err='Giỏ hàng đã thay đổi. Vui lòng xác nhận lại trước khi thay giỏ hàng.';return false;
  }
  return true;
 }
 async function checkout(confirmed:boolean){if(busy||!$viewer||!detail?.handoff||!quotation||detail.handoff.order_id)return;
  const h=detail.handoff;const quote=detail.quotations.find(q=>q.id===h.quotation_id);if(!quote||quote.status!=='accepted')return;
  if(confirmed&&(action!=='replace'||replacementSnapshot===null))return;
  const confirmation=confirmed?replacementSnapshot:null;
  err='';handoffProblem=null;
  if(!checkHandoffCart(confirmation))return;
  busy=true;const origin=id,requestId=detail.request.id,attempt=handoffAttempt.start(),actor=$viewer?.id,business=active?.id,route=url.pathname+url.search;
  const currentIntent=()=>{
   const d=detail;
   return handoffAttempt.current(attempt)&&id===origin&&url.pathname+url.search===route&&$viewer?.id===actor&&active?.id===business&&!!d&&d.request.id===requestId&&d.handoff?.id===h.id&&d.handoff.quotation_id===quote.id&&!d.handoff.order_id&&
    d.quotations.some(q=>q.id===quote.id&&q.status==='accepted')&&
    (!confirmed||(action==='replace'&&replacementSnapshot===confirmation));
  };
  try{
   // Current public Catalog media is optional presentation, not purchase
   // authority. Bound and cancel its read; the mandatory handoff read follows
   // so stock, price and exact SKU are verified after any media lookup delay.
   const imageRead=new AbortController();handoffImageRead=imageRead;
   const deadline=setTimeout(()=>imageRead.abort(),5000);
   let projection:Awaited<ReturnType<typeof savedProjection>>=[];
   try{projection=await savedProjection(quote.lines.map(l=>l.product_id),true,imageRead.signal);}
   catch{/* Optional public media unavailable; continue to the mandatory read. */}
   finally{clearTimeout(deadline);imageRead.abort();if(handoffImageRead===imageRead)handoffImageRead=null;}
   if(!currentIntent()||!checkHandoffCart(confirmation))return;
   const current=await svc.currentHandoff(requestId);if(!currentIntent())return;
   // Replacement consent covers the exact observed cart, including changes
   // while both reads ran, and never unresolved Add intents.
   if(!checkHandoffCart(confirmation))return;
   purchaseHandoff({businessId:h.business_id,businessName:businesses.find(b=>b.id===h.business_id)?.name,handoffId:h.id,quotationRef:quote.id,returnTo:'/business/request/'+encodeURIComponent(requestId)},handoffSelections(quote.lines,current.lines,projection),confirmation!==null);
   cancelHandoffConfirmation();
  }catch(e){if(!currentIntent())return;
   cancelHandoffConfirmation();const shortages=e instanceof ApiError&&e.status===409?parseHandoffShortages(e.body,quote.lines):null;
   handoffProblem=shortages?{title:'Số lượng hiện tại không đủ',message:'Chưa thể chuyển toàn bộ số lượng trong báo giá sang giỏ hàng.',shortages}:{
    title:'Chưa thể tiếp tục từ báo giá',message:e instanceof ApiError&&(e.status===401||e.status===403||e.status===404)?'Không thể xác nhận quyền truy cập yêu cầu trong ngữ cảnh hiện tại.':e instanceof ApiError&&e.status===409?'Điều kiện mua hiện tại không còn phù hợp hoặc chưa thể xác nhận.':'Chưa thể kiểm tra điều kiện mua hiện tại. Vui lòng thử lại.',shortages:[]};
   await tick();handoffAlert?.focus();
  }finally{busy=false}}
</script>
{#snippet handoffProblemNotice(problem:HandoffProblem)}<section class="handoff-availability stack sm" bind:this={handoffAlert} tabindex="-1" role="alert" aria-labelledby="handoff-availability-title"><h3 id="handoff-availability-title">{problem.title}</h3><p>{problem.message}</p>{#if problem.shortages.length}<ul class="handoff-shortages">{#each problem.shortages as shortage (shortage.product_id+'|'+shortage.variant_id)}<li><strong>{businessSelectionLabel(shortage.name,shortage.label,shortage.pack)}</strong><small>Mã sản phẩm: {shortage.sku}</small>{#if shortage.pack_details}<small>Mỗi {shortage.pack_details.selling_unit} gồm {shortage.pack_details.quantity} {shortage.pack_details.base_unit} (quy cách hiện tại).</small>{/if}<p>Cần <strong>{shortage.required_quantity} {shortageUnit(shortage)}</strong> · Hiện có <strong>{shortage.available_quantity} {shortageUnit(shortage)}</strong></p></li>{/each}</ul>{/if}<small>Báo giá đã chấp nhận và giỏ hàng chưa thay đổi. Không tự giảm số lượng.</small></section>{/snippet}
{#snippet requestReadFailure()}<div class="panel stack"><strong>Chưa tải được yêu cầu doanh nghiệp</strong><p class="warning" role="alert">{readError}</p><Button variant="secondary" onclick={()=>void load(page,id,active?.id??'')}>Thử lại</Button></div>{/snippet}
{#snippet quoteFacts(quote:svc.Quote)}{#each quote.lines as l}<div class="between"><span>{businessLineLabel(l)}</span><strong>{formatPrice(l.quoted_unit_price_vnd*l.quantity)}</strong></div>{/each}<hr/><div class="between"><strong>Tổng báo giá</strong><strong>{formatPrice(quote.total_vnd)}</strong></div><small>Hiệu lực đến {quote.valid_until?new Date(quote.valid_until).toLocaleString('vi-VN'):'không đặt thời hạn'}. Quy cách, giá và tồn kho sẽ được xác nhận lại ở bước thanh toán.</small>{/snippet}
<section class={["ab public-business",{ "business-intake-page":page==='new', "business-sent-page":page==='sent'}]}><div class="stack business-shell">
 <a class="link business-back" href={page==='list'?'#/account':page==='new'?(productStarted&&directProduct?prestartLink(true):isIntake&&(!source||purpose)?intakeLink():purpose?prestartLink():originHref):'#/business'}>{page==='list'?'Tài khoản của tôi':page==='new'?(productStarted&&directProduct?'Quay lại nguồn':isIntake&&(!source||purpose)?'Quay lại lựa chọn':purpose?'Quay lại nguồn':originText):'Quay lại yêu cầu'}</a>
 {#if err}<p class="warning" role="alert">{err}</p>{/if}
 {#if !ready}<p aria-busy="true">Đang tải yêu cầu doanh nghiệp…</p>
 {:else if membershipError}<div class="panel stack"><h1>Chưa tải được doanh nghiệp</h1><p class="warning" role="alert">{membershipError}</p><Button variant="secondary" onclick={loadMembership}>Thử lại</Button></div>
 {:else if page==='list'||page==='new'}
  <header class="stack sm business-heading"><h1>{heading}</h1><p class="muted">{page==='list'?'Theo dõi yêu cầu, phương án và báo giá của doanh nghiệp.':purpose||productStarted?(isIntake?intakeSubtitle:'Chọn cách GRIP hỗ trợ bạn.'):source==='product'?'Kiểm tra ngữ cảnh trước khi gửi yêu cầu.':source==='guide'?'Bắt đầu từ hướng dẫn bạn vừa xem.':isIntake?intakeSubtitle:'Chọn cách GRIP hỗ trợ bạn.'}</p></header>
  {#if businesses.filter(b=>b.status==='active').length>1}<label>Doanh nghiệp đang hoạt động<select value={active?.id??''} disabled={busy} onchange={e=>choose(e.currentTarget.value)}><option value="">Chọn doanh nghiệp</option>{#each businesses.filter(b=>b.status==='active') as b}<option value={b.id}>{b.name}</option>{/each}</select></label>
  {:else if active&&page==='list'}<div class="panel business-context"><small>Doanh nghiệp đang hoạt động</small><h3>{active.name}</h3></div>{/if}
  {#if !active}<div class="panel stack"><p>Chọn doanh nghiệp đang hoạt động để gửi hoặc theo dõi yêu cầu.</p><a href="#/account/membership" class="link">Quản lý doanh nghiệp</a></div>
  {:else if page==='list'}<div class="between"><h2>Yêu cầu của doanh nghiệp</h2><a class="cta" href="#/business/new">Tạo yêu cầu</a></div>{#if readError}{@render requestReadFailure()}{:else}{#each requestRows as r}<article class="panel between"><div class="stack sm"><h3>{r.summary}</h3><span class="pill">{svc.displayStatus(r.status)}</span>{#if r.recency}<small><time datetime={r.recency.dateTime}>{r.recency.label}</time></small>{/if}</div><a class="cta secondary" href={'#/business/request/'+r.id}>Mở yêu cầu</a></article>{:else}<p class="panel">Chưa có yêu cầu tư vấn.</p>{/each}{/if}
  {:else if sourcePending}<p aria-busy="true">Đang xác nhận ngữ cảnh…</p>
 {:else if prestart}<div class="wide business-entry"><article class="panel business-context stack"><small>{contextProduct?'NGUỒN: TRANG SẢN PHẨM':'NGUỒN: HƯỚNG DẪN MUA SẮM'}</small><h2>{contextProduct?'Sản phẩm đang xem':'Nguồn hỗ trợ'}</h2><strong>{contextProduct?.name??contextGuide?.title}</strong><p class="muted">{contextProduct?.description??contextGuide?.summary}</p>{#if contextProduct&&productVariant}<small>{productVariant.label} · {productVariant.sku}</small>{#if verifiedSelection}<p>{businessLineLabel({name:'',label:productVariant.label,quantity:sourceQuantity,pack:productVariant.pack,pack_details:productVariant.pack_details})}</p>{/if}{:else if contextGuide}<small>Chưa chọn một sản phẩm cụ thể.</small>{/if}<p>Ngữ cảnh được giữ khi bắt đầu yêu cầu.</p></article><aside class="panel stack"><h2>Chưa tạo yêu cầu</h2><p class="muted">Không hiển thị yêu cầu hoặc báo giá đã có.</p><a class="cta" href={startLink()}>Bắt đầu yêu cầu</a><small>Trạng thái thuộc về Business Solutions.</small></aside></div>
 {:else if type!=='planning'&&type!=='order'}<div class="wide business-intake business-purpose"><div class="stack"><div class="panel business-context stack sm"><h3>{contextProduct||contextGuide?'Ngữ cảnh được giữ từ nơi bạn bắt đầu.':'Bắt đầu với nhu cầu của bạn'}</h3><p class="muted">Bạn vẫn có thể bổ sung nhu cầu cụ thể ở bước tiếp theo.</p>{#if source==='product'&&contextProduct}<strong>{contextProduct.name}</strong><p>{contextProduct.description}</p>{:else if source==='guide'&&contextGuide}<strong>{contextGuide.title}</strong><p>{contextGuide.summary}</p>{/if}</div><div class="two business-options">{#each [['planning','Lên phương án','Tư vấn sản phẩm và không gian phù hợp.'],['order','Hỗ trợ đặt hàng','Bạn đã biết tương đối mình cần mua gì.']] as opt}<div class="panel stack"><h2>{opt[1]}</h2><p class="muted">{opt[2]}</p><a class="cta" href={intakeLink(opt[0])} aria-label={'Chọn '+opt[1]}><span class="choice-full">Chọn cách này</span><span class="choice-short">Chọn</span></a></div>{/each}</div></div><aside class="panel business-info stack"><h2>Một quy trình chung</h2><p class="muted purpose-info-full">Hai nhu cầu cùng đi vào Business Solutions, nơi GRIP giữ yêu cầu, phương án và báo giá.</p><p class="muted purpose-info-short">Mô tả nhu cầu để GRIP chuẩn bị phương án phù hợp.</p><small>Yêu cầu tư vấn không phải đơn đặt hàng.</small></aside></div>
  {:else}<div class="wide business-intake business-form-grid"><form class="panel stack business-form" onsubmit={submit}><header class="stack sm"><h2>Thông tin ban đầu</h2><p class="muted">Chỉ cần những thông tin đủ để GRIP bắt đầu.</p></header><Input label="Nhu cầu chính" required minlength={2} maxlength={200} disabled={busy} bind:value={title}/><div class="two business-field-grid"><Input label={type==='planning'?'Không gian / mục đích sử dụng':'Sản phẩm quan tâm'} maxlength={200} disabled={busy} bind:value={usage}/><Input label="Số lượng / quy mô" maxlength={120} disabled={busy} bind:value={qty}/><Input label="Ngân sách dự kiến" maxlength={300} disabled={busy} bind:value={budget}/><label class="intake-textarea">Yêu cầu chi tiết<textarea required minlength={2} maxlength={4000} disabled={busy} bind:value={requirements}></textarea></label><div class="intake-contact"><Input label="Liên hệ ưu tiên" maxlength={200} disabled={busy} bind:value={contact}/></div></div><Button class="intake-submit" type="submit" disabled={busy}>Gửi yêu cầu</Button></form><aside class="stack"><div class="panel business-info stack"><h2>Ngữ cảnh &amp; quyền sở hữu</h2><p class="muted">Business Solutions sẽ giữ yêu cầu và liên kết phương án/báo giá. Catalog vẫn giữ sản phẩm và khả năng bán.</p><strong>{active.name}</strong><small>Loại yêu cầu: {formType}</small></div>{#if source==='product'}<div class="panel business-context stack sm"><small>NGUỒN: TRANG SẢN PHẨM</small><h2>Sản phẩm đang xem</h2>{#if contextProduct}<strong>{contextProduct.name}</strong><p class="muted">{contextProduct.description}</p>{#if productVariant}<small>{productVariant.label} · {productVariant.sku}</small>{/if}{:else}<p>Thông tin sản phẩm từ yêu cầu chưa được xác minh.</p>{/if}{#if qty}<p>Số lượng: {qty}</p>{/if}</div>{:else if source==='guide'}<div class="panel business-context stack sm"><small>NGUỒN: HƯỚNG DẪN MUA SẮM</small><h2>Nguồn hỗ trợ</h2>{#if contextGuide}<strong>{contextGuide.title}</strong><p class="muted">{contextGuide.summary}</p>{/if}<p>Chưa chọn một sản phẩm cụ thể.</p></div>{/if}</aside></div>{/if}
 {:else if readError}{@render requestReadFailure()}
 {:else if page==='sent'&&detail}<div class="panel stack business-sent"><small>BUSINESS SOLUTIONS</small><h1>Đã tiếp nhận yêu cầu</h1><p>{businessName} · {detail.request.summary}</p><small class="request-reference">Mã yêu cầu: <code>{detail.request.id}</code></small><p class="muted">Business Solutions sẽ cập nhật phương án trong yêu cầu này.</p><a class="cta" href={'#/business/request/'+detail.request.id}>Xem chi tiết</a></div>
 {:else if detail}<header class="stack sm business-heading"><h1>{action==='revision'?revisionPresentation.heading:detail.request.status==='declined'?'Báo giá đã từ chối':detail.request.status==='revision_requested'?'Yêu cầu điều chỉnh đã gửi':detail.request.summary}</h1><p class="muted">{svc.displayStatus(detail.request.status)} · {businessName}</p></header><div class="panel between business-context"><div><small>NGỮ CẢNH MUA HÀNG</small><h3>Mua cho: {businessName}</h3></div><small>{detail.request.request_type==='planning_help'?'Tư vấn không gian':'Hỗ trợ đơn hàng'}</small></div><div class="wide business-detail"><div class="panel stack business-detail-content"><div class="stack sm"><h2>Nội dung yêu cầu</h2>{#if detail.request.status==='declined'}<p class="notice">Báo giá đã từ chối. Bạn có thể xem lại yêu cầu và phương án tham khảo.</p>{:else if detail.request.status==='revision_requested'}<p class="notice">Yêu cầu điều chỉnh đã gửi. GRIP sẽ xem xét thay đổi và chuẩn bị phiên bản mới.</p>{/if}<p style="white-space:pre-line">{detail.request.requirements}</p>{#if detail.request.budget_note}<small>{detail.request.budget_note}</small>{/if}{#if detail.request.preferred_contact}<small>{detail.request.preferred_contact}</small>{/if}</div>
 {#if consultationRows.length}<section class="stack sm history-block"><h2>Trao đổi tư vấn</h2>{#each consultationRows as c}<div>{#if c.planned}<p><strong>Lịch tư vấn:</strong> <time datetime={c.planned.dateTime}>{c.planned.label}</time></p>{/if}<p>{c.outcome}</p><small>{svc.displayChannel(c.channel)} · Ghi nhận {new Date(c.created_at).toLocaleDateString('vi-VN')}</small></div>{/each}</section>{/if}
 {#if detail.proposals.length}<section class="stack sm history-block"><h2>Phương án đã chia sẻ</h2>{#each sharedProposals as prop}<article class="line-item stack sm"><div class="between"><h3>Phiên bản {prop.version}</h3><span class="pill">{svc.displayStatus(prop.status)}</span></div><p>{prop.summary}</p>{#each prop.lines as l,lineIndex}<div class="proposal-product-row"><div class="proposal-item-copy"><small>{businessLineLabel(l)}</small>{#if l.referencePrice}<small>Giá tham khảo: {formatPrice(l.referencePrice.unitVnd)} / đơn vị bán · {formatPrice(l.referencePrice.lineVnd)}</small>{:else}<small>Chưa có giá tham khảo được ghi nhận.</small>{/if}</div>{#if l.product_id}<button type="button" class="proposal-product-link" aria-label={'Xem sản phẩm hiện tại: '+l.name} aria-busy={proposalNavigation?.key===prop.id+':'+lineIndex&&proposalNavigation?.status==='loading'} disabled={busy||proposalNavigation?.status==='loading'} onclick={()=>openProposalProduct(prop.id,lineIndex,l.product_id)}>{proposalNavigation?.key===prop.id+':'+lineIndex&&proposalNavigation?.status==='loading'?'Đang kiểm tra…':'Xem sản phẩm hiện tại'}</button>{#if proposalNavigation?.key===prop.id+':'+lineIndex&&proposalNavigation?.status==='unavailable'}<small class="proposal-product-feedback" role="status">Sản phẩm hiện không có trang công khai. Phương án đã chia sẻ không thay đổi.</small>{:else if proposalNavigation?.key===prop.id+':'+lineIndex&&proposalNavigation?.status==='error'}<small class="proposal-product-feedback" role="alert">Chưa tải được sản phẩm. Vui lòng thử lại.</small>{/if}{/if}</div>{/each}{#if prop.merchandiseReference!==null}<div class="between proposal-reference-total"><strong>Tổng tham khảo sản phẩm</strong><strong>{formatPrice(prop.merchandiseReference)}</strong></div><small>Giá sản phẩm khi chia sẻ, chưa gồm giao nhận hoặc ưu đãi phát sinh và không phải báo giá.</small>{/if}{#if prop.shared_at}<small>{new Date(prop.shared_at).toLocaleDateString('vi-VN')}</small>{/if}</article>{/each}{#if detail.request.status==='proposal_shared'}<Button variant="secondary" disabled={busy} onclick={openRevision}>Yêu cầu điều chỉnh phương án</Button>{/if}</section>{/if}
 {#if detail.revisions.length}<section class="stack sm history-block"><h3>Lịch sử điều chỉnh</h3>{#each detail.revisions as r}<p>{r.note}</p>{/each}</section>{/if}
 </div><aside class="panel stack business-quote"><h2>{action==='revision'?revisionPresentation.feedback:revisionPresentation.quoteHeading}</h2>{#if quotation}<span class="pill">{svc.displayStatus(quotation.status)}</span>{#if quotationSource}<small class="request-reference">Mã báo giá: <code>{quotationSource.reference}</code></small>{#if quotationSource.proposalVersion!==null}<small>Phương án phiên bản {quotationSource.proposalVersion}</small>{/if}{/if}{#if action==='revision'||detail.request.status==='revision_requested'}<details class="quote-reference"><summary>{revisionPresentation.quoteSummary}</summary><div class="stack sm">{@render quoteFacts(quotation)}</div></details>{:else}{@render quoteFacts(quotation)}{/if}
 {#if quotation.status==='issued'&&action!=='revision'}<div class="quote-actions"><Button disabled={busy} onclick={()=>action='accept'}>Chấp nhận báo giá</Button><Button variant="secondary" disabled={busy} onclick={()=>action='decline'}>Từ chối báo giá</Button><Button variant="secondary" disabled={busy} onclick={openRevision}>Yêu cầu điều chỉnh</Button></div>
 {:else if detail.handoff&&!detail.handoff.order_id&&(!quotation.valid_until||Date.parse(quotation.valid_until)>Date.now())}{#if quotation.lines.some(l=>typeof l.pack!=='string')}<p class="muted">Báo giá cũ chưa ghi nhận quy cách bán. Giỏ hàng sẽ hiển thị quy cách hiện tại của đúng mã sản phẩm để bạn kiểm tra trước khi đặt.</p>{/if}{#if handoffProblem}{@render handoffProblemNotice(handoffProblem)}
 <Button disabled={busy} onclick={()=>checkout(false)}>{busy?'Đang kiểm tra…':'Kiểm tra lại và tiếp tục mua'}</Button><a class="link" href="#/business/new?type=order">Tạo yêu cầu mới nếu cần đổi số lượng</a>
 {:else}<Button disabled={busy} onclick={()=>checkout(false)}>{busy?'Đang kiểm tra…':'Tiếp tục mua từ báo giá'}</Button>{/if}
 {:else if detail.handoff?.order_id}<a href={'#/orders/'+detail.handoff.order_id} class="link">Xem đơn hàng</a>
 {:else if acceptedHandoffExpired(detail,Date.now())}{#if handoffProblem}{@render handoffProblemNotice(handoffProblem)}{/if}<p class="notice" role="status">Báo giá đã được chấp nhận nhưng đã hết thời hạn để tiếp tục mua. Bạn có thể tạo yêu cầu mới để nhận báo giá hiện tại.</p><a class="link" href="#/business/new?type=order">Tạo yêu cầu mới</a>{/if}
 {:else}<p class="muted">Chưa có báo giá được phát hành.</p>{/if} {#if action==='revision'}<form class="stack sm business-revision" onsubmit={e=>{e.preventDefault();void confirm()}}><h2>Yêu cầu điều chỉnh</h2><p class="muted">Mô tả nội dung cần thay đổi để GRIP chuẩn bị phiên bản mới.</p><label>Nội dung cần điều chỉnh<textarea required minlength={2} maxlength={2000} disabled={busy} bind:value={revision}></textarea></label><div class="row"><Button disabled={busy} type="submit">Gửi yêu cầu điều chỉnh</Button><Button variant="secondary" disabled={busy} onclick={()=>action=''}>Hủy</Button></div></form>{/if}</aside>
 <section class="panel stack business-progress"><h2>Tiến trình yêu cầu</h2><ol>{#each timeline as stage (stage.key)}<li class={{"progress-current":stage.current}} aria-current={stage.current?"step":undefined}>{stage.label}{#if stage.at}<small>{new Date(stage.at).toLocaleDateString('vi-VN')}</small>{/if}</li>{/each}</ol><p class="muted">Xem tiến độ và tiếp tục khi bạn sẵn sàng.</p></section></div><a class="link" href="#/business">Xem tất cả yêu cầu</a>

 {#if action&&action!=='revision'}<div class="panel stack"><h3>{action==='replace'?'Thay giỏ hàng hiện tại bằng sản phẩm trong báo giá?':action==='accept'?'Chấp nhận báo giá?':'Từ chối báo giá?'}</h3><p>Thao tác này không tự động tạo hoặc thanh toán đơn hàng.</p><div class="row"><Button disabled={busy} onclick={()=>action==='replace'?checkout(true):confirm()}>Xác nhận</Button><Button variant="secondary" disabled={busy&&action!=='replace'} onclick={cancelHandoffConfirmation}>Hủy</Button></div></div>{/if}
 {:else}<p>Không tìm thấy yêu cầu.</p>{/if}
</div></section>

<style>
.proposal-product-row{display:flex;align-items:center;flex-wrap:wrap;gap:0 12px;min-width:0;overflow-wrap:anywhere}
.proposal-item-copy{flex:1 1 16rem;min-width:0;display:grid;gap:3px}
.proposal-reference-total{flex-wrap:wrap;gap:4px 12px;font-size:14px;margin-top:4px}
.proposal-product-link{border:0;padding:0;color:var(--accent);background:transparent;font:inherit;font-size:13px;text-decoration:underline;cursor:pointer;min-height:44px;text-align:left}
.proposal-product-link:disabled{opacity:.6;cursor:default}.proposal-product-link:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.proposal-product-feedback{flex-basis:100%}
</style>
