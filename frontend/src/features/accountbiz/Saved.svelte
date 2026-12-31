<script lang="ts">
 import { onMount } from 'svelte'; import Button from '../../lib/foundation/Button.svelte'; import Input from '../../lib/foundation/Input.svelte';
 import { products, formatPrice, type CatalogProduct } from '../storefront/catalog';
 import {savedPdpHref} from '../storefront/saved-pdp-selection'; 
 import {addSavedToCart} from './saved-cart';import {demoSelections,removeDemoSelection} from './cart-save';import { savedIds, refreshSaved, toggleSaved } from './saved'; import { LIVE, messageOf } from './api'; import { loadValue,saveValue,isRecord } from './storage';
 let {url}:{url:URL}=$props();
 type List={id:string;name:string;items:string[];share:string|null};
 const valid=(x:unknown):x is List[]=>Array.isArray(x)&&x.length<=100&&x.every(y=>isRecord(y)&&typeof y.id==='string'&&typeof y.name==='string'&&Array.isArray(y.items)&&y.items.every(v=>typeof v==='string')&&(y.share===null||typeof y.share==='string'));
 const key='grip:v1:demo-named-lists';
 let lists=$state<List[]>(LIVE?[]:loadValue(key,[{id:'living',name:'Phòng khách',items:['moc'],share:null},{id:'desk',name:'Góc làm việc',items:[],share:null}],valid));
 let selectedId=$derived(url.searchParams.get('list')??'default'),shareId=$derived(url.searchParams.get('share'));
 let selected=$derived(shareId?lists.find(x=>x.share===shareId):lists.find(x=>x.id===selectedId));
 let ids=$derived(selected?.items??(!shareId&&selectedId==='default'?$savedIds:[]));
 let inventory=$state<CatalogProduct[]>(LIVE?[]:products), mode=$state(''),title=$state(''),err=$state(''),note=$state(''),loading=$state(LIVE);
 let visible=$derived([...ids.map(id=>({id,variant:'',p:inventory.find(x=>x.id===id)})),...(!shareId&&selectedId==='default'?$demoSelections.map(i=>({id:i.productId,variant:i.variantId,p:inventory.find(x=>x.id===i.productId)})):[])]);
 function persist(){if(!LIVE)saveValue(key,$state.snapshot(lists))}
 function choose(id:string){location.hash='/saved?list='+encodeURIComponent(id);mode='';note='';err=''}
 function saveList(e:SubmitEvent){e.preventDefault();const n=title.trim(); if(!n||n.length>80){err='Tên danh sách dài từ 1 đến 80 ký tự.';return}
  if(lists.some(x=>x.name.toLocaleLowerCase()===n.toLocaleLowerCase()&&(mode!=='rename'||x.id!==selectedId))){err='Tên này đã được dùng.';return}
  if(mode==='rename'&&selected){lists=lists.map(x=>x.id===selectedId?{...x,name:n}:x);persist();mode='';}
  else {const id=crypto.randomUUID();lists=[...lists,{id,name:n,items:[],share:null}];persist();choose(id)}title='';err='';}
 async function remove(id:string){if(shareId)return;try{if(selected){lists=lists.map(x=>x.id===selectedId?{...x,items:x.items.filter(i=>i!==id)}:x);persist();note='Đã xóa khỏi danh sách.'}else if(await toggleSaved(id,false))note='Đã xóa khỏi danh sách.'}catch(e){err=messageOf(e)}}
 function setShare(enable:boolean){if(LIVE||!selected||shareId)return;lists=lists.map(x=>x.id===selectedId?{...x,share:enable?crypto.randomUUID():null}:x);persist();note=enable?'Đã bật liên kết xem thử trên thiết bị này.':'Đã thu hồi liên kết.'}
 function copyToList(id:string,target:string){if(!target||LIVE)return;lists=lists.map(x=>x.id===target?{...x,items:[...new Set([...x.items,id])]}:x);persist();note='Đã thêm vào danh sách.';}
 onMount(()=>{inventory=products;loading=false});
</script>
<section class="ab"><div class="stack">
 <div class="between"><div class="stack sm"><h1>{shareId?'Danh sách được chia sẻ':'Đã lưu'}</h1><p class="muted">{shareId?'Chế độ chỉ đọc.':'Sắp xếp sản phẩm bạn quan tâm trong từng danh sách.'}</p></div>
 {#if !LIVE&&!shareId}<Button onclick={()=>{mode='create';title='';err=''}}>Tạo danh sách</Button>{/if}</div>
 {#if loading}<p aria-busy="true">Đang tải danh sách…</p>{/if}{#if err}<p role="alert" class="warning">{err}</p>{/if}
 {#if shareId&&!selected}<div class="panel"><h2>Liên kết không còn hiệu lực</h2><p>Danh sách không khả dụng hoặc đã được chủ sở hữu thu hồi.</p></div>
 {:else if !shareId&&selectedId!=='default'&&!selected}<p class="panel">Không tìm thấy danh sách. <a href="#/saved">Mở Đã lưu</a></p>
 {:else}<div class="account-grid">
 {#if !shareId}<nav class="nav" aria-label="Danh sách đã lưu"><strong style="padding:8px 24px">Danh sách của tôi</strong><a href="#/saved" class={{active:selectedId==='default'}}>Đã lưu · {$savedIds.length}</a>{#each lists as list}<a href={'#/saved?list='+list.id} class={{active:selectedId===list.id}}>{list.name} · {list.items.length}</a>{/each}</nav>{/if}
 <div class="panel stack">
  <div class="between"><div><h2>{selected?.name??'Đã lưu'}</h2><small>{visible.length} lựa chọn</small></div>
  {#if selected&&!shareId}<div class="row"><button class="link" onclick={()=>{mode='rename';title=selected?.name??''}}>Đổi tên</button><button class="link" onclick={()=>mode='share'}>Chia sẻ</button><button class="link" onclick={()=>mode='delete'}>Xóa danh sách</button></div>{/if}</div><hr/>
  {#if mode==='create'||mode==='rename'}<form class="panel subtle stack" onsubmit={saveList}><Input label="Tên danh sách" required maxlength={80} bind:value={title}/><div class="row"><Button type="submit">Lưu</Button><Button variant="secondary" onclick={()=>mode=''}>Hủy</Button></div></form>
  {:else if mode==='delete'&&selected}<div class="panel subtle stack"><h3>Xóa danh sách “{selected.name}”?</h3><div class="row"><Button onclick={()=>{lists=lists.filter(x=>x.id!==selectedId);persist();choose('default')}}>Xóa</Button><Button variant="secondary" onclick={()=>mode=''}>Hủy</Button></div></div>
  {:else if mode==='share'&&selected}<div class="panel subtle stack"><h3>Cài đặt chia sẻ</h3><p>{selected.share?'Đang cho phép xem thử chỉ đọc.':'Riêng tư theo mặc định.'}</p><small>Luồng chia sẻ demo chỉ hoạt động trong cùng trình duyệt, không công khai dữ liệu.</small>
   <div class="row">{#if selected.share}<a class="link" href={'#/saved?share='+selected.share}>Mở bản chỉ đọc</a><Button variant="secondary" onclick={()=>setShare(false)}>Thu hồi liên kết</Button>{:else}<Button onclick={()=>setShare(true)}>Bật xem thử</Button>{/if}<Button variant="ghost" onclick={()=>mode=''}>Đóng</Button></div></div>{/if}
  {#if !visible.length&&!loading}<div class="stack sm"><h3>Chưa có sản phẩm</h3><a class="link" href="#/catalog">Khám phá danh mục</a></div>{/if}
  <div class="cards">{#each visible as {id,p,variant} (id+'|'+variant)}<article class="stack sm">{#if p}
   <img class="item-picture" src={p.image} alt={p.name}/><h3>{p.name}</h3><p class="muted">{p.description}</p><strong>{formatPrice(p.price)}</strong><small>{variant?p.variants?.find(v=>v.id===variant)?.label??variant:p.options}</small><a class="link" href={savedPdpHref(p.id,p.slug??p.id,variant)}>Xem chi tiết</a>{#if variant||p.variants?.length===1}<Button onclick={async()=>{try{await addSavedToCart(p.slug??p.id,p.id,variant);note='Đã thêm lựa chọn vào giỏ hàng.'}catch(e){err=e instanceof Error?e.message:messageOf(e)}}}>Thêm vào giỏ hàng</Button>{/if}
  {:else}<h3>Sản phẩm không còn khả dụng</h3><small>Không thể mua sản phẩm này ở thời điểm hiện tại.</small>{/if}
   {#if !shareId}<button class="link" onclick={()=>variant?removeDemoSelection(id,variant):remove(id)}>Xóa khỏi danh sách</button>{#if lists.length>0&&!variant}<label>Thêm vào danh sách khác<select onchange={e=>{copyToList(id,e.currentTarget.value);e.currentTarget.value=''}}><option value="">Chọn danh sách</option>{#each lists.filter(x=>x.id!==selectedId) as l}<option value={l.id}>{l.name}</option>{/each}</select></label>{/if}{/if}
  </article>{/each}</div>
 </div></div>{/if}
 <small aria-live="polite">{note}</small>
</div></section>
