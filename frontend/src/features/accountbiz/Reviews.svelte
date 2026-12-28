<script lang="ts">
 import {onMount} from 'svelte';import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {LIVE,api,messageOf} from './api';import {viewer} from './session';import {products} from '../storefront/catalog';import {savedProjection,type SavedProduct} from './product-projection';import {orders as demoOrders} from '../commerce/cart';import {loadValue,saveValue} from './storage';
 let {url}:{url:URL}=$props();let id=$derived(url.searchParams.get('product')??'moc');let currentProduct=$state<SavedProduct|undefined>();let product=$derived(LIVE?currentProduct:products.find(p=>p.id===id));
 type Review={id:string;rating:number;title:string;body:string;published_at:string;verified_purchase:boolean;author_display:string};
 type Summary={count:number;average:number|null;reviews:Review[];next_offset?:number|null};
 let summary=$state<Summary>({count:0,average:null,reviews:[]}),eligible=$state(false),rating=$state(0),title=$state(''),body=$state(''),err=$state(''),busy=$state(false),sent=$state(false),composing=$state(false),starting=$state(true);
 async function hydrate(){try{if(LIVE){const [reviews,found]=await Promise.all([api<Summary>('/engagement/products/'+encodeURIComponent(id)+'/reviews'),savedProjection([id])]);summary=reviews;currentProduct=found[0];if(!currentProduct){err='Sản phẩm không còn khả dụng.';return}if($viewer){const result=await api<{eligible:boolean;already_submitted:boolean}>('/engagement/products/'+encodeURIComponent(id)+'/eligibility');eligible=result.eligible;sent=result.already_submitted}}
 else {const submitted=loadValue<string[]>('grip:v1:demo-reviewed',[],(x):x is string[]=>Array.isArray(x)&&x.every(i=>typeof i==='string'));sent=submitted.includes(id);eligible=!!$viewer&&$demoOrders.some(o=>o.status==='delivered'&&o.lines.some(l=>l.id===id))&&!sent;}}
 catch(e){err=messageOf(e)}finally{starting=false}}
 onMount(()=>{void hydrate()});
 async function more(){const offset=summary.next_offset;if(offset==null||busy)return;busy=true;err='';try{const res=await api<Summary>('/engagement/products/'+encodeURIComponent(id)+'/reviews?offset='+offset);summary={...res,reviews:[...summary.reviews,...res.reviews.filter(r=>!summary.reviews.some(x=>x.id===r.id))]};}catch(e){err=messageOf(e)}finally{busy=false}}
 async function submit(e:SubmitEvent){e.preventDefault();if(busy||!$viewer||!eligible)return;err='';if(rating<1||rating>5||!body.trim()){err='Chọn từ 1 đến 5 sao và nhập nhận xét.';return}busy=true;try{
  if(LIVE)await api('/engagement/products/'+encodeURIComponent(id)+'/reviews','POST',{rating,title:title.trim(),body:body.trim()});
  else{const current=loadValue<string[]>('grip:v1:demo-reviewed',[],(x):x is string[]=>Array.isArray(x));saveValue('grip:v1:demo-reviewed',[...new Set([...current,id])]);}
  sent=true;eligible=false;composing=false;
 }catch(e){err=messageOf(e)}finally{busy=false}}
</script>
<section class="ab"><div class="stack narrow"><a href={'#/products/'+encodeURIComponent(product?.slug??id)} class="link">← Sản phẩm</a><h1>Đánh giá sản phẩm</h1>
 {#if product}<div class="row panel">{#if product.image}<img src={product.image} alt={product.name} width="72" height="72" style="object-fit:cover"/>{/if}<div><h3>{product.name}</h3><small>{product.description}</small></div></div>{/if}
 {#if starting}<p aria-busy="true">Đang tải đánh giá…</p>{:else}
 {#if summary.count}<h2>{summary.average?.toFixed(1)} / 5 · {summary.count} đánh giá</h2>
 {#each summary.reviews as r}<article class="panel stack sm"><strong>{r.rating} / 5 · {r.title}</strong><small>{r.author_display} · {new Date(r.published_at).toLocaleDateString('vi-VN')} {r.verified_purchase?'· Đã mua hàng':''}</small><p>{r.body}</p></article>{/each}{#if summary.next_offset!=null}<Button variant="secondary" disabled={busy} onclick={more}>Xem thêm đánh giá</Button>{/if}
 {:else if !err&&product}<section class="review-list-empty" aria-labelledby="review-list-empty-title"><h2 id="review-list-empty-title">Chưa có đánh giá đã được duyệt cho sản phẩm này.</h2><div class="review-list-empty-explainer"><p>Nội dung sẽ xuất hiện sau khi có đánh giá được duyệt.</p><small>Viết đánh giá chỉ dành cho người mua đủ điều kiện.</small></div></section>{/if}
 {#if sent}<p class="notice" role="status">Bạn đã gửi đánh giá. Chỉ nhận xét được duyệt mới hiển thị công khai.</p>
 {:else if !$viewer}<a class="cta secondary" href={'#/account/sign-in?returnTo='+encodeURIComponent('/engagement/reviews?product='+encodeURIComponent(id))}>Đăng nhập để kiểm tra quyền đánh giá</a>
 {:else if !eligible}<p class="muted">Chỉ khách hàng có đơn mua sản phẩm đủ điều kiện mới có thể đánh giá.</p>
 {:else if !composing}<Button onclick={()=>composing=true}>Viết đánh giá</Button>
 {:else}<form class="panel stack" onsubmit={submit}><h2>Viết đánh giá</h2><fieldset><legend>Trải nghiệm của bạn</legend><div class="row">{#each [1,2,3,4,5] as n}<label><input type="radio" name="rating" value={n} bind:group={rating}/> {n} sao</label>{/each}</div></fieldset>
 <Input label="Tiêu đề (không bắt buộc)" bind:value={title} maxlength={140}/><label>Nội dung đánh giá<textarea required maxlength={4000} bind:value={body}></textarea></label><small>Hãy tập trung vào trải nghiệm sử dụng sản phẩm, không đăng thông tin liên hệ cá nhân.</small>
 <div class="row"><Button type="submit" disabled={busy}>{busy?'Đang gửi…':'Gửi đánh giá'}</Button><Button variant="ghost" onclick={()=>composing=false}>Hủy</Button></div></form>{/if}{/if}
 {#if err}<p role="alert" class="warning">{err}</p>{/if}</div></section>

<style>
.review-list-empty{box-sizing:border-box;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:24px;overflow-wrap:anywhere}
.ab .review-list-empty h2{font:600 20px/28px var(--font);margin:0}
.review-list-empty-explainer{margin-top:16px;padding:20px;background:var(--subtle);border-radius:8px;min-height:92px}
.ab .review-list-empty-explainer p{font:500 13px/20px var(--font);margin:0 0 8px}
.review-list-empty-explainer small{font:400 13px/19px var(--font);color:var(--muted)}
@media(max-width:599px){.review-list-empty{padding:20px 16px}.review-list-empty-explainer{background:none;min-height:0;padding:0}}
</style>