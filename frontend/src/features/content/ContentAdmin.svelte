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
 const creating=$derived(id==='new'),curation=$derived(id==='featured'),editing=$derived(!!id&&!preview&&!curation);
 let visible=$derived(data.filter(r=>(statusFilter==='active'?r.status!=='archived':!statusFilter||r.status===statusFilter)&&(!typeFilter||r.kind===typeFilter)&&(!tagFilter||r.tags.includes(tagFilter))&&(r.title+' '+r.slug).toLocaleLowerCase('vi').includes(query.trim().toLocaleLowerCase('vi'))));
 const curated=$derived(data.filter(r=>r.status==='published'&&(placementFilter==='all'||(placementFilter==='featured'?(r.featured_rank!==null):(r.featured_rank===null)))).sort((a,b)=>(a.featured_rank??Infinity)-(b.featured_rank??Infinity)||a.title.localeCompare(b.title,'vi')));
 let productIds=$derived(catalog.map(p=>p.id)),issues=$derived([...validDocument(draft,true,productIds,tags),...draft.blocks.flatMap((b,i)=>b.kind==='category'&&b.value!=='all'&&!resolveCategory(b.value,categories)?['Khối '+(i+1)+': Danh mục tham chiếu không còn khả dụng. Chọn danh mục khác.']:[])]),pickerProducts=$derived(catalog.filter(p=>p.name.toLocaleLowerCase('vi').includes(pickerQuery.toLocaleLowerCase('vi'))));
 function setError(e:unknown){error=e instanceof Error?e.message:'Không thể hoàn tất thao tác.';unauthorized=e instanceof ContentError&&(e.status===401||e.status===403);}
 function localTime(iso:string|null){if(!iso)return '';const d=new Date(iso);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);}
 function reset(s?:StaffItem){draft=s?documentOf(s):blank();currentId=s?.id??'new';revision=s?.revision??0;rank=s?.featured_rank??undefined;pubTime=localTime(s?.publish_at??null);offTime=localTime(s?.unpublish_at??null);action=null;removing=null;cancelSchedule=false;}
 function url(id:string,suffix=''){return '#/admin/content/'+encodeURIComponent(id)+suffix;}
 let epoch=0;
 async function load(){const ticket=++epoch;waiting=true;error='';unauthorized=false;
  try{const [a,b,c,t,opts]=await Promise.all([contentApi.inventory(),contentApi.public(),listCatalog(new AbortController().signal),contentApi.taxonomy(),contentApi.categories()]);if(ticket!==epoch)return;data=a;published=b;catalog=c;tags=t;categories=opts;}
  catch(e){if(ticket===epoch)setError(e);}finally{if(ticket===epoch)waiting=false;}}
 onMount(()=>{void load();return()=>{epoch++;};});
 $effect(()=>{if(waiting)return;const key=id;if(creating&&currentId!=='new')reset();else if(source&&currentId!==source.id)reset(source);else if(!key&&currentId)currentId='';});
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
  <a class="back" href="#/admin/content">← Kho nội dung</a>
  <div class="titlebar"><div><h1>Nội dung nổi bật</h1><p class="muted">Xếp thứ tự các mục đã xuất bản tại trang Ý tưởng. Mục có số nhỏ hơn sẽ hiển thị trước.</p></div></div>
  <label>Vị trí<select aria-label="Vị trí" bind:value={placementFilter}><option value="featured">Đang nổi bật</option><option value="available">Đã xuất bản, chưa nổi bật</option><option value="all">Tất cả đã xuất bản</option></select></label>
  <div class="table"><table><thead><tr><th>Nội dung</th><th>Vị trí</th><th>Thao tác</th></tr></thead><tbody>{#each curated as r (r.id)}<tr><td><a href={url(r.id)}>{r.title}</a></td><td><label><span class="grip-sr">Thứ tự {r.title}</span><input type="number" min="0" max="10000" step="1" value={placementRanks[r.id]??r.featured_rank??''} oninput={e=>placementRanks[r.id]=e.currentTarget.value===''?undefined:e.currentTarget.valueAsNumber}/></label></td><td><Button compact variant="secondary" disabled={working||!Number.isInteger(placementRanks[r.id])} onclick={()=>place(r,placementRanks[r.id]??null)}>Lưu vị trí</Button>{#if r.featured_rank!==null}<Button compact variant="ghost" disabled={working} onclick={()=>place(r,null)}>Bỏ nổi bật</Button>{/if}</td></tr>{/each}</tbody></table></div>
  {#if !curated.length}<p>Chưa có nội dung phù hợp.</p>{/if}
 {:else if !id}
  <div class="titlebar"><div><p class="kicker">GRIP / Quản trị</p><h1>Kho nội dung</h1><p class="muted">Quản lý bài viết, cẩm nang và bộ chủ đề.</p></div><div><a href={url('featured')}>Nội dung nổi bật</a> · <a class="primary" href={url('new')}>Tạo nội dung</a></div></div>
  <div class="filters"><Input label="Tìm theo tiêu đề hoặc slug" type="search" bind:value={query} placeholder="Tìm nội dung" />
   <label>Loại<select bind:value={typeFilter}><option value="">Tất cả</option>{#each Object.entries(kinds) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
   <label>Trạng thái<select bind:value={statusFilter}><option value="active">Đang quản lý</option><option value="">Tất cả</option>{#each Object.entries(statuses) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
   <label>Phân loại<select bind:value={tagFilter}><option value="">Tất cả</option>{#each tags as t}<option>{t}</option>{/each}</select></label>
  </div>
  <details class="taxonomy-settings"><summary>Quản lý phân loại</summary><p>Chủ đề đã duyệt: {tags.join(' · ')}</p><Input label="Tên phân loại mới" bind:value={tagName} maxlength={80}/><Button compact variant="secondary" disabled={working||!tagName.trim()} onclick={createTag}>Thêm phân loại</Button></details>
  <p class="muted" aria-live="polite">{visible.length} nội dung</p>
  {#if visible.length}<div class="table"><table><thead><tr><th>Tiêu đề</th><th>Loại</th><th>Trạng thái</th><th>Lịch</th><th>Cập nhật</th></tr></thead><tbody>
   {#each visible as row (row.id)}<tr><td><a href={url(row.id)}>{row.title}</a><small>{row.slug}</small></td><td>{kinds[row.kind]}</td><td><StatusBadge tone={row.status==='published'?'success':'neutral'}>{statuses[row.status]}</StatusBadge>{#if row.status==='published'&&row.has_draft_changes}<small>Có bản nháp mới</small>{/if}</td>
   <td>{[row.publish_at?'Đăng: '+new Date(row.publish_at).toLocaleString('vi-VN'):'',row.unpublish_at?'Gỡ: '+new Date(row.unpublish_at).toLocaleString('vi-VN'):''].filter(Boolean).join(' · ')||'—'}</td><td>{new Date(row.updated_at).toLocaleDateString('vi-VN')}</td></tr>{/each}
  </tbody></table></div>{:else}<p>Không tìm thấy nội dung phù hợp.</p>{/if}
 {:else if preview&&source}
  <a class="back" href={url(id)}>← Quay lại bản nháp</a><Reading doc={source} items={published} products={catalog} {categories} preview />
 {:else if editing&&(creating||source)}
  <a class="back" href="#/admin/content">← Kho nội dung</a>
  <div class="titlebar"><div><p class="kicker">{creating?'NỘI DUNG MỚI':statuses[source!.status]}</p><h1>{creating?'Tạo nội dung':source!.title}</h1></div>
  {#if source}<a href={url(id,'/preview')}>Xem trước bản đã lưu →</a>{/if}</div>
  <div class="editor"><section class="panel"><h2>Bản nháp</h2>
    <fieldset disabled={working||source?.status==='archived'}>
    <label>Loại nội dung<select bind:value={draft.kind}>{#each Object.entries(kinds) as [k,v]}<option value={k as Kind}>{v}</option>{/each}</select></label>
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
 .table{overflow-x:auto}table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:14px 10px;border-bottom:1px solid var(--line)}td a{font-weight:600}small{display:block;margin-top:4px}.back{color:var(--accent)}.editor{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,340px);gap:24px;align-items:start}.panel{background:var(--surface);border-radius:12px;padding:clamp(16px,2vw,28px)}fieldset{display:grid;gap:16px;border:0;padding:0;margin:16px 0;min-width:0}.tags{display:flex;flex-wrap:wrap;gap:6px 12px}.tags label{display:flex;align-items:center;gap:4px}.block,.confirm{padding:16px;border:1px solid var(--line);border-radius:8px}.block-head{margin-bottom:10px}.block-head button,.alert button{border:0;background:var(--subtle);border-radius:4px;margin:2px;padding:5px 9px}.inline{justify-content:flex-start;align-items:end}
 details{border-top:1px solid var(--line);padding-top:12px}summary{cursor:pointer;font-weight:550}details label{margin:12px 0}.rail fieldset{align-items:stretch}.alert,.validation{color:var(--danger)}.ok{color:var(--success)}.confirm{margin-top:16px}.alert,.ok,.confirm{background:var(--subtle);padding:12px}.confirm p{margin-top:0}
 @media(max-width:800px){.editor,.filters{grid-template-columns:1fr}.titlebar{align-items:flex-start;flex-wrap:wrap;gap:8px}.cms{padding-top:20px}}
</style>
