<script lang="ts">
 import {onDestroy,untrack} from 'svelte';import {Button,Input,StatusBadge} from '../../lib/foundation';import {emptyRef,kinds,refs,storeRef,types,type Kind,type Ref,type ValueKind} from './refs';
 import {referenceVisitCurrent,referenceScopeCurrent,referenceCanSave,captureReferenceSave,referenceAcknowledged,referenceFailureNeedsRead,retainUncertainNewReference,type ReferenceScope,type ReferenceContext,type ReferenceRead} from './referenceEditorState';
 let {id=''}:{id?:string}=$props();let rows=$state<Ref[]>([]),v=$state<Ref>(emptyRef()),q=$state(''),kind=$state<Kind>('category'),activeFilter=$state(''),err=$state(''),msg=$state(''),waiting=$state(false),busy=$state(false),found=$state(false),uncertain=$state(false),read=$state<ReferenceRead|null>(null),viewScope=$state<ReferenceScope|null>(null),activeRoute=$state<string|null>(null);
 let seq=0,visit=0,saveSeq=0,alive=true,newNotice:{key:string;text:string}|null=null;
 const context=():ReferenceContext=>({key:id,visit,read:seq,alive});
 const projectionCurrent=$derived(referenceVisitCurrent(viewScope,context()));
 const saveReady=$derived(referenceCanSave(read,context(),v,busy||waiting,uncertain));
 let filtered=$derived(rows.filter(r=>r.kind===kind&&(!activeFilter||r.active===(activeFilter==='active'))&&[r.name,r.code].join(' ').toLowerCase().includes(q.trim().toLowerCase())));
 async function load(key:string){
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
  }catch(e){if(current())err=failureMessage(e);}finally{if(current())waiting=false;}
 }
 onDestroy(()=>{alive=false;visit++;seq++;saveSeq++;});
 $effect(()=>{const k=id;untrack(()=>{
  activeRoute=k;visit++;saveSeq++;busy=false;uncertain=false;rows=[];v=emptyRef(kind);found=false;viewScope=null;read=null;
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
   const saved=await storeRef(intent.record);if(!current())return;
   if(!referenceAcknowledged(intent,saved)){uncertain=true;err='Chưa xác nhận được bản ghi đã lưu.';return;}
   msg='Đã lưu '+saved.name+'.';
   if(intent.scope.key==='new'){read=null;newNotice={key:saved.id,text:msg};location.hash='/admin/references/'+encodeURIComponent(saved.id);}
   else await load(intent.scope.key);
  }catch(e){if(current()){uncertain=referenceFailureNeedsRead(e);err=failureMessage(e);}}
  finally{if(sameVisit())busy=false;}
 }
</script>
<div class="admin-page catalog-reference-admin" data-design-reference="756:2008 790:91"><a class="back" href={id?'#/admin/references':'#/admin/products'}>← {id?'Danh mục & thuộc tính':'Sản phẩm'}</a><div class="page-head"><div><h1>{id?(id==='new'?'Tạo bản ghi':projectionCurrent&&found?v.name:'Bản ghi'):'Danh mục & thuộc tính'}</h1><p class="muted">Quản lý dữ liệu dùng chung cho danh mục sản phẩm.</p></div>{#if !id}<a class="action" href="#/admin/references/new">Thêm bản ghi</a>{/if}</div>
{#if activeRoute===id&&err}<p class="error-msg" role="alert">{err} <button class="textlink" disabled={busy||waiting} onclick={()=>load(id)}>Tải lại</button></p>{/if}{#if activeRoute===id&&msg}<p class="success-msg" role="status">{msg}</p>{/if}
 {#if activeRoute===id&&uncertain}<p role="status" class="muted">{id==='new'?'Chưa rõ bản ghi đã được tạo hay chưa. Kiểm tra danh sách bản ghi trước khi tạo mới lần nữa.':'Đọc lại bản ghi đã lưu trước khi tiếp tục chỉnh sửa.'}</p>{/if}
{#if waiting}<p role="status">Đang tải…</p>{:else if !projectionCurrent}<p role="status">Chưa đọc được bản ghi hiện tại.</p>{:else}<div class="reference-workspace"><aside class="reference-groups" aria-label="Loại bản ghi"><h2>Bản ghi dùng lại</h2><p class="muted">Chọn một nhóm để xem và chỉnh sửa bản ghi.</p><div class="reference-group-list">{#each Object.entries(kinds) as [key,label]}<button type="button" aria-pressed={kind===key} class={{'reference-group':true,selected:kind===key}} onclick={()=>openKind(key as Kind)}><span><strong>{label}</strong><small>{rows.filter(r=>r.kind===key).length} bản ghi</small></span><span class="group-action">Mở</span></button>{/each}</div><p class="muted retained-note">Bản ghi vẫn có thể được đọc sau khi tạm ngừng.</p></aside><div class="reference-main">
{#if !id}<h2>{kinds[kind]}</h2>
<div class="filter-bar"><Input label="Tìm trong danh mục" type="search" placeholder="Tìm tên hoặc mã…" bind:value={q}/><label>Trạng thái<select bind:value={activeFilter}><option value="">Tất cả</option><option value="active">Đang dùng</option><option value="inactive">Ngừng dùng</option></select></label></div>
{#each filtered as r}<article class="queue-row"><div><a class="row-name" href={'#/admin/references/'+r.id}>{r.name}</a><small>{r.code}</small>{#if r.kind==='definition'&&r.value_kind==='enum'}<div class="option-summary">{#each rows.filter(o=>o.kind==='option'&&o.parent_id===r.id) as option (option.id)}<a href={'#/admin/references/'+option.id}>{option.name}{option.active?'':' · ngừng dùng'}</a>{:else}<small>Chưa có lựa chọn</small>{/each}</div>{/if}</div><StatusBadge tone={r.active?'success':'neutral'}>{r.active?'Đang dùng':'Ngừng dùng'}</StatusBadge><a href={'#/admin/references/'+r.id}>Chỉnh sửa</a></article>{:else}<p class="empty">Không có bản ghi phù hợp.</p>{/each}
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

<style>
 .reference-workspace{display:grid;grid-template-columns:minmax(260px,.9fr) minmax(0,1.1fr);gap:28px;align-items:start;margin-top:20px}.reference-groups{border:1px solid var(--line);background:var(--canvas);border-radius:12px;padding:24px;min-width:0}.reference-groups h2,.reference-main h2{font:600 21px/28px var(--font);margin:0 0 8px!important}.reference-groups p{font-size:14px}.reference-group-list{display:grid;gap:8px;margin:20px 0}.reference-group{display:flex;align-items:center;justify-content:space-between;text-align:left;gap:12px;border:1px solid transparent;background:transparent;border-radius:8px;padding:12px;color:var(--ink);min-width:0;min-height:48px}.reference-group.selected{background:var(--subtle);border-color:var(--line)}.reference-group>span:first-child{flex:1 1 auto;min-inline-size:0;overflow-wrap:anywhere}.reference-group .group-action{font:var(--label);color:var(--accent);flex:0 0 auto;white-space:nowrap;overflow-wrap:normal;word-break:normal}.reference-group strong{font-size:14px}.reference-group small{color:var(--muted);font-size:12px}.retained-note{margin:20px 0 0;color:var(--muted)}.reference-main{min-width:0}.reference-main .queue-row{overflow-wrap:anywhere;border:1px solid var(--line);border-radius:8px;margin-bottom:8px}.option-summary{display:flex;flex-wrap:wrap;gap:5px 8px;margin:6px 0}.option-summary a{font:var(--label);padding:4px 8px;border:1px solid var(--line);border-radius:4px;color:var(--accent);text-decoration:none}.selected-reference{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;min-width:0}.selected-reference p{font-size:13px;margin:0}.reference-form .form-grid{grid-template-columns:minmax(0,1fr);gap:14px}.reference-form .reference-fields{border:0;margin:0;padding:0;min-width:0}.reference-form .span-two{grid-column:1}.reference-form .actions{margin-top:16px}
 @media(max-width:760px){.reference-workspace{grid-template-columns:minmax(0,1fr);gap:16px;margin-top:8px}.reference-groups{padding:14px}.reference-group-list{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:10px 0}.reference-group{padding:8px;gap:4px;min-height:48px;border-color:var(--line);overflow-wrap:anywhere}.reference-group strong{font-size:13px}.reference-group .group-action{font-size:11px}.reference-groups h2,.reference-main h2{font-size:18px;line-height:24px}.retained-note{margin:8px 0}.reference-form .form-grid{gap:10px}.reference-main .queue-row{min-height:0}.selected-reference{margin-bottom:12px}}
</style>
