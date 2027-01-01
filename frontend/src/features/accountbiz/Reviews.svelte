<script lang="ts">
 import {onMount,tick,untrack} from 'svelte';import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {LIVE,api,ApiError,messageOf} from './api';import {apiBase} from '../../lib/api-config';import {reviewAuthor,anonymousReviewPageRequest,anonymousReviewProductRequest,publicReviewProductProjection,type PublicReviewRequest,type ReviewProductProjection} from './public-review-session';import {canContinueReviewPage} from './review-page-continuation';import {resolvedReviewEligibility,reviewEligibilityForViewer,type ReviewEligibility} from './review-eligibility';import {recoveryAfterEligibility,canSubmitReview,type ReviewSubmissionRecovery} from './review-submit-recovery';import {viewer} from './session';import {products} from '../storefront/catalog';import {savedProjection} from './product-projection';import {orders as demoOrders} from '../commerce/cart';import {loadValue,saveValue} from './storage';
 import {reviewInput,type ReviewInputErrors,type ReviewInputField} from './review-input';
 let {url,publicOnly=false}:{url:URL;publicOnly?:boolean}=$props();let id=$derived(url.searchParams.get('product')??'moc');let currentProduct=$state<ReviewProductProjection|undefined>();let product=$derived(LIVE?currentProduct:products.find(p=>p.id===id));
 type Review={id:string;rating:number;title:string;body:string;published_at:string;verified_purchase:boolean;author_display:string};
 type Summary={count:number;average:number|null;reviews:Review[];next_offset?:number|null;revision?:string};
 let summary=$state<Summary>({count:0,average:null,reviews:[]}),rating=$state(0),title=$state(''),body=$state(''),err=$state(''),busy=$state(false),composing=$state(false),starting=$state(true);
 let reviewReloading=$state(false),reviewReloadNeeded=$state(false),reviewNotice=$state('');
 let eligibility=$state<ReviewEligibility>('unknown'),eligibilityOwner=$state<string>(),eligibilityError=$state(''),submitError=$state(''),submissionRecovery=$state<ReviewSubmissionRecovery>('idle');let eligibilityRequest=0;
 const formId=$props.id();let fieldErrors=$state<ReviewInputErrors>({});
 const clearFieldError=(field:ReviewInputField)=>{if(fieldErrors[field])fieldErrors[field]=undefined;};
 let author=$derived(reviewAuthor(publicOnly,$viewer));
 let currentEligibility=$derived(reviewEligibilityForViewer(eligibility,eligibilityOwner,author?.id));
 let lastViewerId=untrack(()=>author?.id);
 $effect(()=>{const viewerId=author?.id;if(viewerId!==lastViewerId){lastViewerId=viewerId;eligibilityRequest++;eligibilityOwner=undefined;eligibility='unknown';eligibilityError='';submitError='';fieldErrors={};submissionRecovery='idle';composing=false;rating=0;title='';body='';}});
 async function checkEligibility(){const person=author;if(publicOnly||!person||!product||currentEligibility==='checking')return;
  const request=++eligibilityRequest;eligibilityOwner=person.id;eligibility='checking';eligibilityError='';
  try{let result:{eligible:boolean;already_submitted:boolean};
   if(LIVE)result=await api('/engagement/products/'+encodeURIComponent(id)+'/eligibility');
   else{const submitted=loadValue<string[]>('grip:v1:demo-reviewed',[],(x):x is string[]=>Array.isArray(x)&&x.every(i=>typeof i==='string')).includes(id);result={already_submitted:submitted,eligible:$demoOrders.some(o=>o.status==='delivered'&&o.lines.some(l=>l.id===id))&&!submitted}}
   if(request===eligibilityRequest&&!publicOnly&&author?.id===person.id){eligibility=resolvedReviewEligibility(result);submissionRecovery=recoveryAfterEligibility(submissionRecovery,eligibility);if(submissionRecovery==='recorded'){composing=false;submitError=''}}
  }catch(e){if(request===eligibilityRequest&&!publicOnly&&author?.id===person.id){eligibility='unavailable';eligibilityError=messageOf(e)}}
 }
 async function anonymousRead<T>(request:PublicReviewRequest|undefined):Promise<T>{
  if(!request)throw new ApiError(400,'Không thể tải dữ liệu công khai.');
  const response=await fetch(apiBase+request.path,request.init);
  if(!response.ok)throw new ApiError(response.status,'Không thể tải dữ liệu công khai.');
  return response.json() as Promise<T>;
 }
 function readPublished(offset?:number):Promise<Summary>{
  if(publicOnly)return anonymousRead<Summary>(anonymousReviewPageRequest(id,offset));
  return api<Summary>('/engagement/products/'+encodeURIComponent(id)+'/reviews'+(offset===undefined?'':'?offset='+offset));
 }
 async function readReviewProduct():Promise<ReviewProductProjection|undefined>{
  if(!publicOnly)return (await savedProjection([id]))[0];
  return publicReviewProductProjection(id,await anonymousRead<unknown>(anonymousReviewProductRequest(id)));
 }
 async function hydrate(){starting=true;err='';reviewReloadNeeded=false;reviewNotice='';try{if(LIVE){const [reviews,found]=await Promise.all([readPublished(),readReviewProduct()]);currentProduct=found;if(publicOnly&&!found){err='Sản phẩm không còn khả dụng.';return}summary=reviews;if(!currentProduct){err='Sản phẩm không còn khả dụng.';return}}
  if(!publicOnly&&author)void checkEligibility();
 }catch(e){err=messageOf(e)}finally{starting=false}}
 onMount(()=>{void hydrate()});
 async function reloadPublishedReviews(){if(reviewReloading)return;reviewReloading=true;reviewReloadNeeded=false;reviewNotice='';err='';summary={count:0,average:null,reviews:[]};
  try{summary=await readPublished();reviewNotice='Đã tải lại đánh giá từ đầu để giữ danh sách hiện tại.';}
  catch(e){err=messageOf(e);reviewReloadNeeded=true}finally{reviewReloading=false}}
 async function more(){const offset=summary.next_offset;if(offset==null||busy||reviewReloading)return;busy=true;err='';reviewNotice='';try{const res=await readPublished(offset);
  if(!canContinueReviewPage(summary,res)){await reloadPublishedReviews();return}
  summary={...res,reviews:[...summary.reviews,...res.reviews.filter(r=>!summary.reviews.some(x=>x.id===r.id))]};}catch(e){err=messageOf(e)}finally{busy=false}}
 async function submit(e:SubmitEvent){e.preventDefault();if(publicOnly||busy||!author||!canSubmitReview(currentEligibility,submissionRecovery))return;const owner=author.id,request=eligibilityRequest;submitError='';
  const input=reviewInput(rating,title,body);if(!input.ok){fieldErrors=input.errors;const form=e.currentTarget as HTMLFormElement;await tick();
   if(form.isConnected&&request===eligibilityRequest&&!publicOnly&&author?.id===owner){const first=fieldErrors.rating?'rating':fieldErrors.title?'title':fieldErrors.body?'body':undefined;if(first)form.querySelector<HTMLElement>('[name="'+first+'"]')?.focus()}
   return;
  }
  fieldErrors={};submissionRecovery='idle';busy=true;try{
  if(LIVE)await api('/engagement/products/'+encodeURIComponent(id)+'/reviews','POST',input.fields);
  else{const current=loadValue<string[]>('grip:v1:demo-reviewed',[],(x):x is string[]=>Array.isArray(x));saveValue('grip:v1:demo-reviewed',[...new Set([...current,id])]);}
  if(request===eligibilityRequest&&!publicOnly&&author?.id===owner){eligibility='submitted';composing=false;}
 }catch(e){if(request===eligibilityRequest&&!publicOnly&&author?.id===owner){submitError=messageOf(e);submissionRecovery='checking';void checkEligibility()}}finally{busy=false}}
</script>
<section class="ab"><div class="stack narrow"><a href={'#/products/'+encodeURIComponent(product?.slug??id)} class="link">← Sản phẩm</a><h1>Đánh giá sản phẩm</h1>
 {#if product}<div class="row panel">{#if !publicOnly&&product.image}<img src={product.image} alt={product.name} width="72" height="72" style="object-fit:cover"/>{/if}<div><h3>{product.name}</h3><small>{product.description}</small></div></div>{/if}
 {#if starting}<p aria-busy="true">Đang tải đánh giá…</p>{:else}
 {#if reviewReloading}<p role="status">Đang tải lại đánh giá công khai…</p>
 {:else if reviewReloadNeeded}<p>Chưa thể tải lại danh sách đánh giá.</p><Button variant="secondary" disabled={busy} onclick={reloadPublishedReviews}>Thử lại</Button>
 {:else if summary.count}<h2>{summary.average?.toFixed(1)} / 5 · {summary.count} đánh giá</h2>
 <div class="published-review-list">
 {#each summary.reviews as r (r.id)}<article class="panel published-review-card">
  {#if Number.isInteger(r.rating)&&r.rating>=1&&r.rating<=5}
   <!-- Native full-review star glyphs from 1002:9856/9857. Keep the exact integer available to AT and as a tooltip. -->
   <span class="published-review-rating" role="img" aria-label={r.rating+' / 5 sao'} title={r.rating+' / 5 sao'}>
    <svg viewBox="48 322 73 16" aria-hidden="true" focusable="false">{#each [1,2,3,4,5] as n}
     <path fill="currentColor" data-filled={n<=r.rating} transform={'translate('+((n-1)*14.3994)+' 0)'} d={n<=r.rating?'M51.03 337.255L52.635 332.485L48.765 329.89H53.505L55.2 324.775L56.925 329.89H61.635L57.765 332.485L59.4 337.255L55.2 334.21L51.03 337.255Z':'M51.208 337.72L52.963 332.53L48.763 329.74H53.878L55.753 324.16L57.628 329.74H62.743L58.543 332.53L60.268 337.72L55.753 334.39L51.208 337.72ZM52.858 335.455L55.753 333.265L58.648 335.455L57.463 332.185L60.103 330.475H56.938L55.753 326.86L54.553 330.475H51.373L54.043 332.185L52.858 335.455Z'}/>
    {/each}</svg>
   </span>
  {:else}<span>{r.rating} / 5</span>{/if}
  <div class="published-review-copy">{#if r.title}<strong>{r.title}</strong>{/if}<p>{r.body}</p>
   <small class="published-review-meta">{r.verified_purchase?'Đã mua hàng · ':''}{r.author_display} · {new Date(r.published_at).toLocaleDateString('vi-VN')}</small>
  </div>
 </article>{/each}</div>{#if summary.next_offset!=null}<Button variant="secondary" disabled={busy} onclick={more}>Xem thêm đánh giá</Button>{/if}
 {:else if !err&&product}<section class="review-list-empty" aria-labelledby="review-list-empty-title"><h2 id="review-list-empty-title">Chưa có đánh giá đã được duyệt cho sản phẩm này.</h2><div class="review-list-empty-explainer"><p>Nội dung sẽ xuất hiện sau khi có đánh giá được duyệt.</p><small>Viết đánh giá chỉ dành cho người mua đủ điều kiện.</small></div></section>{/if}
 {#if reviewNotice}<p role="status">{reviewNotice}</p>{/if}
 {#if publicOnly}<p class="muted" role="status">Bạn vẫn có thể đọc đánh giá công khai. Hãy thử lại tải tài khoản ở trên trước khi kiểm tra quyền đánh giá.</p>
 {:else if !author}<a class="cta secondary" href={'#/account/sign-in?returnTo='+encodeURIComponent('/engagement/reviews?product='+encodeURIComponent(id))}>Đăng nhập để kiểm tra quyền đánh giá</a>
 {:else if currentEligibility==='unknown'}<p class="muted">Chưa xác nhận được quyền đánh giá.</p><Button variant="secondary" disabled={starting||busy} onclick={product?checkEligibility:hydrate}>Thử lại</Button>
 {:else if currentEligibility==='checking'}<p role="status">{submissionRecovery==='checking'?'Đang xác nhận kết quả gửi đánh giá…':'Đang kiểm tra quyền đánh giá…'}</p>
 {:else if currentEligibility==='unavailable'}<p class="warning" role="alert">{submissionRecovery==='checking'?'Chưa xác nhận được kết quả gửi đánh giá. Bản nháp vẫn được giữ.':'Chưa kiểm tra được quyền đánh giá.'} {eligibilityError}</p><Button variant="secondary" disabled={busy} onclick={checkEligibility}>{submissionRecovery==='checking'?'Kiểm tra lại kết quả':'Thử lại'}</Button>
 {:else if currentEligibility==='submitted'}<p class="notice" role="status">Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.</p>
 {:else if currentEligibility==='ineligible'}<p class="muted">Chỉ khách hàng có đơn mua sản phẩm đủ điều kiện mới có thể đánh giá.</p>
 {:else if submissionRecovery==='checking'}<p class="warning" role="alert">Chưa xác nhận được kết quả gửi đánh giá. Bản nháp vẫn được giữ.</p><Button variant="secondary" disabled={busy||!product} onclick={checkEligibility}>Kiểm tra lại kết quả</Button>
 {:else if !composing}<Button onclick={()=>{submitError='';fieldErrors={};composing=true}}>Viết đánh giá</Button>
 {:else}<form class="panel stack review-authoring" novalidate onsubmit={submit}><h2>Viết đánh giá</h2>
 <fieldset class={{'rating-invalid':!!fieldErrors.rating}} aria-describedby={fieldErrors.rating?formId+'-rating-error':undefined}><legend>Trải nghiệm của bạn</legend><div class="row review-rating-options">
 {#each [1,2,3,4,5] as n}<label class="review-rating-option">
  <input type="radio" name="rating" value={n} required bind:group={rating} aria-label={n+' sao'} aria-describedby={fieldErrors.rating?formId+'-rating-error':undefined} onchange={()=>clearFieldError('rating')}/>
  <!-- Native radio provides the value, focus and keyboard behavior. Outline star from Figma 1002:9846/9847. -->
  <span class="review-rating-star" aria-hidden="true"><svg viewBox="24 220 40 40" focusable="false"><path fill="currentColor" d="M40.136 249.152L42.944 240.848L36.224 236.384H44.408L47.408 227.456L50.408 236.384H58.592L51.872 240.848L54.632 249.152L47.408 243.824L40.136 249.152ZM42.776 245.528L47.408 242.024L52.04 245.528L50.144 240.296L54.368 237.56H49.304L47.408 231.776L45.488 237.56H40.4L44.672 240.296L42.776 245.528Z"/></svg></span>
 </label>{/each}</div>
 {#if fieldErrors.rating}<small class="warning" id={formId+'-rating-error'}>{fieldErrors.rating}</small>{/if}</fieldset>
 <Input label="Tiêu đề (không bắt buộc)" id={formId+'-title'} name="title" bind:value={title} error={fieldErrors.title} aria-describedby={formId+'-title-help'} oninput={()=>clearFieldError('title')}/>
 <small id={formId+'-title-help'}>Tối đa 140 ký tự.</small>
 <label for={formId+'-body'}>Nội dung đánh giá</label><textarea id={formId+'-body'} name="body" required bind:value={body} aria-invalid={fieldErrors.body?'true':undefined} aria-describedby={formId+'-body-help'+(fieldErrors.body?' '+formId+'-body-error':'')} oninput={()=>clearFieldError('body')}></textarea>
 <small id={formId+'-body-help'}>Tối đa 4.000 ký tự. Hãy tập trung vào trải nghiệm sử dụng sản phẩm, không đăng thông tin liên hệ cá nhân.</small>
 {#if fieldErrors.body}<small class="warning" id={formId+'-body-error'}>{fieldErrors.body}</small>{/if}
 {#if fieldErrors.rating||fieldErrors.title||fieldErrors.body}<p role="alert" class="warning">Kiểm tra các trường đánh giá được đánh dấu.</p>{/if}
 {#if submissionRecovery==='retry-ready'}<p role="status">Lần kiểm tra vừa rồi chưa ghi nhận đánh giá. Bản nháp vẫn ở đây; bạn có thể xem lại và gửi nếu muốn.</p>{/if}
 <div class="row"><Button type="submit" disabled={busy||!canSubmitReview(currentEligibility,submissionRecovery)}>{busy?'Đang gửi…':'Gửi đánh giá'}</Button><Button variant="ghost" onclick={()=>{submitError='';fieldErrors={};composing=false}}>Hủy</Button></div>{#if submitError}<p role="alert" class="warning">{submitError}</p>{/if}</form>{/if}{/if}
 {#if err}<p role="alert" class="warning">{err}</p>{/if}</div></section>

<style>
/* Full published-review cards 1002:9856/9857; short cards meet source
   rhythm, but arbitrary customer text can wrap and grow without clipping. */
.published-review-list{display:grid;gap:16px;min-width:0}
.ab .published-review-card{display:grid;grid-template-columns:73px minmax(0,1fr);gap:7px;align-items:start;min-height:112px;padding:16px 24px;border-radius:8px;overflow-wrap:anywhere}
.published-review-rating{display:block;width:73px;height:16px;color:var(--accent)}
.published-review-rating svg{display:block;width:100%;height:100%}
.published-review-copy{display:grid;gap:4px;min-width:0;align-content:start}
.published-review-copy strong{font:600 14px/20px var(--font)}
.ab .published-review-copy p{font:400 13px/20px var(--font);white-space:pre-wrap}
.ab .published-review-meta{font:400 12px/18px var(--font);margin-top:2px}
@media(max-width:599px){.ab .published-review-card{min-height:126px}}
/* Source 1002:9846/9847: 40px outlined star choices, 4px gap; keep real radios
   operable, no default selection, no change to validation/submission guards. */
.ab .review-rating-options{gap:4px;flex-wrap:wrap}
.ab .review-rating-option{position:relative;display:block;width:40px;height:40px;flex:0 0 40px;cursor:pointer}
.review-rating-option input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer;z-index:1}
.review-rating-star{display:block;width:100%;height:100%;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--accent)}
.review-rating-star svg{position:absolute;inset:0;width:100%;height:100%}
.review-rating-option input:checked+.review-rating-star{border:2px solid var(--accent);background:var(--subtle)}
.review-rating-option input:focus-visible+.review-rating-star{outline:2px solid var(--ink);outline-offset:2px}
.rating-invalid .review-rating-star{border-color:var(--danger)}
.ab .review-authoring :global(input[name="title"]){height:48px}
.ab .review-authoring textarea{min-height:112px}
.ab .review-authoring :global(button[type="submit"]){min-height:44px;min-width:176px}
@media(max-width:599px){
 .ab .review-authoring{padding-inline:0}
 .ab .review-authoring textarea{min-height:132px}
 .ab .review-authoring :global(button[type="submit"]){min-width:160px}
}
@media(forced-colors:active){
 .review-rating-star{border-color:ButtonText;color:ButtonText}
 .review-rating-option input:checked+.review-rating-star{border-color:Highlight;color:Highlight}
 .review-rating-option input:focus-visible+.review-rating-star{outline-color:Highlight}
}
.review-list-empty{box-sizing:border-box;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:24px;overflow-wrap:anywhere}
.ab .review-list-empty h2{font:600 20px/28px var(--font);margin:0}
.review-list-empty-explainer{margin-top:16px;padding:20px;background:var(--subtle);border-radius:8px;min-height:92px}
.ab .review-list-empty-explainer p{font:500 13px/20px var(--font);margin:0 0 8px}
.review-list-empty-explainer small{font:400 13px/19px var(--font);color:var(--muted)}
@media(max-width:599px){.review-list-empty{padding:20px 16px}.review-list-empty-explainer{background:none;min-height:0;padding:0}}
</style>