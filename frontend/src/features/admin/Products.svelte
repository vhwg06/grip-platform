<script lang="ts">
  import {onMount,untrack} from 'svelte';
  import Merchandising from './Merchandising.svelte';
  import StorefrontPreview from './StorefrontPreview.svelte';
  import MediaEditor from './MediaEditor.svelte';
  import TypedVariants from './TypedVariants.svelte';
  import FixedValues from './FixedValues.svelte';import {refs,type Ref} from './refs';
  import VariantBuilder from './VariantBuilder.svelte';
  import {Button,Input,StatusBadge} from '../../lib/foundation';
  import {blankDraft,filterProducts,makeCatalogRepository,missingForPublish,money,newVariant,slugify,statusLabel} from './catalog';
  import type {Product,ProductDraft,ProductStatus} from './catalog';
  import {ApiError,createAdminApi,type ApiProduct,type Readiness,type ReadinessIssue} from './adminApi';
  let {path,live=false,api,unauthorized=()=>{}}:{path:string,live?:boolean,api:ReturnType<typeof createAdminApi>,unauthorized?:()=>void}=$props();
  let categories=$state<Ref[]>([]);let mediaMutation=$state<{revision:number;media?:{id:string;path:string;alt:string;primary_image:boolean}[];previous_schema_revision?:number;schema_revision?:number}|null>(null);
  function galleryChanged(change:{revision:number;media?:{id:string;path:string;alt:string;primary_image:boolean}[];previous_schema_revision?:number;schema_revision?:number}){mediaMutation=change;void refreshTyped();}
  let readiness=$state<Readiness|null>(null),readinessMap=$state<Record<string,Readiness>>({}),readinessError=$state(''),readinessBusy=$state(false);let readinessSeq=0;
  const issueTitles:Record<string,string>={MISSING_NAME:'Tên sản phẩm',INVALID_CATEGORY:'Danh mục',INVALID_FIXED_ATTRIBUTE:'Thuộc tính cố định',ATTRIBUTE_SCOPE_CONFLICT:'Phạm vi thuộc tính',INVALID_VARIANT_DIMENSION:'Nhóm tùy chọn',MISSING_PRIMARY_MEDIA:'Ảnh chính',NO_SALE_READY_VARIANT:'Phiên bản sẵn sàng bán',DEFAULT_VARIANT_REQUIRED:'Phiên bản mặc định',DEFAULT_VARIANT_NOT_SALE_READY:'Phiên bản mặc định',VARIANT_COMBINATION_WARNING:'Số tổ hợp'};
  const targets:Record<string,string>={overview:'product-overview',variants:'product-variants','default-variant':'product-default',media:'product-media','fixed-values':'product-fixed-values'};
  function repair(issue:ReadinessIssue){const target=issue.section==='default-variant'&&live&&typedRevision>0?'product-variants':targets[issue.section];const el=document.getElementById(target||'product-overview');if(el){el.scrollIntoView({block:'start',behavior:'instant'});(el.querySelector<HTMLElement>('input,select,button,textarea')||el).focus({preventScroll:true});}}
  async function refreshReadiness(id:string){if(!live||!id||id==='new')return;const n=++readinessSeq;readinessBusy=true;readinessError='';try{const v=await api.readiness(id);if(n===readinessSeq&&editId===id)readiness=v;}catch(e){if(n===readinessSeq){readiness=null;readinessError=(e as Error).message;}}finally{if(n===readinessSeq)readinessBusy=false;}}
  let rows=$state<Product[]>([]),busy=$state(false),loading=$state(true),error=$state(''),notice=$state('');
  let q=$state(''),status=$state(''),selected=$state<string[]>([]),bulk=$state<number|undefined>(),confirmRemove=$state(false),preview=$state(false);
  let draft=$state<ProductDraft>(blankDraft()),rev=$state(0),basePrice=$state(0),baseStock=$state(0),savedImage=$state<string|undefined>(),typedRevision=$state(0),typedKnown=$state(false);
  let editId=$derived(path.split('?')[0].replace(/\/$/,'').split('/')[3]||'');
  let creating=$derived(editId==='new'),notFound=$state(false);
  let filtered=$derived(filterProducts(rows,q,status));
  let store:ReturnType<typeof makeCatalogRepository>;
  let initialised=$state(false),loadSeq=0;
  const statuses:ProductStatus[]=['draft','published','archived'];
  onMount(()=>{try{store=makeCatalogRepository(window.localStorage);}catch{store=makeCatalogRepository();} initialised=true;});
  function showError(e:unknown){if(e instanceof ApiError && e.status===401){unauthorized();return;}error=e instanceof Error?e.message:'Không thể hoàn tất thao tác.';}
  async function load(id:string){
    const seq=++loadSeq; ++readinessSeq;mediaMutation=null;readiness=null;readinessMap={};readinessError='';readinessBusy=false;typedKnown=false;typedRevision=0;loading=true;error='';notFound=false;confirmRemove=false;preview=false;selected=[];bulk=undefined;
    try{
      const result:Product[]=live?await api.products():store.list();
      if(live&&id){const cat=await refs();if(seq!==loadSeq)return;categories=cat.filter(x=>x.kind==='category');}
      if(seq!==loadSeq)return;
      rows=result;
      if(live&&!id){try{const all=await api.readinessList();if(seq===loadSeq)readinessMap=all;}catch(e){if(seq===loadSeq)readinessError=(e as Error).message;}}
      if(live&&id&&id!=='new')await refreshReadiness(id);
      if(seq!==loadSeq)return;
      const p=result.find(x=>x.id===id);
      if(id==='new'){draft=blankDraft();rev=0;basePrice=0;baseStock=0;savedImage=undefined;}
      else if(id && p){const {id:_id,revision,...v}=p;draft={...structuredClone(v),measurements:v.measurements??'',warranty:v.warranty??'',defaultVariantId:v.defaultVariantId??'',variants:v.variants.map(x=>({...x,finish:x.finish??'',size:x.size??'',pack:x.pack??''}))};rev=revision;const full=p as ApiProduct;basePrice=full.basePrice??p.variants[0]?.price??0;baseStock=full.baseStock??p.variants.reduce((n,it)=>n+it.stock,0);savedImage=full.image;}
      else if(id)notFound=true;
    } catch(e){if(seq===loadSeq)showError(e);}finally{if(seq===loadSeq)loading=false;}
  }
  $effect(()=>{const id=editId,go=initialised;if(go)untrack(()=>{void load(id);});});
  async function save(nextStatus?:ProductStatus){
    if(busy)return;busy=true;error='';notice='';
    try{
      const d=structuredClone($state.snapshot(draft));
      if(nextStatus)d.status=nextStatus;
      if(!d.name.trim()&&(!live||draft.status!=='draft'||!d.slug.trim()))throw new Error('Nhập tên sản phẩm hoặc đường dẫn riêng cho bản nháp.');
      d.slug=slugify(d.slug||d.name); if(!d.slug)throw new Error('Kiểm tra đường dẫn sản phẩm.');
      const missing=missingForPublish(d);if(!live && d.status==='published'&&missing.length)throw new Error('Chưa thể đăng bán: cần '+missing.join(', ')+'.');
      const id=creating?undefined:editId;
      const saved=live?await api.save(d,id,basePrice,baseStock,savedImage,rev,typedRevision>0):store.save(d,id,rev);
      notice='Đã lưu '+saved.name+'.';
      if(creating)location.hash='/admin/products/'+encodeURIComponent(saved.id);else await load(editId);
    }catch(e){if(e instanceof ApiError&&e.readiness){readiness=e.readiness;confirmRemove=false;error='PRODUCT_NOT_PUBLISHABLE · Sản phẩm chưa đủ điều kiện đăng bán.';}else{showError(e);confirmRemove=false;}}finally{busy=false;}
  }
  async function refreshTyped(){try{const fresh=(await api.products()).find(x=>x.id===editId);if(fresh){rev=fresh.revision;draft.defaultVariantId=fresh.defaultVariantId??'';draft.variants=fresh.variants;basePrice=fresh.basePrice;baseStock=fresh.baseStock;savedImage=fresh.image;await refreshReadiness(editId);}}catch(e){showError(e);}}
  async function readImage(e:Event){const file=(e.currentTarget as HTMLInputElement).files?.[0];if(!file)return;
    if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>850000){error='Chọn ảnh PNG, JPEG hoặc WebP dưới 850 KB cho bản demo.';return;}
    const data=await new Promise<string>((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(String(reader.result));reader.onerror=()=>no(Error('Không đọc được ảnh.'));reader.readAsDataURL(file);});draft.primaryImage=data;
  }
  function applyBulk(){if(typeof bulk!=='number'||!Number.isSafeInteger(bulk)||bulk<0){error='Nhập giá là số nguyên không âm.';return;}draft.variants=draft.variants.map(v=>selected.includes(v.id)?{...v,price:bulk!}:v);error='';selected=[];bulk=undefined;}
</script>
<div class="admin-page" data-design-reference={editId?(creating?'748:1897':'743:1257'):'742:1206'}>
  {#if notice}<p class="success-msg" role="status">{notice}</p>{/if}
  {#if error}<div class="error-msg" role="alert">{error} <button class="textlink" onclick={()=>load(editId)}>Tải lại</button></div>{/if}
  {#if loading}<p role="status">Đang tải sản phẩm…</p>
  {:else if notFound}<h1>Không tìm thấy sản phẩm</h1><a href="#/admin/products">Về danh sách sản phẩm</a>
  {:else if !editId}
    <div class="page-head"><div><h1>Sản phẩm</h1><p class="muted">Quản lý sản phẩm, phiên bản và trạng thái đăng bán.</p></div><a class="action" href="#/admin/products/new">Thêm sản phẩm</a></div>
    <div class="filter-bar">
      <Input label="Tìm sản phẩm" hideLabel type="search" placeholder="Tìm tên, đường dẫn, SKU…" bind:value={q}/>
      <label class="compact-label"><span class="grip-sr">Lọc trạng thái</span><select bind:value={status}><option value="">Tất cả trạng thái</option>{#each statuses as s}<option value={s}>{statusLabel[s]}</option>{/each}</select></label>
      <span class="count" aria-live="polite">{filtered.length} sản phẩm</span>
    </div>
    <div class="product-table" role="region" aria-label="Danh sách sản phẩm">
      <div class="table-labels" aria-hidden="true"><span>Sản phẩm</span><span>Danh mục</span><span>Phiên bản</span><span>Trạng thái</span><span></span></div>
      {#each filtered as p (p.id)}
        <article class="product-row"><div><a class="row-name" href={'#/admin/products/'+encodeURIComponent(p.id)}>{p.name||'Bản nháp chưa có tên'}</a><small>{p.slug}</small></div><span class="cell">{p.category||'Chưa phân loại'}</span>
          <span class="cell">{p.variants.length} phiên bản</span><div><StatusBadge tone={p.status==='published'?'success':p.status==='draft'?'accent':'neutral'}>{statusLabel[p.status]}</StatusBadge>
          {#if p.status==='draft'}<small>{#if live}{#if readinessMap[p.id]}{readinessMap[p.id].ready?'Sẵn sàng đăng bán':'Chưa sẵn sàng'} · {readinessMap[p.id].passed_count}/{readinessMap[p.id].total_count} đạt{#if readinessMap[p.id].blockers.length} · {readinessMap[p.id].blockers.length} mục cần xử lý{/if}{:else}Chưa có kết quả kiểm tra{/if}{:else}{missingForPublish(p).length?'Chưa sẵn sàng':'Sẵn sàng đăng bán'}{/if}</small>{/if}</div>
          <a class="textlink open" href={'#/admin/products/'+encodeURIComponent(p.id)}>Mở sản phẩm<span aria-hidden="true"> →</span></a></article>
      {:else}<div class="empty"><h2>Không tìm thấy sản phẩm</h2><p>Thử từ khóa khác hoặc bỏ bộ lọc.</p><Button variant="secondary" compact onclick={()=>{q='';status='';}}>Xóa bộ lọc</Button></div>{/each}
    </div>
    <nav class="related" aria-label="Quản trị liên quan"><a href="#/admin/references">Danh mục & thuộc tính</a><a href="#/admin/promotions">Khuyến mãi</a><a href="#/admin/business">Giải pháp doanh nghiệp</a><a href="#/admin/orders">Đơn hàng</a><a href="#/admin/aftersales">Hậu mãi</a><a href="#/admin/reviews">Đánh giá</a><a href="#/admin/customers">Khách hàng</a><a href="#/admin/access">Quyền truy cập</a><a href="#/admin/content">Nội dung</a><a href="#/admin/checkout">Tra cứu checkout</a><a href="#/admin/membership">Hồ sơ doanh nghiệp</a></nav>
  {:else}
    <a class="back" href="#/admin/products">← Sản phẩm</a>
    <div class="page-head"><div><h1>{creating?'Thêm sản phẩm':draft.name||'Bản nháp chưa có tên'}</h1><p class="muted">{creating?'Tạo bản nháp, sau đó thêm phiên bản.':'Không gian làm việc sản phẩm'}</p></div><StatusBadge tone={draft.status==='published'?'success':'accent'}>{statusLabel[draft.status]}</StatusBadge></div>
    <form onsubmit={(e)=>{e.preventDefault();void save();}}>
      <div class="editor-grid"><div class="panels">
        <section id="product-overview" class="panel" tabindex="-1"><h2>Thông tin cơ bản</h2><div class="form-grid">
          <Input label="Tên sản phẩm" required={!live||draft.status!=='draft'} maxlength={160} bind:value={draft.name}/>{#if live&&draft.status==='draft'}<p class="muted">Có thể lưu bản nháp chưa có tên nếu nhập đường dẫn riêng và chọn danh mục đang hoạt động.</p>{/if}{#if live}<label>Danh mục<select bind:value={draft.category}><option value="">Chọn danh mục</option>{#each categories.filter(c=>c.active||c.name===draft.category) as c}<option value={c.name}>{c.name}{c.active?'':' · ngừng dùng'}</option>{/each}</select></label>{:else}<Input label="Danh mục" bind:value={draft.category}/>{/if}
          <Input label="Đường dẫn" placeholder={slugify(draft.name)} readonly={!creating && draft.status!=='draft'} bind:value={draft.slug}/>
          <label class="span-two">Mô tả<textarea rows="3" bind:value={draft.description}></textarea></label>
          {#if live}<label class="span-two">Tóm tắt bảo hành<textarea rows="3" maxlength="2000" bind:value={draft.warranty} disabled={draft.status==='archived'}></textarea><small>Nội dung bảo hành của sản phẩm (không bắt buộc), không phải yêu cầu bảo hành sau mua.</small></label>{/if}
        </div></section>
        {#if !creating&&live}<Merchandising id={editId} disabled={draft.status==='archived'} onChange={refreshTyped}/><div id="product-variants" tabindex="-1"><TypedVariants id={editId} {mediaMutation} defaultId={draft.defaultVariantId} disabled={draft.status==='archived'} legacyCount={draft.variants.length} onSchema={(n)=>{typedRevision=n;typedKnown=true;void refreshReadiness(editId);}} onChange={refreshTyped}/></div>{/if}
        {#if !creating&&(!live||(typedKnown&&typedRevision===0))}
        <section class="panel"><div class="panel-head"><div><h2>Phiên bản</h2><p class="muted">{draft.variants.length} phiên bản</p></div>{#if live}<Button compact variant="secondary" onclick={()=>draft.variants=[...draft.variants,newVariant()]}>Thêm phiên bản</Button>{/if}</div>
          {#if !live}<VariantBuilder bind:draft/>{/if}
          {#if selected.length}<div class="bulk"><strong>Đã chọn {selected.length}</strong><label>Giá mới (₫) <input type="number" min="0" step="1" bind:value={bulk}/></label><Button compact variant="secondary" onclick={applyBulk}>Áp dụng giá</Button></div>{/if}
          {#each draft.variants as v,i (v.id)}<fieldset class="variant"><legend>{v.label||'Phiên bản '+(i+1)}</legend>
            <label class="check"><input type="checkbox" bind:group={selected} value={v.id}/> Chọn</label>
            <div class="form-grid"><Input label="Tên phiên bản" required bind:value={v.label}/><Input label="SKU" required bind:value={v.sku}/>
            <label>Giá bán (₫)<input type="number" min="0" step="1" required bind:value={v.price}/></label>{#if live}<Input label="Hoàn thiện" bind:value={v.finish}/><Input label="Kích thước" bind:value={v.size}/><Input label="Quy cách bán" bind:value={v.pack}/>{:else}<label>Trạng thái phiên bản<select bind:value={v.active}><option value={false}>Chưa kích hoạt</option><option value={true}>Hoạt động</option></select></label>{/if}</div>
            <button type="button" class="textlink danger" onclick={()=>{selected=selected.filter(id=>id!==v.id);draft.variants=draft.variants.filter(x=>x.id!==v.id);}}>Bỏ phiên bản</button>
          </fieldset>{:else}<p class="muted">Chưa có phiên bản. Thêm phiên bản để thiết lập giá bán.</p>{/each}
        </section>
        {/if}
        {#if live}<section id="product-media" class="panel" tabindex="-1"><h2>Ảnh chính</h2><label>Đường dẫn ảnh nội bộ<input type="text" value={savedImage||''} oninput={(e)=>savedImage=e.currentTarget.value||undefined}/></label>{#if savedImage&&savedImage.startsWith('/')&&!savedImage.startsWith('//')}<img class="media-thumb" src={savedImage} alt="Ảnh sản phẩm"/>{/if}</section>{/if}
        {#if !creating&&live}<MediaEditor id={editId} disabled={draft.status==='archived'} onChange={galleryChanged}/>{/if}
        {#if !creating && live}<div id="product-fixed-values" tabindex="-1"><FixedValues id={editId} readOnly={draft.status==='archived'} revision={rev} onChange={refreshTyped}/></div>{/if}
        {#if !creating && !live}<section class="panel"><h2>Ảnh & thông tin sản phẩm</h2><label>Ảnh chính<input type="file" accept="image/png,image/jpeg,image/webp" onchange={readImage}/></label>{#if draft.primaryImage}<img class="media-thumb" src={draft.primaryImage} alt={'Ảnh chính '+draft.name}/>{/if}<div class="form-grid"><Input label="Kích thước" bind:value={draft.measurements}/><Input label="Tóm tắt bảo hành" bind:value={draft.warranty}/></div></section>{/if}
        {#if live&&typedRevision===0}<section class="panel"><h2>Thông tin từ dịch vụ thương mại</h2><p class="muted">Giá và tồn kho tổng của API hiện tại, không phải thuộc tính Catalog.</p><div class="form-grid"><label>Giá cơ sở (₫)<input type="number" min="0" step="1" bind:value={basePrice}/></label><label>Tồn kho tổng<input type="number" min="0" step="1" bind:value={baseStock}/></label></div></section>{/if}
      </div>
      <aside class="rail"><section id="product-default" class="panel" tabindex="-1"><h2>Đăng bán</h2>
        <p>{statusLabel[draft.status]}</p>
        {#if !creating&&(!live||typedRevision===0)}<label>Phiên bản mặc định<select bind:value={draft.defaultVariantId}><option value="">Chưa chọn</option>{#each draft.variants as v}<option value={v.id}>{v.label}</option>{/each}</select></label>
        <p class="muted">{live?'Lưu thay đổi để kiểm tra điều kiện đăng bán.':missingForPublish(draft).length?'Còn thiếu: '+missingForPublish(draft).join(', '):'Đã đủ thông tin để đăng bán.'}</p>{/if}
        <div class="actions"><Button type="submit" disabled={busy || draft.status==='archived'||live&&!creating&&!typedKnown}>{busy?'Đang lưu…':creating?'Tạo bản nháp':'Lưu thay đổi'}</Button>
        {#if !creating}<Button variant="secondary" onclick={()=>preview=!preview}>{preview?'Đóng xem trước':'Xem trước'}</Button>{/if}</div>
        {#if preview&&live}<StorefrontPreview id={editId} close={()=>preview=false}/>{:else if preview}<div class="preview"><b>{draft.name}</b><p>{draft.category}</p>{#each draft.variants as v}<p>{v.label} · {money(v.price)}</p>{/each}</div>{/if}
      </section>{#if live&&!creating&&draft.status==='draft'}<section class="panel publish-readiness" data-design-reference="744:1504 790:93" aria-label="Điều kiện đăng bán"><h2>Điều kiện đăng bán</h2>
        {#if readinessBusy&&!readiness}<p role="status">Đang kiểm tra…</p>{:else if readinessError}<p role="alert" class="error-msg">{readinessError}</p><Button compact variant="secondary" onclick={()=>refreshReadiness(editId)}>Kiểm tra lại</Button>
        {:else if readiness}<StatusBadge tone={readiness.ready?'success':'neutral'}>{readiness.ready?'Sẵn sàng đăng bán':'Chưa sẵn sàng đăng bán'}</StatusBadge>
        <p><strong>{readiness.passed_count}/{readiness.total_count} điều kiện đạt</strong> · {readiness.blockers.length} mục cần xử lý</p>
        {#if readiness.blockers.length}<h3>Các mục cần hoàn thiện</h3><ol class="readiness-issues">{#each readiness.blockers as issue (issue.code)}<li><strong>{issueTitles[issue.code]||issue.section}</strong><p>{issue.message}</p><small>{issue.code}</small><button type="button" class="textlink" aria-label={'Sửa '+(issueTitles[issue.code]||issue.section)} onclick={()=>repair(issue)}>Đi đến mục cần sửa</button></li>{/each}</ol>{/if}
        {#if readiness.warnings.length}<h3>Lưu ý</h3>{#each readiness.warnings as warning}<p>{warning.message} <small>{warning.code}</small></p>{/each}{/if}
        <p class="muted">Kết quả tính lại từ bản đã lưu. Hoàn thiện các mục, lưu thay đổi, rồi đăng bán.</p><Button compact variant="secondary" disabled={readinessBusy} onclick={()=>refreshReadiness(editId)}>Kiểm tra lại</Button>
        {/if}</section>{/if}
      {#if !creating && draft.status!=='archived'}<section class="panel"><h2>Vòng đời</h2>
        <p class="muted">{draft.status==='draft'?'Đăng bán chỉ khi đủ điều kiện.':'Ngừng kinh doanh là trạng thái cuối cùng.'}</p>
        <Button compact variant="secondary" disabled={busy || live&&!typedKnown || (draft.status==='draft' && (live?readinessBusy||!readiness?.ready:missingForPublish(draft).length>0))} onclick={()=>confirmRemove=true}>{draft.status==='draft'?'Đăng bán':'Ngừng kinh doanh'}</Button>
        {#if confirmRemove}<p>Xác nhận chuyển trạng thái sản phẩm?</p><div class="actions"><Button compact variant="secondary" onclick={()=>confirmRemove=false}>Hủy</Button><Button compact disabled={busy} onclick={()=>save(draft.status==='draft'?'published':'archived')}>Xác nhận</Button></div>{/if}</section>{/if}</aside></div>
    </form>
  {/if}
</div>
