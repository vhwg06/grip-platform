<script lang="ts">
 import {onDestroy,tick,untrack} from 'svelte';import {Button,Input,StatusBadge} from '../../lib/foundation';import {emptyRef,kinds,refs,storeRef,types,type Kind,type Ref,type ValueKind} from './refs';
 import {referenceVisitCurrent,referenceScopeCurrent,referenceCanSave,captureReferenceSave,referenceAcknowledged,categorySaveAcknowledged,categorySaveReadback,referenceFailureNeedsRead,retainUncertainNewReference,type ReferenceScope,type ReferenceContext,type ReferenceRead} from './referenceEditorState';
 let {id=''}:{id?:string}=$props();let rows=$state<Ref[]>([]),v=$state<Ref>(emptyRef()),q=$state(''),kind=$state<Kind>('category'),activeFilter=$state(''),err=$state(''),msg=$state(''),waiting=$state(false),busy=$state(false),found=$state(false),uncertain=$state(false),read=$state<ReferenceRead|null>(null),viewScope=$state<ReferenceScope|null>(null),activeRoute=$state<string|null>(null);
 let seq=0,visit=0,saveSeq=0,alive=true,newNotice:{key:string;text:string}|null=null;
 let categoryDialog=$state<HTMLDialogElement>(),categoryHeading=$state<HTMLElement>(),categoryForm=$state<HTMLFormElement>(),categoryError=$state<HTMLElement>(),categoryMessage=$state<HTMLElement>(),categoryListHeading=$state<HTMLElement>();
 type CategoryAction='name'|'edit';
 type CategoryReturn={key:string;action:CategoryAction;interacted:boolean};
 let categoryClosing=$state(false),categoryOrigin:{key:string;action:CategoryAction}|null=null,categoryReturn:CategoryReturn|null=null;
 const context=():ReferenceContext=>({key:id,visit,read:seq,alive});
 const projectionCurrent=$derived(referenceVisitCurrent(viewScope,context()));
 const saveReady=$derived(referenceCanSave(read,context(),v,busy||waiting,uncertain));
 const categoryModal=$derived(!!id&&id!=='new'&&projectionCurrent&&found&&v.id===id&&v.kind==='category');
 const savedCategory=$derived(categoryModal?rows.find(row=>row.id===id):undefined);
 function idleFocus(){return !document.activeElement||document.activeElement===document.body||!document.activeElement.isConnected;}
 function rememberCategoryOrigin(event:MouseEvent,row:Ref,action:CategoryAction){
  if(row.kind==='category'&&!event.defaultPrevented&&event.button===0&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey&&!event.altKey)categoryOrigin={key:row.id,action};
 }
 function beginCategoryReturn(key:string){
  if(categoryReturn?.key!==key)categoryReturn={key,action:categoryOrigin?.key===key?categoryOrigin.action:'name',interacted:false};
  categoryOrigin=null;
 }
 function markCategoryReturnInteraction(){if(categoryReturn)categoryReturn.interacted=true;}
 async function returnCategoryFocus(scope:ReferenceScope,pending:CategoryReturn){
  await tick();if(categoryReturn!==pending)return;
  categoryReturn=null;
  if(!referenceScopeCurrent(scope,context())||id||pending.interacted)return;
  // App intentionally focuses the stable main landmark on hash navigation.
  // That automatic route focus permits return to the opener; a deliberate
  // pointer/key interaction or a different current focus does not.
  if(!idleFocus()&&document.activeElement!==document.getElementById('grip-main'))return;
  const links=Array.from(document.querySelectorAll<HTMLElement>('[data-reference-row]')).filter(el=>el.dataset.referenceRow===pending.key);
  const opener=links.find(el=>el.dataset.referenceAction===pending.action)||links.find(el=>el.dataset.referenceAction==='name');
  (opener||categoryListHeading)?.focus();
 }
 async function dismissCategory(event?:Event){
  event?.preventDefault();if(busy||waiting||!categoryModal)return;
  beginCategoryReturn(id);categoryClosing=true;categoryDialog?.close();location.hash='/admin/references';
 }
 function explicitCategorySave(){if(categoryForm?.reportValidity())void save();}
 async function rereadCategory(){
  if(!categoryModal||busy||waiting)return;
  const key=id,originalVisit=visit,nextRead=seq+1;msg='';
  const fresh=await load(key);
  if(!alive||id!==key||visit!==originalVisit||seq!==nextRead||!categoryModal)return;
  if(fresh)msg='Đã đọc lại danh mục hiện tại.';
  await tick();
  if(alive&&id===key&&visit===originalVisit&&seq===nextRead&&categoryModal&&idleFocus()){
   if(err)categoryError?.focus();else categoryMessage?.focus();
  }
 }
 $effect(()=>{
  const open=categoryModal&&!categoryClosing,dialog=categoryDialog,key=id;
  if(open&&dialog&&!dialog.open){
   const originalVisit=visit;
   void tick().then(()=>{if(alive&&id===key&&visit===originalVisit&&categoryModal&&!categoryClosing&&dialog.isConnected&&!dialog.open){dialog.showModal();categoryHeading?.focus({preventScroll:true});}});
  }
 });
 let filtered=$derived(rows.filter(r=>r.kind===kind&&(!activeFilter||r.active===(activeFilter==='active'))&&[r.name,r.code].join(' ').toLowerCase().includes(q.trim().toLowerCase())));
 async function load(key:string):Promise<Ref|null|undefined>{
  if(!alive||key!==id)return;const scope:ReferenceScope={key,visit,read:++seq};
  const current=()=>referenceScopeCurrent(scope,context());
  waiting=true;read=null;err='';
  try{
   const all=await refs();if(!current())return;
   const row=all.find(x=>x.id===key);rows=all;found=!!row;
   // An uncertain creation has no authoritative prior record id. Even an
   // inventory reread cannot identify it; retain the staged form until departure.
   if(!retainUncertainNewReference(key,uncertain)){v=row?structuredClone(row):emptyRef(kind);if(row)kind=row.kind;uncertain=false;}
   viewScope=scope;read={scope,target:row?{id:row.id,kind:row.kind,revision:row.revision}:null,knownIds:all.map(x=>x.id)};
   if(!key&&categoryReturn)void returnCategoryFocus(scope,categoryReturn);
   return row??null;
  }catch(e){if(current())err=failureMessage(e);}finally{if(current())waiting=false;}
 }
 onDestroy(()=>{alive=false;visit++;seq++;saveSeq++;});
 $effect(()=>{const k=id;untrack(()=>{
  if(!k&&activeRoute&&activeRoute!=='new'&&found&&v.id===activeRoute&&v.kind==='category')beginCategoryReturn(activeRoute);
  if(k){categoryReturn=null;if(categoryOrigin?.key!==k)categoryOrigin=null;}
  activeRoute=k;visit++;saveSeq++;busy=false;uncertain=false;categoryClosing=false;rows=[];v=emptyRef(kind);found=false;viewScope=null;read=null;
  msg=newNotice?.key===k?newNotice.text:'';newNotice=null;void load(k);
 });});
 function failureMessage(e:unknown){return e instanceof Error&&e.message?e.message:'Không đọc được kết quả thao tác.';}
 function openKind(k:Kind){kind=k;q='';if(id)location.hash='/admin/references';}
 function typeChange(t:ValueKind){v.value_kind=t;v.target_kind=t==='master_reference'?'material':null;v.unit=t==='number'?'mm':null;}
 async function save(){
  const intent=captureReferenceSave(read,context(),$state.snapshot(v),busy||waiting,uncertain);if(!intent)return;
  const ticket=++saveSeq;
  const current=()=>ticket===saveSeq&&referenceScopeCurrent(intent.scope,context());
  const sameVisit=()=>ticket===saveSeq&&referenceVisitCurrent(intent.scope,context());
  busy=true;err='';msg='';
  try{
   const saved=await storeRef(categoryModal?{...intent.record,description:intent.record.description.trim()}:intent.record);if(!current())return;
   if(categoryModal){
    if(!categorySaveAcknowledged(intent,saved)){uncertain=true;err='Chưa xác nhận được bản ghi đã lưu. Đọc lại trước khi chỉnh sửa tiếp.';return;}
    // A valid write acknowledgement is not the same as an authoritative
    // current snapshot. Do not claim success or enable edits until reread.
    uncertain=true;const nextRead=seq+1;
    const fresh=await load(intent.scope.key);
    if(!sameVisit()||seq!==nextRead)return;
    if(categorySaveReadback(intent,saved,fresh)){msg='Đã lưu '+saved.name+'.';}
    else if(fresh){err='Dữ liệu hiện tại khác kết quả vừa nhận. Đã đọc lại bản ghi mới nhất; kiểm tra trước khi chỉnh sửa tiếp.';}
    else if(categoryModal){uncertain=true;err=(err?err+' · ':'')+'Chưa xác nhận được trạng thái đã lưu. Đọc lại trước khi chỉnh sửa tiếp.';}
    return;
   }
   if(!referenceAcknowledged(intent,saved)){uncertain=true;err='Chưa xác nhận được bản ghi đã lưu.';return;}
   msg='Đã lưu '+saved.name+'.';
   if(intent.scope.key==='new'){read=null;newNotice={key:saved.id,text:msg};location.hash='/admin/references/'+encodeURIComponent(saved.id);}
   else await load(intent.scope.key);
  }catch(e){if(current()){uncertain=referenceFailureNeedsRead(e);err=failureMessage(e);}}
  finally{
   if(sameVisit()){
    busy=false;
    if(categoryModal){await tick();if(sameVisit()&&categoryModal){if(err)categoryError?.focus();else if(msg)categoryMessage?.focus();}}
   }
  }
 }
</script>
<svelte:window onpointerdown={markCategoryReturnInteraction} onkeydown={markCategoryReturnInteraction}/>
<div class="admin-page catalog-reference-admin" data-design-reference="756:2008 790:91"><a class="back" href={id?'#/admin/references':'#/admin/products'}>← {id?'Danh mục & thuộc tính':'Sản phẩm'}</a><div class="page-head"><div><h1>{categoryModal?'Danh mục & thuộc tính':id?(id==='new'?'Tạo bản ghi':projectionCurrent&&found?v.name:'Bản ghi'):'Danh mục & thuộc tính'}</h1><p class="muted">Quản lý dữ liệu dùng chung cho danh mục sản phẩm.</p></div>{#if !id}<a class="action" href="#/admin/references/new">Thêm bản ghi</a>{/if}</div>
{#if activeRoute===id&&err&&!categoryModal}<p class="error-msg" role="alert">{err} <button class="textlink" disabled={busy||waiting} onclick={()=>load(id)}>Tải lại</button></p>{/if}{#if activeRoute===id&&msg&&!categoryModal}<p class="success-msg" role="status">{msg}</p>{/if}
 {#if activeRoute===id&&uncertain&&!categoryModal}<p role="status" class="muted">{id==='new'?'Chưa rõ bản ghi đã được tạo hay chưa. Kiểm tra danh sách bản ghi trước khi tạo mới lần nữa.':'Đọc lại bản ghi đã lưu trước khi tiếp tục chỉnh sửa.'}</p>{/if}
{#if waiting&&!categoryModal}<p role="status">Đang tải…</p>{:else if !projectionCurrent}<p role="status">Chưa đọc được bản ghi hiện tại.</p>{:else}<div class="reference-workspace"><aside class="reference-groups" aria-label="Loại bản ghi"><h2>Bản ghi dùng lại</h2><p class="muted">Chọn một nhóm để xem và chỉnh sửa bản ghi.</p><div class="reference-group-list">{#each Object.entries(kinds) as [key,label]}<button type="button" aria-pressed={kind===key} class={{'reference-group':true,selected:kind===key}} onclick={()=>openKind(key as Kind)}><span><strong>{label}</strong><small>{rows.filter(r=>r.kind===key).length} bản ghi</small></span><span class="group-action">Mở</span></button>{/each}</div><p class="muted retained-note">Bản ghi vẫn có thể được đọc sau khi tạm ngừng.</p></aside><div class="reference-main">
{#if !id||categoryModal}<h2 bind:this={categoryListHeading} tabindex="-1">{kinds[kind]}</h2>
<div class="filter-bar"><Input label="Tìm trong danh mục" type="search" placeholder="Tìm tên hoặc mã…" bind:value={q}/><label>Trạng thái<select bind:value={activeFilter}><option value="">Tất cả</option><option value="active">Đang dùng</option><option value="inactive">Ngừng dùng</option></select></label></div>
{#each filtered as r}<article class="queue-row"><div><a class="row-name" data-reference-row={r.id} data-reference-action="name" href={'#/admin/references/'+r.id} onclick={event=>rememberCategoryOrigin(event,r,'name')}>{r.name}</a><small>{r.code}</small>{#if r.kind==='definition'&&r.value_kind==='enum'}<div class="option-summary">{#each rows.filter(o=>o.kind==='option'&&o.parent_id===r.id) as option (option.id)}<a href={'#/admin/references/'+option.id}>{option.name}{option.active?'':' · ngừng dùng'}</a>{:else}<small>Chưa có lựa chọn</small>{/each}</div>{/if}</div><StatusBadge tone={r.active?'success':'neutral'}>{r.active?'Đang dùng':'Ngừng dùng'}</StatusBadge><a data-reference-row={r.id} data-reference-action="edit" href={'#/admin/references/'+r.id} onclick={event=>rememberCategoryOrigin(event,r,'edit')}>Chỉnh sửa</a></article>{:else}<p class="empty">Không có bản ghi phù hợp.</p>{/each}
{:else if id!=='new'&&!found}<p>Không tìm thấy bản ghi.</p>
{:else}<form class="panel reference-form" onsubmit={(e)=>{e.preventDefault();void save();}}><div class="selected-reference"><div><h2>{kinds[v.kind]}</h2><p class="muted">{v.kind==='pack'?'Đóng gói dùng chung cho sản phẩm và phiên bản.':'Thông tin bản ghi dùng lại.'}</p></div>{#if v.id}<StatusBadge tone={v.active?'success':'neutral'}>{v.active?'Đang dùng':'Ngừng dùng'}</StatusBadge>{/if}</div><fieldset class="form-grid reference-fields" disabled={!saveReady}>
<label>Loại bản ghi<select value={v.kind} disabled={!!v.id} onchange={(e)=>{const k=e.currentTarget.value as Kind;v=emptyRef(k);kind=k;}}>{#each Object.entries(kinds) as [key,l]}<option value={key}>{l}</option>{/each}</select></label>
<Input label="Mã ổn định" required readonly={v.ever_used} bind:value={v.code}/><Input label="Tên hiển thị" required bind:value={v.name}/><label>Vị trí<input type="number" required step="1" bind:value={v.position}/></label>
{#if v.kind==='category'||v.kind==='option'}<label>{v.kind==='option'?'Định nghĩa thuộc tính':'Danh mục cha'}<select bind:value={v.parent_id} required={v.kind==='option'} disabled={v.ever_used&&v.kind==='option'}><option value={null}>{v.kind==='option'?'Chọn định nghĩa':'Không có'}</option>{#each rows.filter(r=>r.id!==v.id&&(r.active||r.id===v.parent_id)&&(v.kind==='category'?r.kind==='category':r.kind==='definition'&&r.value_kind==='enum')) as p}<option value={p.id}>{p.name}</option>{/each}</select></label>{/if}
{#if v.kind==='definition'}<label>Kiểu giá trị<select value={v.value_kind} disabled={v.ever_used} onchange={e=>typeChange(e.currentTarget.value as ValueKind)}>{#each Object.entries(types) as [k,l]}<option value={k}>{l}</option>{/each}</select></label>{#if v.value_kind==='number'}<label>Đơn vị chuẩn<select bind:value={v.unit} disabled={v.ever_used}><option>mm</option><option>cm</option></select></label>{:else if v.value_kind==='master_reference'}<label>Loại tham chiếu<select bind:value={v.target_kind} disabled={v.ever_used}>{#each ['material','finish','pack'] as k}<option value={k}>{kinds[k as Kind]}</option>{/each}</select></label>{/if}{/if}
{#if v.kind==='finish'||v.kind==='option'}<label>Ảnh mẫu (đường dẫn nội bộ)<input type="text" value={v.swatch||''} oninput={(e)=>v.swatch=e.currentTarget.value||null}/></label>{/if}
{#if v.kind==='pack'}<label>Đơn vị bán<input required value={v.selling_unit||''} oninput={(e)=>v.selling_unit=e.currentTarget.value}/></label><label>Số lượng mỗi đơn vị<input type="number" required min="1" step="1" value={v.quantity??''} oninput={e=>v.quantity=e.currentTarget.valueAsNumber}/></label><label>Đơn vị cơ sở<input required value={v.base_unit||''} oninput={e=>v.base_unit=e.currentTarget.value}/></label>{/if}
<label class="span-two">Mô tả<textarea rows="3" bind:value={v.description}></textarea></label><label class="check"><input type="checkbox" bind:checked={v.active}/> Đang dùng cho phép gán mới</label></fieldset>
{#if v.kind==='pack'}<p class="muted">Số lượng mô tả thành phần của đóng gói, không phải tồn kho.</p>{/if}<p class="muted">Ngừng dùng không xóa dữ liệu đã tham chiếu.</p><div class="actions"><Button type="submit" disabled={!saveReady}>Lưu thay đổi</Button><a href="#/admin/references">Quay lại</a></div></form>{/if}</div></div>{/if}</div>

{#if categoryModal}
 <dialog bind:this={categoryDialog} class="category-dialog" aria-labelledby="category-title" data-design-reference="756:2084 806:742" oncancel={dismissCategory}>
  <header class="category-header">
   <span class="category-context">Danh mục / Dùng chung</span>
   <h2 id="category-title" bind:this={categoryHeading} tabindex="-1">Danh mục: {savedCategory?.name||v.name}</h2>
   <button class="category-close" type="button" aria-label="Đóng" disabled={busy||waiting} onclick={()=>dismissCategory()}><span class="category-wide-close">Đóng</span><span class="category-narrow-close" aria-hidden="true">×</span></button>
  </header>
  <form bind:this={categoryForm} class="category-form" onsubmit={event=>event.preventDefault()}>
   <div class="category-body">
    <p class="category-note">Danh mục chỉ phân loại sản phẩm và thứ tự hiển thị.</p>
    {#if waiting}<p role="status">Đang đọc lại danh mục…</p>{/if}
    {#if err}<p tabindex="-1" bind:this={categoryError} class="category-error" role="alert">{err}</p>{/if}
    {#if uncertain||!read&&!waiting}<p class="category-note" role="status">Chưa xác nhận được trạng thái hiện tại. Đọc lại bản ghi trước khi lưu tiếp.</p><Button compact variant="secondary" disabled={busy||waiting} onclick={rereadCategory}>Đọc lại và bỏ chỉnh sửa đang nhập</Button>{/if}
    {#if msg}<p tabindex="-1" bind:this={categoryMessage} class="category-success" role="status">{msg}</p>{/if}
    <fieldset class="category-fields" disabled={!saveReady}>
     <label class="category-full">Tên hiển thị<input required maxlength="120" placeholder="Nhập tên danh mục" bind:value={v.name}/></label>
     <label class="category-full">Danh mục cha<select bind:value={v.parent_id}><option value={null}>Không có</option>{#each rows.filter(row=>row.id!==v.id&&row.kind==='category'&&(row.active||row.id===v.parent_id)) as parent(parent.id)}<option value={parent.id}>{parent.name}</option>{/each}</select></label>
     <label>Vị trí hiển thị<input type="number" required step="1" bind:value={v.position}/></label>
     <div class="category-status"><span>Trạng thái</span><label class="category-check"><input type="checkbox" aria-label="Đang dùng cho phép gán mới" bind:checked={v.active}/> <span>{v.active?'Đang hoạt động':'Ngừng dùng'}<small>Đang dùng cho phép gán mới</small></span></label></div>
     <label>Loại bản ghi<select value={v.kind} disabled><option value="category">Danh mục</option></select></label>
     <label>Mã ổn định<input required readonly={v.ever_used} bind:value={v.code}/></label>
     <label class="category-full">Mô tả<textarea rows="2" maxlength="1500" bind:value={v.description}></textarea></label>
    </fieldset>
    {#if savedCategory&&savedCategory.active!==v.active}<p class="category-note" role="status">Thay đổi trạng thái chưa được lưu. Chỉ áp dụng khi chọn Lưu thay đổi.</p>{/if}
    <p class="category-note">Ngừng dùng không xóa dữ liệu đã tham chiếu. Sản phẩm mới chỉ được gán danh mục đang hoạt động.</p>
   </div>
   <footer class="category-footer">
    <button type="button" class="category-primary" disabled={!saveReady} onclick={explicitCategorySave}>Lưu thay đổi</button>
    <button type="button" class="category-deactivate" disabled={!saveReady} onclick={()=>v.active=!v.active}>{v.active?'Tạm ngưng danh mục':'Kích hoạt lại danh mục'}</button>
    <button type="button" class="category-secondary" disabled={busy||waiting} onclick={()=>dismissCategory()}>Hủy</button>
   </footer>
  </form>
 </dialog>
{/if}

<style>
 dialog.category-dialog{box-sizing:border-box;width:min(720px,100%);height:min(760px,100dvh);max-width:100%;max-height:100dvh;margin:auto;padding:0;border:1px solid var(--line);border-radius:14px;background:var(--surface);color:var(--ink);font:400 14px/20px var(--font);overflow:hidden}
 dialog.category-dialog[open]{display:flex;flex-direction:column}dialog.category-dialog::backdrop{background:rgb(36 33 29/.45)}
 .category-header{box-sizing:border-box;flex:none;display:grid;grid-template-columns:minmax(0,222px) minmax(0,1fr) 48px;align-items:center;gap:8px;padding:10px 23px;background:var(--canvas);min-height:64px}
 .category-header h2{font:600 19px/25px var(--font);margin:0;overflow-wrap:anywhere}.category-context{color:var(--muted);font:400 12px/18px var(--font)}.category-close{border:0;background:none;color:var(--accent);min-width:44px;min-height:44px;justify-self:end;font:500 12px/18px var(--font)}.category-narrow-close{display:none}
 .category-form{display:flex;flex-direction:column;min-height:0;flex:1;margin:0}.category-body{min-height:0;flex:1;overflow:auto;overscroll-behavior:contain;padding:18px 23px 12px;overflow-wrap:anywhere}
 .category-note{font:400 13px/18px var(--font);color:var(--muted);margin:0 0 12px}.category-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 24px;border:0;padding:0;margin:0 0 12px;min-width:0}.category-fields .category-full{grid-column:1/-1}
 .category-fields label,.category-status{display:grid;gap:5px;align-content:start;font:400 12px/18px var(--font);color:var(--muted);min-width:0}.category-fields input:not([type=checkbox]),.category-fields select,.category-fields textarea{box-sizing:border-box;width:100%;min-width:0;min-height:44px;padding:10px 15px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);font:400 14px/20px var(--font)}
 .category-fields input:read-only,.category-fields select:disabled{background:var(--subtle);color:var(--muted)}.category-fields textarea{resize:vertical;min-height:54px}.category-fields .category-check{display:flex;align-items:center;gap:9px;min-height:44px;padding:7px 13px;border:1px solid var(--line);border-radius:8px;background:var(--subtle);box-sizing:border-box;color:var(--ink);font:500 13px/18px var(--font);cursor:pointer}.category-check input{width:17px;height:17px;margin:0;accent-color:var(--accent);flex:none}.category-check small{display:block;color:var(--muted);font:400 11px/15px var(--font)}
 .category-error,.category-success{margin:0 0 12px;padding:12px;border:1px solid;border-radius:8px;color:var(--danger);font:400 13px/18px var(--font)}.category-success{color:var(--success)}
 .category-footer{flex:none;display:grid;grid-template-columns:minmax(124px,160px) minmax(0,1fr) 90px;align-items:center;gap:24px;padding:14px 23px 29px;background:var(--surface)}.category-footer button{box-sizing:border-box;min-height:44px;font:500 13px/18px var(--font);padding:8px 15px;border:1px solid transparent;border-radius:8px;text-align:left}.category-primary{background:var(--ink);color:var(--surface)}.category-secondary{background:var(--surface);color:var(--accent)}.category-deactivate{background:var(--surface);color:var(--danger)}.category-primary:disabled,.category-deactivate:disabled{background:var(--subtle);color:var(--muted)}
 .category-dialog button:focus-visible,.category-dialog input:focus-visible,.category-dialog select:focus-visible,.category-dialog textarea:focus-visible,.category-dialog [tabindex="-1"]:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
 @media(max-width:600px){
  dialog.category-dialog{height:min(700px,100dvh)}.category-header{grid-template-columns:minmax(0,1fr) 44px;padding:10px 11px 10px 23px}.category-header h2{font:600 18px/24px var(--font)}.category-context,.category-wide-close{display:none}.category-narrow-close{display:block;font:600 20px/24px var(--font)}
  .category-body{padding:22px 23px 12px}.category-fields{grid-template-columns:minmax(0,1fr);gap:12px}.category-footer{grid-template-columns:minmax(0,1fr) auto;gap:4px 9px;padding:10px 23px 22px}.category-deactivate{grid-row:1;grid-column:1/-1;text-align:left;padding-block:4px!important;min-height:32px!important}.category-primary{grid-row:2;grid-column:1}.category-secondary{grid-row:2;grid-column:2}
 }
 @media(max-width:359px){.category-header,.category-body,.category-footer{padding-inline:15px}}

 .reference-workspace{display:grid;grid-template-columns:minmax(260px,.9fr) minmax(0,1.1fr);gap:28px;align-items:start;margin-top:20px}.reference-groups{border:1px solid var(--line);background:var(--canvas);border-radius:12px;padding:24px;min-width:0}.reference-groups h2,.reference-main h2{font:600 21px/28px var(--font);margin:0 0 8px!important}.reference-groups p{font-size:14px}.reference-group-list{display:grid;gap:8px;margin:20px 0}.reference-group{display:flex;align-items:center;justify-content:space-between;text-align:left;gap:12px;border:1px solid transparent;background:transparent;border-radius:8px;padding:12px;color:var(--ink);min-width:0;min-height:48px}.reference-group.selected{background:var(--subtle);border-color:var(--line)}.reference-group>span:first-child{flex:1 1 auto;min-inline-size:0;overflow-wrap:anywhere}.reference-group .group-action{font:var(--label);color:var(--accent);flex:0 0 auto;white-space:nowrap;overflow-wrap:normal;word-break:normal}.reference-group strong{font-size:14px}.reference-group small{color:var(--muted);font-size:12px}.retained-note{margin:20px 0 0;color:var(--muted)}.reference-main{min-width:0}.reference-main .queue-row{overflow-wrap:anywhere;border:1px solid var(--line);border-radius:8px;margin-bottom:8px}.option-summary{display:flex;flex-wrap:wrap;gap:5px 8px;margin:6px 0}.option-summary a{font:var(--label);padding:4px 8px;border:1px solid var(--line);border-radius:4px;color:var(--accent);text-decoration:none}.selected-reference{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;min-width:0}.selected-reference p{font-size:13px;margin:0}.reference-form .form-grid{grid-template-columns:minmax(0,1fr);gap:14px}.reference-form .reference-fields{border:0;margin:0;padding:0;min-width:0}.reference-form .span-two{grid-column:1}.reference-form .actions{margin-top:16px}
 @media(max-width:760px){.reference-workspace{grid-template-columns:minmax(0,1fr);gap:16px;margin-top:8px}.reference-groups{padding:14px}.reference-group-list{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:10px 0}.reference-group{padding:8px;gap:4px;min-height:48px;border-color:var(--line);overflow-wrap:anywhere}.reference-group strong{font-size:13px}.reference-group .group-action{font-size:11px}.reference-groups h2,.reference-main h2{font-size:18px;line-height:24px}.retained-note{margin:8px 0}.reference-form .form-grid{gap:10px}.reference-main .queue-row{min-height:0}.selected-reference{margin-bottom:12px}}
</style>
