<script lang="ts">
 import type {ProductDraft} from './catalog';import {slugify} from './catalog';
 import {previewCombinations,selectedCombinations,type Combination} from './variantEngine';
 import {Button,Input} from '../../lib/foundation';
 let {draft=$bindable()}:{draft:ProductDraft}=$props();
 let open=$state(false),group=$state(''),values=$state(''),options=$state<Combination[]>([]),selected=$state<string[]>([]),message=$state(''),warn=$state(false),shown=$state(false);
 function add(){
  try{const k=slugify(group),opts=values.split(',').map(v=>v.trim()).filter(Boolean).map(label=>({code:slugify(label),label}));
   if(!k||!opts.length || (draft.dimensions??[]).some(d=>d.key===k)||new Set(opts.map(o=>o.code)).size!==opts.length)throw Error('Kiểm tra tên nhóm và các giá trị. Mỗi mã phải khác nhau.');
   if(draft.variants.length)throw Error('Không thể thêm nhóm mới làm mất tính hợp lệ của phiên bản đã có.');
   draft.dimensions=[...(draft.dimensions||[]),{key:k,label:group.trim(),options:opts}];group='';values='';shown=false;message='';
  }catch(e){message=(e as Error).message;}
 }
 function preview(){try{const p=previewCombinations(draft.dimensions??[],draft.variants.map(v=>v.selection||{}));options=p.rows;warn=p.warning;shown=true;selected=[];message='';}catch(e){message=(e as Error).message;}}
 function generate(){try{const result=selectedCombinations(draft.dimensions??[],draft.variants.map(v=>v.selection||{}),selected);
   draft.variants=[...draft.variants,...result.added.map(o=>{const id=crypto.randomUUID();return {id,sku:'V-'+id.slice(0,8).toUpperCase(),label:o.label,price:0,stock:0,active:false,selection:o.selection};})];preview();message='Đã thêm '+result.added.length+' phiên bản chưa kích hoạt.';}catch(e){message=(e as Error).message;}}
</script>
<div class="variant-builder"><Button compact variant="secondary" onclick={()=>open=!open}>{open?'Thu gọn':'Cấu hình & tạo phiên bản'}</Button>
{#if open}<div class="panel inset"><h3>Nhóm tùy chọn</h3>{#each draft.dimensions||[] as d}<p><strong>{d.label}</strong> · {d.options.map(o=>o.label).join(' / ')}</p>{:else}<p class="muted">Chưa có nhóm tùy chọn. Sản phẩm có thể dùng một phiên bản tiêu chuẩn.</p>{/each}
{#if draft.status==='draft' && !draft.variants.length}<div class="form-grid"><Input label="Tên nhóm" placeholder="Màu sắc" bind:value={group}/><Input label="Giá trị, phân tách bằng dấu phẩy" placeholder="Sage, Than" bind:value={values}/></div><Button compact variant="secondary" onclick={add}>Thêm nhóm</Button>{/if}
<Button compact variant="secondary" onclick={preview}>Xem trước tổ hợp</Button>
{#if shown}<p>{options.length} tổ hợp · {options.filter(o=>!o.exists).length} mới</p>{#if warn}<p role="status">Có hơn 100 tổ hợp. Chỉ chọn những phiên bản cần tạo.</p>{/if}
<div class="combo-list">{#each options as o (o.key)}<label class="check"><input type="checkbox" bind:group={selected} value={o.key} disabled={o.exists}/> {o.label}{o.exists?' · Đã có':''}</label>{/each}</div>
<Button compact disabled={!selected.length} onclick={generate}>Tạo {selected.length} phiên bản đã chọn</Button>{/if}
{#if message}<p role="status">{message}</p>{/if}</div>{/if}</div>
