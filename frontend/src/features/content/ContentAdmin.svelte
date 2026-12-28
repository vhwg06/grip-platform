<script lang="ts">
 import {onMount} from 'svelte';
 import {contentApi,ContentError,type StaffItem} from './repository';
 import {blank,documentOf,kinds,statuses,taxonomy,blockTypes,validDocument,resolveCategory,type CategoryOption,type Doc,type Kind,type BlockType,type Mutation,type PublicItem} from './domain';
 import {isLive} from '../../lib/api-config';
 import {listCatalog} from '../storefront/repository';
 import type {CatalogProduct} from '../storefront/catalog';
 import {Button,Input,StatusBadge} from '../../lib/foundation';
 import Reading from './Reading.svelte';
 let {path}:{path:string}=$props();
 let placementFilter=$state('featured'),placementRanks=$state<Record<string,number|undefined>>({});
 let data=$state<StaffItem[]>([]),published=$state<PublicItem[]>([]),catalog=$state<CatalogProduct[]>([]),categories=$state<CategoryOption[]>([]),waiting=$state(true),working=$state(false),error=$state(''),message=$state(''),unauthorized=$state(false);
 let tagName=$state(''),tags=$state<string[]>([...taxonomy]),pickerQuery=$state(''),query=$state(''),typeFilter=$state(''),statusFilter=$state('active'),tagFilter=$state(''),draft=$state<Doc>(blank()),currentId=$state(''),revision=$state(0);
 let pubTime=$state(''),offTime=$state(''),rank=$state<number|undefined>(undefined),action=$state<Mutation|null>(null),newBlock=$state<BlockType>('paragraph'),removing=$state<number|null>(null),cancelSchedule=$state(false);
 const segments=$derived(path.split('?')[0].split('/').filter(Boolean)),id=$derived(segments[2]||''),preview=$derived(segments[3]==='preview'),source=$derived(data.find(x=>x.id===id));
 const creating=$derived(id==='new'),curation=$derived(id==='featured');
 const requestedKind=$derived(new URLSearchParams(path.split('?')[1]??'').get('kind'));
 const selectedKind=$derived(requestedKind&&Object.hasOwn(kinds,requestedKind)?requestedKind as Kind:null);
 const typeChoosing=$derived(creating&&!selectedKind),editing=$derived(!!id&&!preview&&!curation&&!typeChoosing);
 const typeChoices:{kind:Kind;label:string;description:string}[]=[
  {kind:'article',label:'Bài viết ý tưởng',description:'Câu chuyện, ngữ cảnh và sản phẩm liên quan.'},
  {kind:'guide',label:'Hướng dẫn',description:'Giúp người đọc đưa ra một quyết định cụ thể.'},
  {kind:'landing',label:'Trang biên tập',description:'Tuyển chọn nội dung đã xuất bản và điểm đến phù hợp.'}
 ];
 let filtersOpen=$state(true),creationKey=$state<Kind|null>(null);
 const zone=Intl.DateTimeFormat().resolvedOptions().timeZone;
 function formatScheduled(value:string){return new Date(value).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})+' · '+zone;}
 function scheduleText(row:StaffItem){return [row.publish_at?'Xuất bản '+formatScheduled(row.publish_at):'',row.unpublish_at?'Gỡ '+formatScheduled(row.unpublish_at):''].filter(Boolean).join(' · ')||'Không có';}
 let visible=$derived(data.filter(r=>(statusFilter==='active'?r.status!=='archived':!statusFilter||r.status===statusFilter)&&(!typeFilter||r.kind===typeFilter)&&(!tagFilter||r.tags.includes(tagFilter))&&(r.title+' '+r.slug).toLocaleLowerCase('vi').includes(query.trim().toLocaleLowerCase('vi'))));
 const curated=$derived(data.filter(r=>r.status==='published'&&(placementFilter==='all'||(placementFilter==='featured'?(r.featured_rank!==null):(r.featured_rank===null)))).sort((a,b)=>(a.featured_rank??Infinity)-(b.featured_rank??Infinity)||Date.parse(b.updated_at)-Date.parse(a.updated_at)||a.id.localeCompare(b.id)));
 let productIds=$derived(catalog.map(p=>p.id)),issues=$derived([...validDocument(draft,true,productIds,tags),...draft.blocks.flatMap((b,i)=>b.kind==='category'&&b.value!=='all'&&!resolveCategory(b.value,categories)?['Khối '+(i+1)+': Danh mục tham chiếu không còn khả dụng. Chọn danh mục khác.']:[])]),pickerProducts=$derived(catalog.filter(p=>p.name.toLocaleLowerCase('vi').includes(pickerQuery.toLocaleLowerCase('vi'))));
 function setError(e:unknown){error=e instanceof Error?e.message:'Không thể hoàn tất thao tác.';unauthorized=e instanceof ContentError&&(e.status===401||e.status===403);}
 function localTime(iso:string|null){if(!iso)return '';const d=new Date(iso);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);}
 function reset(s?:StaffItem){draft=s?documentOf(s):blank();currentId=s?.id??'new';revision=s?.revision??0;rank=s?.featured_rank??undefined;pubTime=localTime(s?.publish_at??null);offTime=localTime(s?.unpublish_at??null);action=null;removing=null;cancelSchedule=false;}
 function url(id:string,suffix=''){return '#/admin/content/'+encodeURIComponent(id)+suffix;}
 let epoch=0;
 async function load(){const ticket=++epoch;waiting=true;error='';unauthorized=false;
  try{const [a,b,c,t,opts]=await Promise.all([contentApi.inventory(),contentApi.public(),listCatalog(new AbortController().signal),contentApi.taxonomy(),contentApi.categories()]);if(ticket!==epoch)return;data=a;published=b;catalog=c;tags=t;categories=opts;}
  catch(e){if(ticket===epoch)setError(e);}finally{if(ticket===epoch)waiting=false;}}
 onMount(()=>{const mq=window.matchMedia('(max-width:760px)');const update=()=>filtersOpen=!mq.matches;update();mq.addEventListener('change',update);void load();return()=>{mq.removeEventListener('change',update);epoch++;};});
 $effect(()=>{if(waiting)return;const key=id;if(creating){
  if(!selectedKind){if(currentId)currentId='';creationKey=null;return;}
  if(currentId!=='new'||creationKey!==selectedKind){reset();draft.kind=selectedKind;creationKey=selectedKind;}
 }else{creationKey=null;if(source&&currentId!==source.id)reset(source);else if(!key&&currentId)currentId='';}});
 async function command(fn:()=>Promise<StaffItem>,success:string){if(working)return;working=true;error='';message='';action=null;
  try{const r=await fn();data=[r,...data.filter(a=>a.id!==r.id)];published=await contentApi.public();reset(r);message=success;if(creating)location.hash=url(r.id).slice(1);}catch(e){setError(e);}finally{working=false;}}
 function save(){const errs=validDocument(draft,false,undefined,tags);if(errs.length){error=errs.join(' ');return;}const d=documentOf(draft);return command(()=>creating?contentApi.create(d):contentApi.save(id,revision,d),'Đã lưu bản nháp.');}
 function schedule(){const p=pubTime?new Date(pubTime).toISOString():null,o=offTime?new Date(offTime).toISOString():null;return command(()=>contentApi.schedule(id,revision,p,o),'Đã cập nhật lịch.');}
 async function createTag(){if(working||!tagName.trim())return;working=true;message='';error='';try{tags=await contentApi.addTag(tagName);tagName='';message='Đã tạo phân loại.';}catch(e){setError(e);}finally{working=false;}}
 async function place(r:StaffItem,rank:number|null){if(working)return;working=true;error='';message='';try{const updated=await contentApi.feature(r.id,r.revision,rank);data=data.map(x=>x.id===updated.id?updated:x);delete placementRanks[r.id];message='Đã cập nhật vị trí nổi bật.';}catch(e){setError(e);}finally{working=false;}}
 function toggleTag(t:string){draft.tags=draft.tags.includes(t)?draft.tags.filter(x=>x!==t):[...draft.tags,t];}
 function moveBlock(n:number,by:number){const other=n+by;if(other<0||other>=draft.blocks.length)return;[draft.blocks[n],draft.blocks[other]]=[draft.blocks[other],draft.blocks[n]];}
 async function uploadImage(index:number,e:Event){const input=e.currentTarget as HTMLInputElement;const file=input.files?.[0];if(!file||working)return;working=true;error='';try{draft.blocks[index].value=await contentApi.upload(file);message='Đã tải ảnh. Lưu bản nháp để giữ vị trí ảnh.';}catch(err){setError(err);}finally{input.value='';working=false;}}
 function addBlock(){draft.blocks=[...draft.blocks,{kind:newBlock,value:newBlock==='category'?'all':newBlock==='business'?'Xem giải pháp doanh nghiệp':''}];}
 function toggleProduct(n:number,key:string){const ids=draft.blocks[n].value.split(',').filter(Boolean);draft.blocks[n].value=(ids.includes(key)?ids.filter(i=>i!==key):[...ids,key]).join(',');}
 const unsaved=$derived(!creating&&!!source&&JSON.stringify(documentOf(draft))!==JSON.stringify(documentOf(source)));
</script>
<div class="cms">
 {#if waiting}<p role="status">Đang tải kho nội dung…</p>
 {:else if unauthorized}<h1>Quản trị nội dung</h1><p role="alert">{error}</p><a href="#/admin/products">Đăng nhập quản trị</a> <Button variant="secondary" onclick={load}>Kiểm tra lại</Button>
 {:else}
 {#if !isLive}<p class="demo">Chế độ mẫu · Thay đổi chỉ lưu trên trình duyệt này.</p>{/if}
 {#if error}<p role="alert" class="alert">{error} <button onclick={load}>Tải lại</button></p>{/if}
 {#if message}<p class="ok" role="status">{message}</p>{/if}
 {#if curation}
  <nav class="back" aria-label="Đường dẫn nội dung"><a href="#/admin/content">← Kho nội dung</a><span> / Nổi bật</span></nav>
  <div class="titlebar"><div><h1>Nội dung nổi bật</h1><p class="muted">Xếp thứ tự các mục đã xuất bản tại trang Ý tưởng. Mục có số nhỏ hơn sẽ hiển thị trước.</p></div></div>
  <div class="curation-header"><label>Vị trí<select aria-label="Vị trí" bind:value={placementFilter}><option value="featured">Đang nổi bật</option><option value="available">Đã xuất bản, chưa nổi bật</option><option value="all">Tất cả đã xuất bản</option></select></label><p class="muted" aria-live="polite">{curated.length} nội dung</p></div>
  {#snippet placementControls(r:StaffItem)}
   <div class="rank-control"><label><span>Thứ tự {r.title}</span><input aria-label={'Thứ tự '+r.title} type="number" min="0" max="10000" step="1" value={placementRanks[r.id]??r.featured_rank??''} oninput={e=>placementRanks[r.id]=e.currentTarget.value===''?undefined:e.currentTarget.valueAsNumber}/></label><Button compact variant="secondary" disabled={working||!Number.isInteger(placementRanks[r.id])||(placementRanks[r.id]??-1)<0||(placementRanks[r.id]??10001)>10000} onclick={()=>place(r,placementRanks[r.id]??null)}>Lưu vị trí</Button>{#if r.featured_rank!==null}<Button compact variant="ghost" disabled={working} onclick={()=>place(r,null)}>Bỏ nổi bật</Button>{/if}</div>
  {/snippet}
  {#if curated.length}
   <div class="desktop-table"><table class="inventory-table placement-table"><thead><tr><th scope="col">Thứ tự</th><th scope="col">Nội dung</th><th scope="col">Hiển thị công khai</th><th scope="col">Hành động</th></tr></thead><tbody>{#each curated as r (r.id)}<tr><td class="position-number">{r.featured_rank??'—'}</td><td><a href={url(r.id)}>{r.title}</a><small>{kinds[r.kind]}</small></td><td><StatusBadge tone="success">{statuses[r.status]}</StatusBadge><small>{r.featured_rank===null?'Chưa nổi bật':'Đang nổi bật'}</small></td><td>{@render placementControls(r)}</td></tr>{/each}</tbody></table></div>
   <ul class="mobile-cards curation-cards">{#each curated as r (r.id)}<li><span class="position-number">{r.featured_rank??'—'}</span><div class="curation-copy"><a class="item-title" href={url(r.id)}>{r.title}</a><small>{kinds[r.kind]}</small><StatusBadge tone="success">{statuses[r.status]}</StatusBadge><small>{r.featured_rank===null?'Chưa nổi bật':'Đang nổi bật'}</small>{@render placementControls(r)}</div></li>{/each}</ul>
  {:else}<section class="inventory-empty"><h2>Chưa có nội dung phù hợp.</h2><p>Thử chọn Tất cả đã xuất bản hoặc quay lại kho nội dung.</p><Button variant="secondary" onclick={()=>placementFilter='all'}>Tất cả đã xuất bản</Button></section>{/if}
  <p class="inventory-note">Nổi bật không thay thế xuất bản. Chỉ các nội dung đang xuất bản được xếp thứ tự trong vị trí này.</p>
 {:else if !id}
  <div class="titlebar"><div><h1>Nội dung</h1><p class="muted">Tạo, chỉnh sửa và đưa nội dung hữu ích lên cửa hàng.</p></div><div class="title-actions"><a class="primary" href={url('new')}>Tạo nội dung</a><a class="secondary-link" href={url('featured')}>Nội dung nổi bật</a></div></div>
  <div class="inventory-filters">
   <label class="inventory-search"><span class="grip-sr">Tìm theo tiêu đề hoặc slug</span><input aria-label="Tìm theo tiêu đề hoặc slug" type="search" bind:value={query} placeholder="Tìm theo tiêu đề hoặc đường dẫn"/></label>
   <details class="filter-disclosure" bind:open={filtersOpen}><summary>Lọc theo loại, trạng thái, chủ đề</summary><div class="filters">
    <label>Loại<select aria-label="Loại" bind:value={typeFilter}><option value="">Tất cả loại</option>{#each Object.entries(kinds) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
    <label>Trạng thái<select aria-label="Trạng thái" bind:value={statusFilter}><option value="active">Đang quản lý (trừ lưu trữ)</option><option value="">Tất cả trạng thái</option>{#each Object.entries(statuses) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
    <label>Phân loại<select aria-label="Phân loại" bind:value={tagFilter}><option value="">Tất cả chủ đề</option>{#each tags as t}<option>{t}</option>{/each}</select></label>
   </div></details>
   <p class="inventory-count muted" aria-live="polite">{visible.length} nội dung</p>
  </div>
  {#if visible.length}
   <div class="desktop-table"><table class="inventory-table"><thead><tr><th scope="col">Tiêu đề</th><th scope="col">Loại</th><th scope="col">Trạng thái</th><th scope="col">Lịch</th><th scope="col">Cập nhật</th><th scope="col"><span class="grip-sr">Thao tác</span></th></tr></thead><tbody>
   {#each visible as row (row.id)}<tr><td><a href={url(row.id)}>{row.title}</a><small>{row.slug}</small></td><td>{kinds[row.kind]}</td><td><StatusBadge tone={row.status==='published'?'success':'neutral'}>{statuses[row.status]}</StatusBadge>{#if row.status==='published'&&row.has_draft_changes}<small>Có bản nháp mới</small>{/if}</td><td class={row.publish_at||row.unpublish_at?'has-schedule':'muted'}>{scheduleText(row)}</td><td>{new Date(row.updated_at).toLocaleDateString('vi-VN')}</td><td><a class="open-link" href={url(row.id)} aria-label={'Mở '+row.title}>Mở</a></td></tr>{/each}
   </tbody></table></div>
   <ul class="mobile-cards inventory-cards">{#each visible as row (row.id)}<li><div class="mobile-card-main"><a class="item-title" href={url(row.id)}>{row.title}</a><small>{kinds[row.kind]}</small><div><StatusBadge tone={row.status==='published'?'success':'neutral'}>{statuses[row.status]}</StatusBadge></div>{#if row.status==='published'&&row.has_draft_changes}<small>Có bản nháp mới</small>{/if}{#if row.publish_at||row.unpublish_at}<small class="has-schedule">{scheduleText(row)}</small>{/if}</div><a class="open-link" href={url(row.id)} aria-label={'Mở '+row.title}>Mở</a></li>{/each}</ul>
  {:else}<section class="inventory-empty"><h2>{query.trim()||typeFilter||tagFilter||statusFilter!=='active'?'Không tìm thấy nội dung phù hợp.':'Chưa có nội dung nào'}</h2><p>{query.trim()||typeFilter||tagFilter||statusFilter!=='active'?'Thử từ khóa khác hoặc xóa bộ lọc.':'Bắt đầu từ một nhu cầu của khách hàng.'}</p>{#if query.trim()||typeFilter||tagFilter||statusFilter!=='active'}<Button variant="secondary" onclick={()=>{query='';typeFilter='';tagFilter='';statusFilter='active';}}>Xóa bộ lọc</Button>{:else}<a class="primary" href={url('new')}>Tạo nội dung</a>{/if}</section>{/if}
  <div class="inventory-footer"><p class="inventory-note">Trạng thái xuất bản và lịch tương lai được hiển thị riêng. Nội dung đã lưu trữ không xuất hiện trong danh sách mặc định.</p>
  <details class="taxonomy-settings"><summary>Quản lý phân loại</summary><p>Chủ đề đã duyệt: {tags.join(' · ')}</p><Input label="Tên phân loại mới" bind:value={tagName} maxlength={80}/><Button compact variant="secondary" disabled={working||!tagName.trim()} onclick={createTag}>Thêm phân loại</Button></details></div>
 {:else if typeChoosing}
  <div class="choose-head"><nav class="back" aria-label="Đường dẫn nội dung"><a href="#/admin/content">Nội dung</a> / Tạo mới</nav><a class="secondary-link" href="#/admin/content">Hủy</a></div>
  <section class="type-chooser"><h1>Chọn loại nội dung</h1><p class="muted">Chọn một kiểu để mở trình biên tập phù hợp.</p>
  <div class="type-cards">{#each typeChoices as t}<a class="type-card" href={url('new')+'?kind='+t.kind} aria-label={'Chọn '+t.label}><div><h2>{t.label}</h2><p>{t.description}</p></div><span>Chọn</span></a>{/each}</div><p class="inventory-note">Nổi bật là curation riêng, không phải loại nội dung.</p></section>
 {:else if preview&&source}
  <a class="back" href={url(id)}>← Quay lại bản nháp</a><Reading doc={source} items={published} products={catalog} {categories} preview />
 {:else if editing&&(creating||source)}
  <a class="back" href="#/admin/content">← Kho nội dung</a>
  <div class="titlebar"><div><p class="kicker">{creating?'NỘI DUNG MỚI':statuses[source!.status]}</p><h1>{creating?'Tạo nội dung':source!.title}</h1></div>
  {#if source}<a href={url(id,'/preview')}>Xem trước bản đã lưu →</a>{/if}</div>
  <div class="editor"><section class="panel"><h2>Bản nháp</h2>
    <fieldset disabled={working||source?.status==='archived'}>
    <label>Loại nội dung<select aria-label="Loại nội dung" bind:value={draft.kind}>{#each Object.entries(kinds) as [k,v]}<option value={k as Kind}>{v}</option>{/each}</select></label>
    <Input label="Tiêu đề" bind:value={draft.title} maxlength={180} />
    <Input label="Slug (đường dẫn công khai)" bind:value={draft.slug} maxlength={90} placeholder="vi-du-bai-viet" />
    <label>Giới thiệu<textarea bind:value={draft.summary} maxlength={500} rows="3"></textarea></label>
    <div><h3>Phòng và chủ đề</h3><div class="tags">{#each tags as t}<label><input type="checkbox" checked={draft.tags.includes(t)} onchange={()=>toggleTag(t)} />{t}</label>{/each}</div></div>
    <h3>Khối nội dung</h3>
    <p class="muted">Dùng liên kết sản phẩm thay vì chép giá hoặc tồn kho. Giá và tình trạng hàng được lấy từ Catalog khi hiển thị.</p>
    {#if draft.blocks.some(b=>b.kind==='product'||b.kind==='products')}<Input label="Lọc sản phẩm theo tên" type="search" bind:value={pickerQuery}/>{/if}
    {#each draft.blocks as b,i}<div class="block"><div class="block-head"><b>{i+1}. {blockTypes[b.kind]}</b><div>
     <button type="button" aria-label={'Di chuyển khối '+(i+1)+' lên'} disabled={i===0} onclick={()=>moveBlock(i,-1)}>↑</button><button type="button" aria-label={'Di chuyển khối '+(i+1)+' xuống'} disabled={i===draft.blocks.length-1} onclick={()=>moveBlock(i,1)}>↓</button><button type="button" onclick={()=>removing=i}>Xóa</button></div></div>
     {#if removing===i}<p role="alert">Bỏ khối này khỏi bản nháp? <button onclick={()=>{draft.blocks=draft.blocks.filter((_,n)=>n!==i);removing=null;}}>Bỏ khối</button> <button onclick={()=>removing=null}>Giữ lại</button></p>{/if}
     {#if b.kind==='product'}<label>Sản phẩm<select bind:value={b.value}><option value="">Chọn sản phẩm</option>{#each catalog.filter(p=>p.id===b.value||pickerProducts.some(x=>x.id===p.id)) as p}<option value={p.id}>{p.name}</option>{/each}</select></label>
     {:else if b.kind==='products'}<div class="tags">{#each catalog.filter(p=>b.value.split(',').includes(p.id)||pickerProducts.some(x=>x.id===p.id)) as p}<label><input type="checkbox" checked={b.value.split(',').includes(p.id)} onchange={()=>toggleProduct(i,p.id)}/>{p.name}</label>{/each}</div>
     {:else if b.kind==='related'}<label>Nội dung liên quan<select bind:value={b.value}><option value="">Chọn nội dung</option>{#each published.filter(r=>r.id!==id) as other}<option value={other.id}>{other.title}</option>{/each}</select></label>
     {:else if b.kind==='category'}<label>Danh mục<select bind:value={b.value}><option value="all">Tất cả sản phẩm</option>{#if b.value!=='all'&&!resolveCategory(b.value,categories)}<option value={b.value} disabled>Danh mục không khả dụng ({b.value})</option>{/if}{#each categories as c (c.key)}<option value={b.value===c.label?c.label:c.key}>{c.label}</option>{/each}</select></label>
     {:else if b.kind==='media'}{#if isLive}<label>Ảnh nội dung (PNG/JPEG/WebP, tối đa 4 MiB)<input type="file" accept="image/png,image/jpeg,image/webp" onchange={e=>uploadImage(i,e)} disabled={working}/></label>{/if}<Input label="Tài nguyên ảnh" bind:value={b.value}/><Input label="Mô tả thay thế" value={b.alt??''} oninput={e=>b.alt=e.currentTarget.value}/>
     {:else}<label>Nội dung<textarea bind:value={b.value} maxlength={5000} rows={b.kind==='paragraph'?4:2}></textarea></label>{/if}
    </div>{/each}
    <div class="inline"><label>Loại khối<select bind:value={newBlock}>{#each Object.entries(blockTypes) as [k,v]}<option value={k as BlockType}>{v}</option>{/each}</select></label><Button variant="secondary" compact onclick={addBlock} disabled={draft.blocks.length>=60}>Thêm khối</Button></div>
    <details><summary>Thông tin tìm kiếm (SEO)</summary><Input label="Tiêu đề SEO" value={draft.seo_title??''} oninput={e=>draft.seo_title=e.currentTarget.value}/><Input label="Mô tả SEO" value={draft.seo_description??''} oninput={e=>draft.seo_description=e.currentTarget.value}/></details>
    <Button onclick={save} disabled={working}>{working?'Đang lưu…':'Lưu bản nháp'}</Button></fieldset>
   </section>
   <aside class="panel rail"><h2>Xuất bản</h2>
   {#if !source}<p>Lưu bản nháp để xem trước và xuất bản.</p>
   {:else}<StatusBadge tone={source.status==='published'?'success':'neutral'}>{statuses[source.status]}</StatusBadge>
    {#if source.has_draft_changes&&source.status==='published'}<p>Bản đã lưu có thay đổi chưa xuất bản.</p>{/if}
    {#if unsaved}<p role="status">Có thay đổi chưa lưu. Lưu bản nháp trước khi thực hiện thao tác xuất bản.</p>{/if}
    {#if source.schedule_error}<p class="alert">{source.schedule_error}</p>{/if}
    {#if source.status!=='archived'}<fieldset disabled={working||unsaved}>
     {#if issues.length}<ul class="validation">{#each issues as v}<li>{v}</li>{/each}</ul>{/if}
     <Button disabled={!!issues.length} onclick={()=>action='publish'}>Xuất bản ngay</Button>
     {#if source.status==='published'}<Button variant="secondary" onclick={()=>action='unpublish'}>Ngừng xuất bản</Button>{/if}
     <details><summary>Lên lịch</summary><p class="muted">Múi giờ: {Intl.DateTimeFormat().resolvedOptions().timeZone}</p>
       <label>Giờ xuất bản<input type="datetime-local" bind:value={pubTime}/></label><label>Giờ gỡ<input type="datetime-local" bind:value={offTime}/></label>
       <Button compact variant="secondary" disabled={!pubTime&&!offTime} onclick={schedule}>Lưu lịch</Button>
       {#if source.publish_at||source.unpublish_at}<Button compact variant="ghost" onclick={()=>cancelSchedule=true}>Hủy lịch</Button>{#if cancelSchedule}<div class="confirm"><p>Hủy lịch xuất bản và gỡ đang chờ?</p><Button compact onclick={()=>{cancelSchedule=false;void command(()=>contentApi.schedule(id,revision,null,null),'Đã hủy lịch.');}}>Xác nhận hủy lịch</Button><Button compact variant="ghost" onclick={()=>cancelSchedule=false}>Giữ lịch</Button></div>{/if}{/if}
     </details>
     {#if source.status==='published'}<details><summary>Vị trí nổi bật</summary><label>Thứ tự (0–10000)<input type="number" min="0" max="10000" step="1" bind:value={rank}/></label><Button compact variant="secondary" onclick={()=>command(()=>contentApi.feature(id,revision,rank??null),'Đã cập nhật thứ tự nổi bật.')}>Lưu vị trí</Button></details>{/if}
     <Button variant="ghost" onclick={()=>action='archive'}>Lưu trữ nội dung</Button>
    </fieldset>{/if}
    {#if action}<section class="confirm" aria-label="Xác nhận thao tác"><p>{action==='publish'?'Xuất bản bản đã lưu để khách hàng có thể xem?':action==='unpublish'?'Ngừng hiển thị nội dung này trên website?':'Lưu trữ nội dung? Bản ghi được giữ lại và không còn hiển thị công khai.'}</p>
      <Button compact onclick={()=>{if(action){const op=action;void command(()=>contentApi.action(id,revision,op),'Đã cập nhật trạng thái xuất bản.');}}}>Xác nhận</Button>
      <Button compact variant="ghost" onclick={()=>action=null}>Hủy</Button></section>{/if}
   {/if}</aside>
  </div>
 {:else}<h1>Không tìm thấy bản ghi</h1><a href="#/admin/content">Về kho nội dung</a>{/if}
 {/if}
</div>
<style>
 .cms{max-width:1440px;margin:auto;padding:32px clamp(16px,3.5vw,50px) 80px}.cms h1{font:var(--page-heading);margin:4px 0 8px}.cms h2{font:var(--section-heading);margin:0 0 20px}.cms h3{font-size:16px;margin:0 0 8px}
 .titlebar,.inline,.block-head{display:flex;gap:16px;justify-content:space-between;align-items:center}.titlebar{margin:16px 0 32px}.kicker,.demo,small{font:var(--label);color:var(--muted)}.kicker{color:var(--accent);margin:0}.muted{color:var(--muted)}.demo{margin:0 0 16px}.primary{background:var(--accent);color:var(--surface);padding:12px 18px;text-decoration:none;border-radius:8px;white-space:nowrap}
 .filters{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:16px}label{display:grid;gap:6px;font:var(--label)}select,textarea,input[type=datetime-local],input[type=number]{max-width:100%;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:10px;min-height:40px;font:var(--body)}.filters select{height:52px}
 table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:14px 10px;border-bottom:1px solid var(--line)}td a{font-weight:600}small{display:block;margin-top:4px}.back{color:var(--accent)}.editor{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,340px);gap:24px;align-items:start}.panel{background:var(--surface);border-radius:12px;padding:clamp(16px,2vw,28px)}fieldset{display:grid;gap:16px;border:0;padding:0;margin:16px 0;min-width:0}.tags{display:flex;flex-wrap:wrap;gap:6px 12px}.tags label{display:flex;align-items:center;gap:4px}.block,.confirm{padding:16px;border:1px solid var(--line);border-radius:8px}.block-head{margin-bottom:10px}.block-head button,.alert button{border:0;background:var(--subtle);border-radius:4px;margin:2px;padding:5px 9px}.inline{justify-content:flex-start;align-items:end}
 details{border-top:1px solid var(--line);padding-top:12px}summary{cursor:pointer;font-weight:550}details label{margin:12px 0}.rail fieldset{align-items:stretch}.alert,.validation{color:var(--danger)}.ok{color:var(--success)}.confirm{margin-top:16px}.alert,.ok,.confirm{background:var(--subtle);padding:12px}.confirm p{margin-top:0}
 .cms{background:var(--surface);min-height:calc(100vh - 64px);overflow-wrap:anywhere}
 .titlebar .muted{font:400 14px/20px var(--font);margin:0}.title-actions{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.title-actions .primary{background:var(--ink);text-align:left;min-width:180px}.secondary-link,.open-link{color:var(--accent);font:var(--label);text-decoration:none}.secondary-link:hover,.open-link:hover{text-decoration:underline}
 .inventory-filters{display:grid;grid-template-columns:minmax(260px,1.5fr) minmax(0,2fr) auto;align-items:end;gap:16px;margin:0 0 22px}.inventory-search input{border:1px solid var(--line);border-radius:8px;min-height:44px;font:400 14px/20px var(--font);color:var(--ink);background:var(--surface);padding:10px 14px}.inventory-search input:focus{outline:2px solid var(--accent);outline-offset:-2px;background:var(--subtle)}
 .filter-disclosure{border:0;padding:0;margin:0;min-width:0}.filter-disclosure>summary{display:none}.filter-disclosure .filters{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.filter-disclosure label{min-width:0;margin:0;color:var(--muted);font-size:12px}.filter-disclosure select{font:400 14px/20px var(--font);height:44px;padding:8px;min-width:0;width:100%}.inventory-count{font:400 13px/18px var(--font);margin:0 0 12px;white-space:nowrap}
 .desktop-table{width:100%;overflow-x:auto}.inventory-table{table-layout:auto;width:100%;font:400 14px/20px var(--font)}.inventory-table th{font:400 12px/18px var(--font);color:var(--muted);white-space:nowrap}.inventory-table th,.inventory-table td{padding:14px 12px 14px 0;border-bottom:1px solid var(--line);vertical-align:middle}.inventory-table td:first-child{min-width:160px}.inventory-table a{color:var(--ink);text-decoration:none;font-weight:600}.inventory-table .open-link{color:var(--accent);font-weight:500}.inventory-table a:hover{text-decoration:underline}.inventory-table small,.mobile-cards small{font:400 12px/18px var(--font);color:var(--muted);margin-top:6px;display:block}.has-schedule,.mobile-cards .has-schedule{color:var(--accent);font-size:13px}.mobile-cards{display:none}
 .inventory-empty{border:1px solid var(--line);border-radius:12px;padding:28px;min-height:180px;background:var(--subtle);max-width:780px}.inventory-empty h2{margin:0 0 8px;font-size:20px}.inventory-empty p,.inventory-note{font:400 13px/20px var(--font);color:var(--muted);margin:12px 0}.inventory-footer{margin:56px 0 0}.taxonomy-settings{max-width:720px;padding:16px 0}.curation-header{display:flex;align-items:end;gap:24px;justify-content:space-between;margin:24px 0}.curation-header>label{width:min(100%,300px)}.position-number{font:600 20px/26px var(--font);color:var(--accent)}.placement-table td:first-child{min-width:48px}.rank-control{display:flex;align-items:end;flex-wrap:wrap;gap:8px}.rank-control label{margin:0;min-width:90px;max-width:200px}.rank-control input{width:100%;font:var(--label);min-height:36px;padding:6px 8px}.rank-control label span{font:400 12px/18px var(--font);color:var(--muted)}
 .choose-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:24px}.back a{color:var(--accent);text-decoration:none}.type-chooser{max-width:720px;padding:24px;border:1px solid var(--line);background:var(--canvas);border-radius:12px;margin:24px auto}.type-chooser h1{font:var(--section-heading)}.type-chooser>.muted{margin:0 0 28px;font-size:14px}.type-cards{display:grid;gap:12px}.type-card{display:flex;align-items:center;justify-content:space-between;gap:20px;background:var(--surface);border:1px solid var(--line);padding:18px;border-radius:10px;min-height:110px;text-decoration:none;color:var(--ink)}.type-card h2{font:600 16px/22px var(--font);margin:0 0 8px}.type-card p{font:400 13px/19px var(--font);color:var(--muted);margin:0}.type-card>span{font:var(--label);color:var(--accent)}.type-card:hover{border-color:var(--accent)}
 @media(max-width:980px) and (min-width:761px){.inventory-filters{grid-template-columns:minmax(240px,1fr) minmax(0,2fr)}.inventory-count{grid-column:1/-1;margin:0}.inventory-table th,.inventory-table td{padding-right:10px}}
 @media(max-width:760px){.cms{padding:24px 24px 40px}.cms h1{font:600 26px/32px var(--font)}.titlebar{display:block;margin:0 0 24px}.title-actions{margin-top:22px;gap:14px}.title-actions .primary{min-width:160px}.inventory-filters{grid-template-columns:minmax(0,1fr);gap:16px;margin-bottom:22px}.filter-disclosure>summary{display:block;padding:10px 12px;font:var(--label);color:var(--ink);background:var(--canvas);border-radius:8px}.filter-disclosure .filters{grid-template-columns:minmax(0,1fr);gap:12px;margin:12px 0}.inventory-count{margin:8px 0 0}.desktop-table{display:none}.mobile-cards{display:grid;list-style:none;padding:0;margin:0;gap:16px}.mobile-cards li{border:1px solid var(--line);border-radius:12px;background:var(--surface);padding:16px;min-width:0;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;min-height:120px}.mobile-cards li:nth-child(2n){background:var(--subtle)}.mobile-card-main,.curation-copy{display:grid;gap:8px;min-width:0}.mobile-cards small{margin:0}.item-title{font:600 14px/20px var(--font);color:var(--ink);text-decoration:none}.item-title:hover{text-decoration:underline}.mobile-cards .open-link{align-self:end;padding:8px}.curation-header{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;margin:16px 0}.curation-header>label{width:100%}.curation-cards li{grid-template-columns:28px minmax(0,1fr);align-items:start;min-height:164px}.rank-control{align-items:end}.rank-control label{flex:1}.inventory-footer{margin-top:34px}.type-chooser{padding:16px;margin:16px auto}.type-chooser h1{font:600 23px/30px var(--font)}.type-cards{gap:12px}.type-card{min-height:108px;padding:14px}.choose-head{margin:0 0 16px}}
  @media(max-width:800px){.editor,.filters{grid-template-columns:1fr}.titlebar{align-items:flex-start;flex-wrap:wrap;gap:8px}.cms{padding-top:20px}}
</style>
