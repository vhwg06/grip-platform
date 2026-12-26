<script lang="ts">
 import {onMount,untrack} from 'svelte';import {Input,Button,StatusBadge} from '../../lib/foundation';import {staff} from './request';
 import {isLive} from '../../lib/api-config';import {products as demoProducts} from '../storefront/catalog';import {money} from './catalog';import {type Promo,type PromoInput,newPromo,promoStatus,validatePromo} from './promoModel';
 let {id=''}:{id?:string}=$props();let rows=$state<Promo[]>([]),products=$state<{id:string;name:string;category:string}[]>([]),ready=$state(false),busy=$state(false),error=$state(''),notice=$state(''),q=$state(''),filter=$state(''),editing=$state(false),confirm=$state(false);
 let d=$state<PromoInput>(newPromo('coupon')),start=$state(''),end=$state(''),lookup=$state('');let current=$derived(rows.find(p=>p.id===id)),loading=$state(false);
 const key='grip.demo.admin.promotions.v2',enc=encodeURIComponent,items=$derived(rows.filter(p=>(!q||(p.name+' '+(p.code||'')).toLowerCase().includes(q.toLowerCase()))&&(!filter||promoStatus(p)===filter)));
 const labels={coupon:'Mã khuyến mãi',automatic:'Giảm giá tự động'},effectLabel=(p:PromoInput)=>p.effect==='percent'?'−'+p.value+'%':p.effect==='free_shipping'?'Miễn phí vận chuyển':'−'+money(p.value);
 function datetime(x:string|null){if(!x)return '';const date=new Date(x);return new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16);}
 function refreshDraft(p?:Promo){d=p?structuredClone($state.snapshot(p)):newPromo('coupon');start=datetime(d.valid_from);end=datetime(d.valid_until);lookup='';}
 let seq=0;
 async function load(k:string){const n=++seq;loading=true;error='';confirm=false;try{
  const [r,ps]=isLive?await Promise.all([staff<Promo[]>('promotions'),staff<{id:string;name:string;category:string}[]>('products')]):[JSON.parse(localStorage.getItem(key)||'[]') as Promo[],demoProducts.map(p=>({id:p.id,name:p.name,category:p.category}))];
  if(n!==seq)return;rows=r;products=ps;refreshDraft(r.find(p=>p.id===k));editing=k==='new';
 }catch(e){if(n===seq)error=(e as Error).message;}finally{if(n===seq)loading=false;}}
 onMount(()=>{ready=true;});$effect(()=>{const k=id;if(ready)untrack(()=>{void load(k);});});
 function saveMock(row:Promo){const list=[row,...rows.filter(p=>p.id!==row.id)];localStorage.setItem(key,JSON.stringify(list));rows=list;}
 async function save(){if(busy)return;error='';busy=true;try{
  const src=structuredClone($state.snapshot(d));src.valid_from=start?new Date(start).toISOString():null;src.valid_until=end?new Date(end).toISOString():null;
  const val=validatePromo(src,rows,id);if(current?.active)throw Error('Tắt khuyến mãi trước khi sửa cấu hình.');
  const data=Object.fromEntries(Object.entries(val).filter(([k])=>!['id','active','usage_count'].includes(k)));
  const row=isLive?await staff<Promo>('promotions'+(id==='new'?'':'/'+enc(id)),id==='new'?'POST':'PUT',data):{...val,id:current?.id??crypto.randomUUID(),active:false,usage_count:current?.usage_count??0};
  if(!isLive)saveMock(row);notice='Đã lưu khuyến mãi.';editing=false;if(id===row.id)await load(id);else location.hash='/admin/promotions/'+row.id;
 }catch(e){error=(e as Error).message;}finally{busy=false;}}
 async function toggle(){if(!current||busy)return;busy=true;try{const next=!current.active;const row=isLive?await staff<Promo>('promotions/'+enc(id)+'/'+(next?'activate':'deactivate'),'POST'):{...current,active:next};if(!isLive)saveMock(row);await load(id);notice=next?'Đã kích hoạt.':'Đã tắt. Đơn hàng đã đặt không thay đổi.';}catch(e){error=(e as Error).message;}finally{busy=false;}}
</script>
<div class="admin-page" data-design-reference="1057:1327"><a class="back" href={id?'#/admin/promotions':'#/admin/products'}>← {id?'Khuyến mãi':'Sản phẩm'}</a>
<div class="page-head"><div><h1>{!id?'Khuyến mãi':id==='new'?'Tạo khuyến mãi':current?.name||'Khuyến mãi'}</h1><p class="muted">Quản lý mã khuyến mãi và giảm giá tự động.</p></div>{#if !id}<a href="#/admin/promotions/new" class="action">Tạo khuyến mãi</a>{/if}</div>
{#if error}<p class="error-msg" role="alert">{error}</p>{/if}{#if notice}<p class="success-msg" role="status">{notice}</p>{/if}
{#if loading}<p>Đang tải…</p>{:else if !id}<div class="filter-bar"><Input label="Tìm kiếm" type="search" placeholder="Tìm theo tên hoặc mã" hideLabel bind:value={q}/><label><span class="grip-sr">Trạng thái</span><select bind:value={filter}><option value="">Tất cả trạng thái</option>{#each ['Đang áp dụng','Sắp tới','Đã hết hạn','Đã tắt'] as s}<option>{s}</option>{/each}</select></label></div>
 {#each items as p}<article class="queue-row"><div><a class="row-name" href={'#/admin/promotions/'+p.id}>{p.name}</a><small>{p.code||labels[p.kind]} · {effectLabel(p)}</small></div><StatusBadge>{promoStatus(p)}</StatusBadge><a href={'#/admin/promotions/'+p.id}>Xem chi tiết</a></article>{:else}<div class="empty">Chưa có khuyến mãi phù hợp. <a href="#/admin/promotions/new">Tạo khuyến mãi</a></div>{/each}
{:else if editing}
 <form class="panel" onsubmit={(e)=>{e.preventDefault();void save();}}>{#if id==='new'}<h2>Chọn loại khuyến mãi</h2><div class="pills">{#each ['coupon','automatic'] as k}<button type="button" class="pill" aria-pressed={d.kind===k} onclick={()=>{d=newPromo(k as Promo['kind']);start='';end='';}}>{labels[k as Promo['kind']]}</button>{/each}</div>{/if}
 <div class="form-grid"><Input required label="Tên nội bộ" bind:value={d.name}/>{#if d.kind==='coupon'}<label>Mã khuyến mãi<input required type="text" bind:value={d.code}/></label>{/if}
 <label>Giảm<select bind:value={d.effect}><option value="percent">Phần trăm</option><option value="fixed">Số tiền</option>{#if d.kind==='coupon'}<option value="free_shipping">Miễn phí vận chuyển</option>{/if}</select></label>
 {#if d.effect!=='free_shipping'}<label>{d.effect==='percent'?'Giá trị giảm (%)':'Giá trị giảm (₫)'}<input required type="number" min="1" max={d.effect==='percent'?100:undefined} bind:value={d.value}/></label>{/if}
 <label>Áp dụng cho<select bind:value={d.apply_to} onchange={()=>{d.target_ids=[];lookup='';}}><option value="all">Tất cả sản phẩm</option><option value="products">Sản phẩm đã chọn</option><option value="categories">Danh mục đã chọn</option></select></label>
 {#if d.apply_to!=='all'}<div><Input label="Tìm sản phẩm hoặc danh mục" bind:value={lookup}/><div class="combo-list">{#each (d.apply_to==='products'?products.map(p=>({k:p.id,n:p.name})):[...new Set(products.map(p=>p.category))].map(c=>({k:c,n:c}))).filter(v=>v.n.toLowerCase().includes(lookup.toLowerCase())) as p}<label class="check"><input type="checkbox" bind:group={d.target_ids} value={p.k}/>{p.n}</label>{/each}</div></div>{/if}
 <label>Đơn tối thiểu (₫)<input min="0" step="1" type="number" bind:value={d.minimum_vnd}/></label>
 {#if d.kind==='coupon'}<label>Giới hạn sử dụng<input min="1" type="number" placeholder="Không giới hạn" value={d.usage_limit??''} oninput={(e)=>d.usage_limit=e.currentTarget.value?Number(e.currentTarget.value):null}/></label>{/if}
 <label>Bắt đầu<input type="datetime-local" bind:value={start}/></label><label>Kết thúc<input type="datetime-local" bind:value={end}/></label>
 </div><div class="actions"><Button type="submit" disabled={busy}>Lưu</Button><a href="#/admin/promotions">Hủy</a></div></form>
{:else if current}<section class="panel"><h2>{current.code||current.name}</h2><StatusBadge>{promoStatus(current)}</StatusBadge>
 <dl><dt>Giảm</dt><dd>{effectLabel(current)}</dd><dt>Áp dụng cho</dt><dd>{current.apply_to==='all'?'Tất cả sản phẩm':current.target_ids.join(', ')}</dd><dt>Đơn tối thiểu</dt><dd>{money(current.minimum_vnd)}</dd><dt>Thời gian</dt><dd>{current.valid_from?new Date(current.valid_from).toLocaleString('vi-VN'):'Ngay khi kích hoạt'} → {current.valid_until?new Date(current.valid_until).toLocaleString('vi-VN'):'Không giới hạn'}</dd>{#if current.kind==='coupon'}<dt>Đã sử dụng</dt><dd>{current.usage_count} / {current.usage_limit??'không giới hạn'}</dd>{/if}</dl>
 <div class="actions"><Button variant="secondary" compact disabled={current.active} onclick={()=>{refreshDraft(current);editing=true;}}>Chỉnh sửa</Button><Button compact onclick={()=>confirm=true}>{current.active?'Tắt khuyến mãi':'Kích hoạt'}</Button></div>
 {#if confirm}<p>Thay đổi sẽ áp dụng cho lượt mua mới. Các đơn hàng đã đặt không thay đổi.</p><div class="actions"><Button compact disabled={busy} onclick={toggle}>Xác nhận</Button><Button compact variant="ghost" onclick={()=>confirm=false}>Hủy</Button></div>{/if}</section>
{:else}<p>Không tìm thấy khuyến mãi.</p>{/if}</div>
