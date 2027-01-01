<script lang="ts">
  import {onMount,onDestroy,untrack,tick} from 'svelte';
  import {defaultReplacementParentReadCurrent,defaultReplacementParentReadback,type DefaultReplacementParentRequest,type DefaultReplacementParentReadback} from './defaultVariantReplacement';
  import Merchandising from './Merchandising.svelte';
  import StorefrontPreview from './StorefrontPreview.svelte';
  import CatalogScopeSummary from './CatalogScopeSummary.svelte';
  import CatalogReadiness from './CatalogReadiness.svelte';import CatalogLifecycle from './CatalogLifecycle.svelte';
  import MediaEditor from './MediaEditor.svelte';
  import TypedVariants from './TypedVariants.svelte';
  import FixedValues from './FixedValues.svelte';import MeasurementsEditor from './MeasurementsEditor.svelte';import type {MeasurementParentRequest} from './overallLength';import {refs,type Ref} from './refs';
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
  async function repair(issue:ReadinessIssue){workspaceMode='editor';await tick();const target=issue.section==='default-variant'&&live&&typedRevision>0?'product-variants':targets[issue.section];const el=document.getElementById(target||'product-overview');if(el){const details=el.querySelector('details');if(details&&issue.section==='fixed-values')details.open=true;el.scrollIntoView({block:'start',behavior:'instant'});(el.querySelector<HTMLElement>('input,select,button,textarea')||el).focus({preventScroll:true});}}
  async function refreshReadiness(id:string){if(!live||!id||id==='new')return;const n=++readinessSeq;readinessBusy=true;readinessError='';try{const v=await api.readiness(id);if(n===readinessSeq&&editId===id)readiness=v;}catch(e){if(n===readinessSeq){readiness=null;readinessError=(e as Error).message;}}finally{if(n===readinessSeq)readinessBusy=false;}}
  let rows=$state<Product[]>([]),busy=$state(false),loading=$state(true),error=$state(''),notice=$state(''),measurementModalActive=$state(false),measurementParentBlocked=$state(false),measurementBlockOwner=$state('');
  let workspaceMode=$state<'editor'|'readiness'|'lifecycle'>('editor');
  let q=$state(''),status=$state(''),selected=$state<string[]>([]),bulk=$state<number|undefined>(),confirmRemove=$state(false),preview=$state(false);
  let draft=$state<ProductDraft>(blankDraft()),rev=$state(0),basePrice=$state(0),baseStock=$state(0),savedImage=$state<string|undefined>(),typedRevision=$state(0),typedKnown=$state(false);
  let editId=$derived(path.split('?')[0].replace(/\/$/,'').split('/')[3]||'');
  let creating=$derived(editId==='new'),notFound=$state(false);
  let filtered=$derived(filterProducts(rows,q,status));
  let store:ReturnType<typeof makeCatalogRepository>;
  let initialised=$state(false),loadSeq=0,typedRefreshSeq=0,productAlive=true;
  const statuses:ProductStatus[]=['draft','published','archived'];
  onMount(()=>{try{store=makeCatalogRepository(window.localStorage);}catch{store=makeCatalogRepository();} initialised=true;});
  onDestroy(()=>{productAlive=false;typedRefreshSeq++;});
  function showError(e:unknown){if(e instanceof ApiError && e.status===401){unauthorized();return;}error=e instanceof Error?e.message:'Không thể hoàn tất thao tác.';}
  async function load(id:string,keepEditor=false){
    const seq=++loadSeq,keepMeasurementBlock=measurementParentBlocked&&measurementBlockOwner===id; ++readinessSeq;mediaMutation=null;readiness=null;readinessMap={};readinessError='';readinessBusy=false;typedKnown=false;typedRevision=0;loading=true;error='';notFound=false;confirmRemove=false;preview=false;selected=[];bulk=undefined;measurementModalActive=false;
    // A failed explicit reload is not reconciliation. Retain the block for
    // this object until a successful authoritative product load.
    measurementParentBlocked=keepMeasurementBlock;if(!keepMeasurementBlock)measurementBlockOwner='';
    try{
      const result:Product[]=live?await api.products():store.list();
      if(live&&id){const cat=await refs();if(seq!==loadSeq)return;categories=cat.filter(x=>x.kind==='category');}
      if(seq!==loadSeq)return;
      rows=result;
      if(live&&!id){try{const all=await api.readinessList();if(seq===loadSeq)readinessMap=all;}catch(e){if(seq===loadSeq)readinessError=(e as Error).message;}}
      if(live&&id&&id!=='new')await refreshReadiness(id);
      if(seq!==loadSeq)return;
      const p=result.find(x=>x.id===id);
      if(id==='new'){workspaceMode='editor';draft=blankDraft();rev=0;basePrice=0;baseStock=0;savedImage=undefined;}
      else if(id && p){workspaceMode=live&&!keepEditor&&p.status!=='draft'?'lifecycle':'editor';const {id:_id,revision,...v}=p;draft={...structuredClone(v),measurements:v.measurements??'',warranty:v.warranty??'',defaultVariantId:v.defaultVariantId??'',variants:v.variants.map(x=>({...x,finish:x.finish??'',size:x.size??'',pack:x.pack??''}))};rev=revision;const full=p as ApiProduct;basePrice=full.basePrice??p.variants[0]?.price??0;baseStock=full.baseStock??p.variants.reduce((n,it)=>n+it.stock,0);savedImage=full.image;}
      else if(id)notFound=true;
      measurementParentBlocked=false;measurementBlockOwner='';
    } catch(e){if(seq===loadSeq)showError(e);}finally{if(seq===loadSeq)loading=false;}
  }
  $effect(()=>{const id=editId,go=initialised;if(go)untrack(()=>{void load(id);});});
  async function save(nextStatus?:ProductStatus){
    if(busy||measurementModalActive||measurementParentBlocked)return;
    const owner={path,id:editId,creating,loadSequence:loadSeq,keepEditor:!nextStatus&&draft.status==='published'};
    const current=()=>productAlive&&path===owner.path&&editId===owner.id&&loadSeq===owner.loadSequence;
    busy=true;error='';notice='';
    try{
      const d=structuredClone($state.snapshot(draft));
      if(nextStatus)d.status=nextStatus;
      if(!d.name.trim()&&(!live||draft.status!=='draft'||!d.slug.trim()))throw new Error('Nhập tên sản phẩm hoặc đường dẫn riêng cho bản nháp.');
      d.slug=slugify(d.slug||d.name); if(!d.slug)throw new Error('Kiểm tra đường dẫn sản phẩm.');
      const missing=missingForPublish(d);if(!live && d.status==='published'&&missing.length)throw new Error('Chưa thể đăng bán: cần '+missing.join(', ')+'.');
      const id=owner.creating?undefined:owner.id;
      const saved=live?await api.save(d,id,basePrice,baseStock,savedImage,rev,typedRevision>0):store.save(d,id,rev);
      // The write belongs to the visit that dispatched it, even if the
      // editor has since opened another product or revisited the same route.
      if(!current())return;
      notice='Đã lưu '+saved.name+'.';
      if(owner.creating)location.hash='/admin/products/'+encodeURIComponent(saved.id);else await load(owner.id,owner.keepEditor);
    }catch(e){if(current()){if(e instanceof ApiError&&e.readiness){readiness=e.readiness;confirmRemove=false;error='PRODUCT_NOT_PUBLISHABLE · Sản phẩm chưa đủ điều kiện đăng bán.';}else{showError(e);confirmRemove=false;}}}finally{if(productAlive)busy=false;}
  }
  function refreshTyped():Promise<void>;
  function refreshTyped(request:DefaultReplacementParentRequest):Promise<DefaultReplacementParentReadback|void>;
  async function refreshTyped(request?:DefaultReplacementParentRequest):Promise<DefaultReplacementParentReadback|void>{
    const read=++typedRefreshSeq;
    if(request){
      // The atomic replacement needs the actual returned default ID from its
      // existing parent read, not a late editId lookup or incidental prop.
      const scope={productId:editId,loadSequence:loadSeq,refreshSequence:read};
      const context=()=>({productId:editId,loadSequence:loadSeq,refreshSequence:typedRefreshSeq,alive:productAlive,live,loading});
      if(request.productId!==scope.productId||!defaultReplacementParentReadCurrent(scope,context()))return;
      try{
        const fresh=(await api.products()).find(x=>x.id===scope.productId);
        const result=defaultReplacementParentReadback(request,scope,context(),fresh);
        if(!result||!fresh)return;
        if(!measurementParentBlocked)rev=fresh.revision;draft.defaultVariantId=fresh.defaultVariantId??'';draft.variants=fresh.variants;basePrice=fresh.basePrice;baseStock=fresh.baseStock;savedImage=fresh.image;await refreshReadiness(scope.productId);
        if(defaultReplacementParentReadCurrent(scope,context()))return result;
      }catch(e){if(defaultReplacementParentReadCurrent(scope,context()))showError(e);}
      return;
    }
    const scope={productId:editId,loadSequence:loadSeq,refreshSequence:read};
    const context=()=>({productId:editId,loadSequence:loadSeq,refreshSequence:typedRefreshSeq,alive:productAlive,live,loading});
    try{const fresh=(await api.products()).find(x=>x.id===scope.productId);if(fresh&&defaultReplacementParentReadCurrent(scope,context())){if(!measurementParentBlocked)rev=fresh.revision;draft.defaultVariantId=fresh.defaultVariantId??'';draft.variants=fresh.variants;basePrice=fresh.basePrice;baseStock=fresh.baseStock;savedImage=fresh.image;await refreshReadiness(scope.productId);}}catch(e){if(defaultReplacementParentReadCurrent(scope,context()))showError(e);}
  }
  // A separate measurement command must not save or discard staged product
  // fields. Only advance the parent revision from an exact fresh parent read.
  // If another actor changed the previous parent revision, never silently
  // rebase unsaved product fields over changed canonical metadata.
  async function refreshMeasurementParent(request:MeasurementParentRequest):Promise<boolean>{
    const scope={productId:editId,loadSequence:loadSeq,refreshSequence:++typedRefreshSeq};
    const context=()=>({productId:editId,loadSequence:loadSeq,refreshSequence:typedRefreshSeq,alive:productAlive,live,loading});
    const current=()=>request.productId===scope.productId&&defaultReplacementParentReadCurrent(scope,context());
    if(!current())return false;measurementParentBlocked=true;measurementBlockOwner=scope.productId;
    try{
      const fresh=(await api.products()).find(x=>x.id===scope.productId);
      if(!current()||!fresh||fresh.revision!==request.revision)return false;
      const baseline=rows.find(x=>x.id===scope.productId) as ApiProduct|undefined;
      const metadata=(p:ApiProduct)=>[p.name,p.slug,p.category,p.description,p.warranty,p.status];
      const saved=(p:ApiProduct)=>[metadata(p),p.defaultVariantId,p.basePrice,p.baseStock,p.image,p.variants];
      const ownedWrite=request.confirmedWrite&&rev===request.previousRevision&&request.revision===request.previousRevision+1;
      if(!baseline||JSON.stringify(metadata(baseline))!==JSON.stringify(metadata(fresh)))return false;
      if(!ownedWrite&&JSON.stringify(saved(baseline))!==JSON.stringify(saved(fresh)))return false;
      rev=fresh.revision;rows=rows.map(x=>x.id===scope.productId?fresh:x);
      await refreshReadiness(scope.productId);
      if(!current()||rev!==request.revision)return false;measurementParentBlocked=false;measurementBlockOwner='';return true;
    }catch(e){if(current())showError(e);return false;}
  }
  async function togglePreview(){preview=!preview;await tick();if(preview){window.scrollTo({top:0,behavior:'instant'});document.getElementById('preview-heading')?.focus({preventScroll:true});}else{const trigger=workspaceMode==='lifecycle'?'lifecycle-preview-trigger':workspaceMode==='editor'?'product-preview-trigger':'readiness-heading';document.getElementById(trigger)?.focus({preventScroll:true});}}
  async function showReadiness(){workspaceMode='readiness';confirmRemove=false;await tick();window.scrollTo({top:0,behavior:'instant'});document.getElementById('readiness-heading')?.focus({preventScroll:true});await refreshReadiness(editId);}
  async function showEditor(){workspaceMode='editor';confirmRemove=false;await tick();window.scrollTo({top:0,behavior:'instant'});document.getElementById('workspace-heading')?.focus({preventScroll:true});}
  let canPublish=$derived(!busy&&!measurementParentBlocked&&(!live||typedKnown&&!readinessBusy&&!!readiness?.ready)&&draft.status==='draft');
  async function readImage(e:Event){const file=(e.currentTarget as HTMLInputElement).files?.[0];if(!file)return;
    if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>850000){error='Chọn ảnh PNG, JPEG hoặc WebP dưới 850 KB cho bản demo.';return;}
    const data=await new Promise<string>((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(String(reader.result));reader.onerror=()=>no(Error('Không đọc được ảnh.'));reader.readAsDataURL(file);});draft.primaryImage=data;
  }
  function applyBulk(){if(typeof bulk!=='number'||!Number.isSafeInteger(bulk)||bulk<0){error='Nhập giá là số nguyên không âm.';return;}draft.variants=draft.variants.map(v=>selected.includes(v.id)?{...v,price:bulk!}:v);error='';selected=[];bulk=undefined;}
</script>
<div class={["admin-page","catalog-admin",editId?"catalog-workspace":"catalog-list"]} data-design-reference={editId?(creating?'748:1897':'743:1257'):'742:1206'}>
  {#if notice&&!editId}<p class="success-msg" role="status">{notice}</p>{/if}
  {#if error}<div class="error-msg" role="alert">{error} <button class="textlink" onclick={()=>load(editId)}>Tải lại</button></div>{/if}
  {#if measurementParentBlocked&&!loading}<div class="error-msg" role="alert">Chưa xác nhận phiên bản thông tin sản phẩm. Các chỉnh sửa đang nhập chưa được lưu. Tải lại sản phẩm sẽ bỏ chỉnh sửa chưa lưu. <button type="button" class="textlink" onclick={()=>load(editId,true)}>Tải lại sản phẩm và bỏ chỉnh sửa chưa lưu</button></div>{/if}
  {#if loading}<p role="status">Đang tải sản phẩm…</p>
  {:else if notFound}<h1>Không tìm thấy sản phẩm</h1><a href="#/admin/products">Về danh sách sản phẩm</a>
  {:else if !editId}
    <div class="page-head"><div><h1>Sản phẩm</h1><p class="muted">Tạo, chỉnh sửa và đưa sản phẩm lên cửa hàng.</p></div><a class="action" href="#/admin/products/new">Thêm sản phẩm</a></div>
    <div class="filter-bar">
      <Input label="Tìm sản phẩm" hideLabel type="search" placeholder="Tìm tên, đường dẫn, SKU…" bind:value={q}/>
      <label class="compact-label"><span class="grip-sr">Lọc trạng thái</span><select bind:value={status}><option value="">Tất cả trạng thái</option>{#each statuses as s}<option value={s}>{statusLabel[s]}</option>{/each}</select></label>
      <span class="count" aria-live="polite">{filtered.length} sản phẩm</span>
    </div>
    <div class="product-table" role="region" aria-label="Danh sách sản phẩm">
      <div class="table-labels" aria-hidden="true"><span>Sản phẩm</span><span>Danh mục</span><span>Phiên bản</span><span>Trạng thái</span><span></span></div>
      {#each filtered as p (p.id)}
        <article class="product-row"><div class="product-name"><a class="row-name" href={'#/admin/products/'+encodeURIComponent(p.id)}>{p.name||'Bản nháp chưa có tên'}</a><small>{p.slug}</small></div><span class="cell product-category">{p.category||'Chưa phân loại'}</span>
          <span class="cell product-count">{p.variants.length} phiên bản</span><div class="product-state"><div class="product-badge"><StatusBadge tone={p.status==='published'?'success':p.status==='draft'?'accent':'neutral'}>{statusLabel[p.status]}</StatusBadge></div>
          {#if p.status==='draft'}<small class={{"product-readiness":true,blocked:live?!!readinessMap[p.id]?.blockers.length:!!missingForPublish(p).length}}>{#if live}{#if readinessMap[p.id]}{readinessMap[p.id].ready?'Sẵn sàng đăng bán':'Chưa sẵn sàng'} · {readinessMap[p.id].passed_count}/{readinessMap[p.id].total_count} đạt{#if readinessMap[p.id].blockers.length} · {readinessMap[p.id].blockers.length} mục cần xử lý{/if}{:else}Chưa có kết quả kiểm tra{/if}{:else}{missingForPublish(p).length?'Chưa sẵn sàng':'Sẵn sàng đăng bán'}{/if}</small>{/if}</div>
          <a class="textlink open" href={'#/admin/products/'+encodeURIComponent(p.id)}>Mở sản phẩm<span aria-hidden="true"> →</span></a></article>
      {:else}<div class="empty"><h2>Không tìm thấy sản phẩm</h2><p>Thử từ khóa khác hoặc bỏ bộ lọc.</p><Button variant="secondary" compact onclick={()=>{q='';status='';}}>Xóa bộ lọc</Button></div>{/each}
    </div>
    <div class="list-foot"><p>Danh sách sản phẩm</p><small>Thông tin hiển thị dựa trên trạng thái và số phiên bản hiện có.</small></div>
    <section class="business-bridge"><div><small>BUSINESS SOLUTIONS</small><h2>Chọn sản phẩm cho phương án doanh nghiệp</h2><p>Catalog giữ sản phẩm và khả năng bán; phương án mở trong Business Solutions.</p></div><a class="business-link" href="#/admin/business">Mở Business Solutions</a></section>
    <details class="related-tools"><summary>Quản trị liên quan</summary><nav class="related" aria-label="Quản trị liên quan"><a href="#/admin/references">Danh mục & thuộc tính</a><a href="#/admin/promotions">Khuyến mãi</a><a href="#/admin/business">Giải pháp doanh nghiệp</a><a href="#/admin/orders">Đơn hàng</a><a href="#/admin/aftersales">Hậu mãi</a><a href="#/admin/reviews">Đánh giá</a><a href="#/admin/customers">Khách hàng</a><a href="#/admin/access">Quyền truy cập</a><a href="#/admin/content">Nội dung</a><a href="#/admin/checkout">Tra cứu checkout</a><a href="#/admin/membership">Hồ sơ doanh nghiệp</a></nav></details>
  {:else}
    {#snippet confirmPanel()}<section class="confirmation top-confirm" aria-label="Xác nhận vòng đời"><p>{draft.status==='draft'?'Xác nhận đăng bán sản phẩm?':'Ngừng kinh doanh là thao tác kết thúc. Xác nhận chuyển trạng thái sản phẩm?'}</p><div class="actions"><Button compact variant="secondary" onclick={()=>confirmRemove=false}>Hủy</Button><Button compact disabled={busy||measurementParentBlocked} onclick={()=>save(draft.status==='draft'?'published':'archived')}>Xác nhận</Button></div></section>{/snippet}
    <form hidden={preview||workspaceMode!=='editor'} onsubmit={(e)=>{e.preventDefault();void save();}}>
      <div class="workspace-top"><a class="back" href="#/admin/products">← Sản phẩm{#if !creating} / {draft.name||'Bản nháp chưa có tên'}{/if}</a><div class="workspace-state"><StatusBadge tone={draft.status==='published'?'success':draft.status==='archived'?'neutral':'accent'}>{statusLabel[draft.status]}</StatusBadge></div></div>
      <div class="page-head workspace-heading"><div><h1 id="workspace-heading" tabindex="-1">{creating?'Thêm sản phẩm':draft.name||'Bản nháp chưa có tên'}</h1><p class="muted">{creating?'Tạo bản nháp, sau đó thêm phiên bản.':'Không gian làm việc sản phẩm'}</p></div>
       <div class="workspace-actions">
        {#if !creating}<Button id="product-preview-trigger" variant="secondary" onclick={togglePreview}>Xem trước</Button>{/if}
        <Button type="submit" variant={creating?'primary':'secondary'} disabled={busy || measurementParentBlocked || draft.status==='archived'||live&&!creating&&!typedKnown}>{busy?'Đang lưu…':creating?'Tạo bản nháp':'Lưu thay đổi'}</Button>
        {#if live&&!creating&&draft.status==='draft'}<Button compact variant="ghost" onclick={showReadiness}>Xem điều kiện đăng bán</Button>{/if}
        {#if !creating && draft.status!=='archived'}<Button class={draft.status==='draft'?'lifecycle-action':'stop-action'} disabled={busy || measurementParentBlocked || live&&!typedKnown || (draft.status==='draft' && (live?readinessBusy||!readiness?.ready:missingForPublish(draft).length>0))} onclick={()=>confirmRemove=true}>{draft.status==='draft'?'Đăng bán':'Ngừng kinh doanh'}</Button>{/if}
       </div>
      </div>
      {#if notice}<p class="workspace-notice" role="status">{notice}</p>{/if}
      {#if workspaceMode==='editor'&&!preview&&confirmRemove}{@render confirmPanel()}{/if}
      <fieldset class="editor-fields" disabled={draft.status==='archived'}><div class="editor-grid"><div class="panels">
        <section id="product-overview" class="panel" tabindex="-1"><h2>Thông tin cơ bản</h2><div class="form-grid">
          <Input label="Tên sản phẩm" required={!live||draft.status!=='draft'} maxlength={160} bind:value={draft.name}/>{#if live&&draft.status==='draft'&&!draft.name.trim()}<p class="muted">Có thể lưu bản nháp chưa có tên nếu nhập đường dẫn riêng và chọn danh mục đang hoạt động.</p>{/if}{#if live}<label>Danh mục<select bind:value={draft.category}><option value="">Chọn danh mục</option>{#each categories.filter(c=>c.active||c.name===draft.category) as c}<option value={c.name}>{c.name}{c.active?'':' · ngừng dùng'}</option>{/each}</select></label>{:else}<Input label="Danh mục" bind:value={draft.category}/>{/if}
          <Input label="Đường dẫn" placeholder={slugify(draft.name)} readonly={!creating && draft.status!=='draft'} bind:value={draft.slug}/>
          <label class="span-two">Mô tả<textarea rows="3" bind:value={draft.description}></textarea></label>

        </div></section>
                {#if live}<section id="product-media" class="editor-section" tabindex="-1"><h2>Hình ảnh</h2>{#if !creating}<MediaEditor id={editId} disabled={draft.status==='archived'} onChange={galleryChanged}/>{/if}<details class="advanced-section" open={creating}><summary>Đường dẫn ảnh chính</summary><label>Đường dẫn ảnh nội bộ<input type="text" value={savedImage||''} oninput={(e)=>savedImage=e.currentTarget.value||undefined}/></label>{#if savedImage&&savedImage.startsWith('/')&&!savedImage.startsWith('//')}<img class="media-thumb" src={savedImage} alt="Ảnh sản phẩm"/>{/if}</details></section>{/if}
        {#if !creating&&live}<div id="product-variants" tabindex="-1"><TypedVariants id={editId} productName={draft.name} {mediaMutation} defaultId={draft.defaultVariantId} disabled={draft.status==='archived'} legacyCount={draft.variants.length} onSchema={(n)=>{typedRevision=n;typedKnown=true;void refreshReadiness(editId);}} onChange={refreshTyped}/></div>{/if}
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

        {#if live}<section class="editor-section product-information"><h2>Thông tin sản phẩm</h2>{#if !creating}<div id="product-fixed-values" tabindex="-1"><FixedValues id={editId} readOnly={draft.status==='archived'} revision={rev} onChange={refreshTyped}/></div><MeasurementsEditor id={editId} routeKey={path} productName={draft.name} revision={rev} readOnly={draft.status==='archived'} onChange={refreshMeasurementParent} onModalState={(open,key)=>{if(editId===key)measurementModalActive=open;}} onParentBlocked={(blocked,key)=>{if(editId===key){measurementParentBlocked=blocked;measurementBlockOwner=blocked?key:'';}}}/>{/if}<label>Tóm tắt bảo hành<textarea rows="2" maxlength="2000" bind:value={draft.warranty} disabled={draft.status==='archived'}></textarea><small>Nội dung bảo hành của sản phẩm (không bắt buộc), không phải yêu cầu bảo hành sau mua.</small></label></section>{/if}
        {#if !creating && !live}<section class="panel"><h2>Ảnh & thông tin sản phẩm</h2><label>Ảnh chính<input type="file" accept="image/png,image/jpeg,image/webp" onchange={readImage}/></label>{#if draft.primaryImage}<img class="media-thumb" src={draft.primaryImage} alt={'Ảnh chính '+draft.name}/>{/if}<div class="form-grid"><Input label="Kích thước" bind:value={draft.measurements}/><Input label="Tóm tắt bảo hành" bind:value={draft.warranty}/></div></section>{/if}
        {#if live&&!creating}<details class="advanced-section"><summary>Nhãn trưng bày</summary><Merchandising id={editId} disabled={draft.status==='archived'} onChange={refreshTyped}/></details>{/if}
        {#if live&&typedRevision===0}<details class="advanced-section"><summary>Thông tin từ dịch vụ thương mại</summary><section class="panel"><h2>Thông tin từ dịch vụ thương mại</h2><p class="muted">Giá và tồn kho tổng của API hiện tại, không phải thuộc tính Catalog.</p><div class="form-grid"><label>Giá cơ sở (₫)<input type="number" min="0" step="1" bind:value={basePrice}/></label><label>Tồn kho tổng<input type="number" min="0" step="1" bind:value={baseStock}/></label></div></section></details>{/if}
      </div>
      <aside class="rail">{#if !creating&&(!live||typedRevision===0)}<section id="product-default" class="panel" tabindex="-1"><h2>Đăng bán</h2>
        <p>{statusLabel[draft.status]}</p>
        {#if !creating&&(!live||typedRevision===0)}<label>Phiên bản mặc định<select bind:value={draft.defaultVariantId}><option value="">Chưa chọn</option>{#each draft.variants as v}<option value={v.id}>{v.label}</option>{/each}</select></label>
        <p class="muted">{live?'Lưu thay đổi để kiểm tra điều kiện đăng bán.':missingForPublish(draft).length?'Còn thiếu: '+missingForPublish(draft).join(', '):'Đã đủ thông tin để đăng bán.'}</p>{/if}
        
      </section>{/if}{#if live&&!creating&&draft.status==='draft'}<section class="panel publish-readiness" data-design-reference="744:1504 790:93" aria-label="Điều kiện đăng bán"><h2>Điều kiện đăng bán</h2>
        {#if readinessBusy&&!readiness}<p role="status">Đang kiểm tra…</p>{:else if readinessError}<p role="alert" class="error-msg">{readinessError}</p><Button compact variant="secondary" onclick={()=>refreshReadiness(editId)}>Kiểm tra lại</Button>
        {:else if readiness}<StatusBadge tone={readiness.ready?'success':'neutral'}>{readiness.ready?'Sẵn sàng đăng bán':'Chưa sẵn sàng đăng bán'}</StatusBadge>
        <p><strong>{readiness.passed_count}/{readiness.total_count} điều kiện đạt</strong> · {readiness.blockers.length} mục cần xử lý</p>
        {#if readiness.blockers.length}<h3>Các mục cần hoàn thiện</h3><ol class="readiness-issues">{#each readiness.blockers as issue (issue.code)}<li><strong>{issueTitles[issue.code]||issue.section}</strong><p>{issue.message}</p><small>{issue.code}</small><button type="button" class="textlink" aria-label={'Sửa '+(issueTitles[issue.code]||issue.section)} onclick={()=>repair(issue)}>Đi đến mục cần sửa</button></li>{/each}</ol>{/if}
        {#if readiness.warnings.length}<h3>Lưu ý</h3>{#each readiness.warnings as warning}<p>{warning.message} <small>{warning.code}</small></p>{/each}{/if}
        <p class="muted">Kết quả tính lại từ bản đã lưu. Hoàn thiện các mục, lưu thay đổi, rồi đăng bán.</p><Button compact variant="secondary" disabled={readinessBusy} onclick={()=>refreshReadiness(editId)}>Kiểm tra lại</Button>
        {/if}</section>{/if}
{#if live&&!creating&&typedKnown}<CatalogScopeSummary id={editId} productRevision={rev} {typedRevision} legacyVariants={rows.find(r=>r.id===editId)?.variants??[]} defaultId={typedRevision>0?(draft.defaultVariantId??''):(rows.find(r=>r.id===editId)?.defaultVariantId??'')}/>{/if}
</aside></div></fieldset>
    </form>
    {#if preview}<div id="product-preview">{#if live}<StorefrontPreview id={editId} {readiness} close={togglePreview}/>{:else}<div class="preview"><h1 id="preview-heading" tabindex="-1">Xem trước cửa hàng</h1><Button variant="secondary" onclick={togglePreview}>Đóng xem trước</Button><b>{draft.name}</b><p>{draft.category}</p>{#each draft.variants as v}<p>{v.label} · {money(v.price)}</p>{/each}</div>{/if}</div>
    {:else if workspaceMode==='readiness'}
      <CatalogReadiness name={draft.name} {readiness} error={readinessError} loading={readinessBusy} {busy} {canPublish} {issueTitles} {repair} close={showEditor} preview={togglePreview} verify={()=>refreshReadiness(editId)} publish={()=>confirmRemove=true}/>{#if confirmRemove}{@render confirmPanel()}{/if}
    {:else if workspaceMode==='lifecycle'&&draft.status!=='draft'}
      {#if notice}<p class="workspace-notice" role="status">{notice}</p>{/if}<CatalogLifecycle id={editId} name={draft.name} slug={draft.slug} status={draft.status} {busy} stopDisabled={measurementParentBlocked||live&&!typedKnown} edit={showEditor} preview={togglePreview} stop={()=>confirmRemove=true} reload={()=>load(editId)}/>{#if confirmRemove}{@render confirmPanel()}{/if}
    {/if}
  {/if}
</div>

<style>
 .catalog-admin{background:var(--surface);min-height:calc(100vh - 94px);padding-top:24px;overflow-wrap:anywhere}
 .catalog-list .page-head{align-items:center}.catalog-list .action{background:var(--ink);border-color:var(--ink);min-width:208px;justify-content:flex-start}
 .catalog-list .filter-bar{gap:24px;margin:24px 0 20px}.catalog-list .filter-bar :global(input[type=search]){background:var(--subtle);min-height:44px;height:44px}
 .catalog-list .filter-bar select{min-height:44px;padding:10px 16px}
 .catalog-list .table-labels,.catalog-list .product-row{grid-template-columns:minmax(0,2.25fr) minmax(0,1.4fr) minmax(0,.8fr) minmax(0,1.5fr) minmax(90px,.5fr);gap:24px;padding:12px 0}
 .catalog-list .product-row{min-height:70px}.catalog-list .product-count{font-weight:500}
 .catalog-list .product-readiness{font-size:12px;line-height:17px}.catalog-list .product-badge :global(.badge.success){background:#e2ece4;color:var(--success)}.catalog-list .product-badge :global(.badge.accent){background:var(--subtle)}.catalog-list .product-readiness.blocked{background:#f3e3df;color:var(--danger);border-radius:6px;padding:4px 8px;width:fit-content;max-width:100%}
 .catalog-list .open{text-align:right}.list-foot{border-top:1px solid var(--line);padding-top:24px;margin-top:24px}.list-foot p{font:var(--label);margin:0 0 4px}
 .business-bridge{background:var(--canvas);border:1px solid var(--line);border-radius:12px;padding:20px 24px;display:grid;grid-template-columns:minmax(0,1fr) minmax(180px,232px);gap:24px;align-items:center;margin:0 0 24px;min-height:160px}
 .business-bridge small{color:var(--accent);font:var(--label);margin:0 0 10px}.business-bridge h2{font:600 18px/24px var(--font);margin:0 0 10px}.business-bridge p{font-size:13px;color:var(--muted);margin:0}
 .business-link{display:flex;min-height:44px;align-items:center;padding:12px 16px;background:var(--accent);color:var(--surface);font:var(--label);border-radius:8px;text-decoration:none}
 .related-tools summary{cursor:pointer;color:var(--accent);font:var(--label)}.related-tools .related{margin-top:12px}
 .catalog-workspace{padding-top:14px}.catalog-workspace form[hidden]{display:none}.editor-fields{border:0;padding:0;margin:0;min-inline-size:0}.workspace-top{display:flex;align-items:center;justify-content:space-between;gap:12px;background:var(--canvas);margin:0 0 28px;padding:12px 16px;border-radius:8px}.workspace-top .back{margin:0;overflow-wrap:anywhere}.workspace-state{flex:none}
 .workspace-heading{align-items:flex-start}.workspace-actions{display:flex;align-items:center;flex-wrap:wrap;gap:8px;justify-content:flex-end}.workspace-actions :global(button){min-height:44px;padding-inline:16px}
 .workspace-actions :global(.lifecycle-action:not(:disabled)){background:var(--ink);border-color:var(--ink)}
 .workspace-actions :global(.stop-action:not(:disabled)){background:var(--danger);border-color:var(--danger)}
 .workspace-notice{color:var(--success);font:var(--label);margin:0 0 16px}.catalog-workspace .top-confirm{margin:0 0 24px;padding:16px}
 @media(max-width:760px){.catalog-admin{padding:16px 24px 56px}.catalog-list .page-head{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center;margin:0 0 16px}.catalog-list .page-head>div{display:contents}.catalog-list .page-head h1{font:600 24px/30px var(--font);grid-column:1;grid-row:1;margin:0}.catalog-list .page-head .muted{font-size:13px;margin:0;grid-column:1/-1;grid-row:2}.catalog-list .action{min-width:0;min-height:40px;padding-inline:14px;grid-column:2;grid-row:1}
 .catalog-list .filter-bar{gap:10px;margin:16px 0 12px}.catalog-list .filter-bar :global(input[type=search]){background:var(--surface);border-radius:0}.catalog-list .table-labels{display:none}
 .catalog-list .product-table{display:grid;gap:20px}.catalog-list .product-row{border:1px solid var(--line);padding:16px;grid-template-columns:minmax(0,1fr) auto;gap:8px 10px;align-items:start}.catalog-list .product-row .product-name{grid-area:1/1/2/2}.catalog-list .product-state{display:contents}.catalog-list .product-badge{grid-area:1/2/2/3}.catalog-list .product-category,.catalog-list .product-count,.catalog-list .product-readiness,.catalog-list .open{grid-column:1/-1}.catalog-list .product-category{color:var(--muted)}.catalog-list .product-readiness{background:var(--subtle);padding:6px 8px;border-radius:6px}.catalog-list .product-readiness.blocked{background:#f3e3df}.catalog-list .open{padding-top:4px}.business-bridge{grid-template-columns:minmax(0,1fr);padding:16px;gap:16px}.business-link{justify-self:start;max-width:100%}
 .catalog-workspace{padding-top:10px}.workspace-top{margin-bottom:18px;padding:12px;align-items:flex-start}.workspace-heading{flex-direction:column;gap:12px;margin-bottom:24px}.workspace-heading h1{font-size:28px;line-height:34px}.workspace-heading p{margin:4px 0}.workspace-actions{width:100%;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;justify-content:stretch}.workspace-actions :global(button){width:100%;min-width:0;white-space:normal}.workspace-actions :global(.lifecycle-action),.workspace-actions :global(.stop-action){grid-column:1/-1}.catalog-workspace .editor-grid{grid-template-columns:minmax(0,1fr)}}
 
 .catalog-workspace .editor-section{min-width:0;padding:24px 0;border-bottom:1px solid var(--line);margin:16px 0 24px}.catalog-workspace .editor-section>h2{margin-bottom:12px}.catalog-workspace .editor-section :global(.panel){margin:0 0 12px}.catalog-workspace .advanced-section{border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:12px 0}.catalog-workspace .advanced-section summary{font:var(--label);color:var(--accent);cursor:pointer}.catalog-workspace .advanced-section>label{margin-top:12px}.catalog-workspace .advanced-section :global(.panel){padding:16px;margin:12px 0 0}
 .catalog-workspace #product-overview .form-grid{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) minmax(0,1fr);align-items:start}.catalog-workspace #product-overview .form-grid>.muted{grid-column:1/-1;grid-row:2;margin:0;font-size:12px}.catalog-workspace #product-overview{padding:20px 0;border:0;border-bottom:1px solid var(--line);border-radius:0}
 .catalog-workspace .editor-grid{grid-template-columns:minmax(0,2.7fr) minmax(240px,1fr);gap:36px}
 @media(max-width:760px){.catalog-workspace .editor-grid,.catalog-workspace #product-overview .form-grid{grid-template-columns:minmax(0,1fr);gap:12px}.catalog-workspace #product-overview .form-grid>.muted{grid-row:auto}.catalog-workspace .editor-section{padding:16px 0;margin:16px 0}.catalog-workspace .advanced-section{padding:12px}}
</style>
