<script lang="ts">
 import {onMount} from 'svelte'; import Button from '../../lib/foundation/Button.svelte';import Input from '../../lib/foundation/Input.svelte';
 import {addSavedToCart} from './saved-cart';import {api,messageOf} from './api';import {viewer} from './session';import {refreshSaved} from './saved';
 import {savedProjection,type SavedProduct} from './product-projection';import {formatPrice} from '../storefront/catalog';
 import {configurationWithoutPack,packName,packCompositionLabel} from '../commerce/purchase-labels';
 type Selection={product_id:string;variant_id:string};type List={id:string;name:string;is_default:boolean;share_ref:string|null;items:string[];selections:Selection[]};
 let {url}:{url:URL}=$props();let selectedId=$derived(url.searchParams.get('list')??'default'),share=$derived(url.searchParams.get('share'));
 let lists=$state<List[]>([]),remote=$state<{name:string;selections:Selection[]}|null>(null),linked=$derived(lists.find(l=>l.id===selectedId));
 let selections=$derived(share?remote?.selections??[]:linked?.selections??[]),visible=$derived(selections.map(i=>{const p=inventory.find(p=>p.id===i.product_id),selected=p?.variants.find(v=>v.id===i.variant_id);return {...i,p,selected,choice:configurationWithoutPack(selected?.label,selected?.pack),pack:packName(selected?.pack),composition:packCompositionLabel(selected?.pack,selected?.pack_details)}}));
 let inventory=$state<SavedProduct[]>([]),started=$state(false),busy=$state(false),loading=$state(true),error=$state(''),mode=$state(''),title=$state(''),note=$state(''),seq=0;
 const base='/engagement/lists', itemPath=(l:string,p:string,v:string)=>base+'/'+encodeURIComponent(l)+'/items/'+encodeURIComponent(p)+(v?'?variant_id='+encodeURIComponent(v):'');
 async function load(token:string|null){const v=++seq;loading=true;error='';remote=null;try{
  const result=token?await api<{name:string;selections:Selection[]}>('/engagement/shared/'+encodeURIComponent(token)):await api<List[]>(base);
  if(v!==seq)return;if(Array.isArray(result)){lists=result;await refreshSaved()}else remote=result;
  const items=Array.isArray(result)?result.flatMap(l=>l.items):result.selections.map(i=>i.product_id);const found=await savedProjection(items);if(v===seq)inventory=found;
 }catch(e){if(v===seq)error=token?'Không tìm thấy danh sách được chia sẻ. Liên kết có thể đã thu hồi.':messageOf(e)}finally{if(v===seq)loading=false}}
 onMount(()=>{started=true});
 $effect(()=>{if(started)void load(share)});
 async function mutate(fn:()=>Promise<unknown>,msg='Đã lưu thay đổi.'){if(busy)return;busy=true;error='';try{await fn();await load(share);mode='';note=msg}catch(e){error=messageOf(e)}finally{busy=false}}
 async function add(p:SavedProduct,v:string){if(busy)return;busy=true;error='';note='';try{await addSavedToCart(p.slug,p.id,v);note='Đã thêm lựa chọn vào giỏ hàng.'}catch(e){error=e instanceof Error?e.message:messageOf(e)}finally{busy=false}}
 async function submitName(e:SubmitEvent){e.preventDefault();if(!title.trim())return;const name=title.trim();await mutate(async()=>{
  if(mode==='create'){const created=await api<{id:string}>(base,'POST',{name});location.hash='/saved?list='+created.id}
  else if(mode==='copy'&&share){const created=await api<{id:string}>('/engagement/shared/'+encodeURIComponent(share)+'/copy','POST',{name});location.hash='/saved?list='+created.id}
  else if(linked){await api(base+'/'+encodeURIComponent(linked.id),'PATCH',{name})}})}
</script>
<section class="ab"><div class="stack">
 <div class="between"><div class="stack sm"><h1>{share?'Danh sách được chia sẻ':'Đã lưu'}</h1><p class="muted">{share?'Người nhận chỉ xem được các sản phẩm trong danh sách.':'Giá và tình trạng sản phẩm được cập nhật theo danh mục hiện tại.'}</p></div>
 {#if !share}<Button disabled={busy||loading} onclick={()=>{mode='create';title=''}}>Tạo danh sách</Button>{/if}</div>
 {#if loading}<p aria-busy="true">Đang tải danh sách…</p>{/if}{#if error}<p class="warning" role="alert">{error}</p>{/if}
 <div class="account-grid">{#if !share}<nav class="nav" aria-label="Danh sách"><strong style="padding:8px 24px">Danh sách của tôi</strong>{#each lists as l}<a href={'#/saved?list='+l.id} class={{active:l.id===selectedId}}>{l.name} · {l.selections.length}</a>{/each}</nav>{/if}
 <div class="panel stack">
 {#if linked||remote}<div class="between"><div><h2>{share?remote?.name:linked?.name}</h2><small>{selections.length} lựa chọn</small></div>
 {#if linked&&!share}<div class="row"><button class="link" disabled={busy||loading} onclick={()=>mode='share'}>Chia sẻ</button>{#if !linked.is_default}<button class="link" disabled={busy||loading} onclick={()=>{mode='rename';title=linked?.name??''}}>Đổi tên</button><button class="link" disabled={busy||loading} onclick={()=>mode='delete'}>Xóa danh sách</button>{/if}</div>
 {:else if remote&&$viewer}<Button variant="secondary" onclick={()=>{mode='copy';title=(remote?.name??'Danh sách')+' (bản sao)'}}>Sao chép danh sách</Button>{:else if remote}<a href={'#/account/sign-in?returnTo='+encodeURIComponent('/saved?share='+share)} class="cta secondary">Đăng nhập để sao chép danh sách</a>{/if}</div><hr/>{/if}
 {#if ['copy','create','rename'].includes(mode)}<form class="panel subtle stack" onsubmit={submitName}><Input label="Tên danh sách" required maxlength={80} bind:value={title}/><div class="row"><Button type="submit" disabled={busy}>Lưu</Button><Button variant="secondary" onclick={()=>mode=''}>Hủy</Button></div></form>
 {:else if mode==='delete'&&linked&&!linked.is_default}<section class="panel subtle stack"><h3>Xóa danh sách “{linked.name}”?</h3><div class="row"><Button disabled={busy} onclick={()=>mutate(async()=>{await api(base+'/'+linked!.id,'DELETE');location.hash='/saved'},'Đã xóa danh sách.')}>Xóa danh sách</Button><Button variant="secondary" onclick={()=>mode=''}>Hủy</Button></div></section>
 {:else if mode==='share'&&linked}<div class="panel subtle stack"><h3>Cài đặt chia sẻ</h3><p>{linked.share_ref?'Đang cho phép xem bằng liên kết.':'Danh sách riêng tư. Chưa ai xem được bằng liên kết.'}</p>
 {#if linked.share_ref}<a class="link" href={'#/saved?share='+linked.share_ref}>Mở liên kết chỉ đọc</a><Button variant="secondary" disabled={busy} onclick={()=>mutate(()=>api(base+'/'+linked!.id+'/share','PUT',{enabled:false}),'Đã thu hồi liên kết.')}>Thu hồi liên kết</Button>
 {:else}<Button disabled={busy} onclick={()=>mutate(()=>api(base+'/'+linked!.id+'/share','PUT',{enabled:true}),'Đã bật chia sẻ. Mở cài đặt chia sẻ để lấy liên kết.')}>Bật chia sẻ chỉ đọc</Button>{/if}<Button variant="ghost" onclick={()=>mode=''}>Đóng</Button></div>{/if}
 {#if !selections.length&&!loading&&!error}<p>Danh sách trống. <a class="link" href="#/catalog">Khám phá danh mục</a></p>{/if}
 <div class="cards">{#each visible as {product_id,variant_id,p,selected,choice,pack,composition} (product_id+'|'+variant_id)}<article class="stack sm">
 {#if p}{#if p.image}<img class="item-picture" src={p.image} alt={p.name}/>{/if}<h3>{p.name}</h3><p>{p.description}</p><strong>{formatPrice(selected?.price_vnd??p.price)}</strong>{#if variant_id}{#if selected}
 
 {#if choice}<small>Biến thể: {choice}</small>{/if}{#if pack}<small>Quy cách: {pack+(composition?' · '+composition:'')}</small>{/if}
 {:else}<small>Biến thể: Không còn khả dụng</small>{/if}{/if}<a class="link" href={'#/products/'+encodeURIComponent(p.slug)}>Xem chi tiết và lựa chọn</a>{#if (variant_id||p.variants.length===1)&&p.variants.some(v=>v.id===(variant_id||p.defaultVariantId)&&v.available!==false)}<Button disabled={busy} onclick={()=>add(p,variant_id)}>Thêm vào giỏ hàng</Button>{/if}
 {:else}<h3>Sản phẩm không còn khả dụng</h3><small>Không thể mua sản phẩm này từ danh mục hiện tại.</small>{/if}
 {#if !share&&linked}<button class="link" disabled={busy} onclick={()=>mutate(()=>api(itemPath(linked!.id,product_id,variant_id),'DELETE'),'Đã xóa lựa chọn khỏi danh sách.')}>Xóa khỏi danh sách</button>
 {#if lists.length>1}<label>Thêm vào danh sách khác<select disabled={busy} onchange={e=>{const dest=e.currentTarget.value;e.currentTarget.value='';if(dest)void mutate(()=>api(itemPath(dest,product_id,variant_id),'PUT'),'Đã thêm vào danh sách.')}}><option value="">Chọn danh sách</option>{#each lists.filter(l=>l.id!==linked?.id) as l}<option value={l.id}>{l.name}</option>{/each}</select></label>{/if}{/if}
 </article>{/each}</div>
 </div></div><small aria-live="polite">{note}</small></div></section>
