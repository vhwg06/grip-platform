<script lang="ts">
 import {untrack} from 'svelte';import {Button} from '../../lib/foundation';import {refs,type Ref} from './refs';import {staff} from './request';import {fixedLengthPayload} from './fixedLength';
 let {id,readOnly=false,revision,onChange}:{id:string;readOnly?:boolean;revision:number;onChange:()=>void}=$props();type Fixed={definition_id:string;label:string;value:unknown;reference_name:string|null;active:boolean};
 let rows=$state<Fixed[]>([]),all=$state<Ref[]>([]),did=$state(''),raw=$state(''),unit=$state('mm'),error=$state(''),msg=$state(''),busy=$state(false),expanded=$state(true);
 let current=$derived(all.find(x=>x.id===did)),options=$derived(all.filter(x=>x.active&&(current?.value_kind==='enum'?x.kind==='option'&&x.parent_id===did:current?.target_kind===x.kind)));
 let seq=0;async function load(k:string,first=false){const n=++seq;try{const [v,r]=await Promise.all([staff<Fixed[]>('products/'+encodeURIComponent(k)+'/fixed-values'),refs()]);if(n===seq){rows=v;all=r;if(first)expanded=!v.length;}}catch(e){if(n===seq)error=(e as Error).message;}}
 $effect(()=>{const k=id;untrack(()=>{did='';raw='';error='';msg='';void load(k,true);});});
 function display(x:Fixed){if(x.reference_name)return x.reference_name;if(x.value&&typeof x.value==='object'&&'mm' in x.value)return x.value.mm+' mm';if(typeof x.value==='boolean')return x.value?'Có':'Không';return String(x.value);}
 async function apply(){if(!current||busy||!raw)return;busy=true;try{const value=current.value_kind==='number'?fixedLengthPayload(raw,unit):current.value_kind==='boolean'?raw==='true':raw;await staff('products/'+encodeURIComponent(id)+'/fixed-values/'+did,'PUT',{value,revision});onChange();msg='Đã lưu thuộc tính.';error='';await load(id);did='';raw='';}catch(e){error=(e as Error).message;}finally{busy=false;}}
</script>
<section class="panel"><h2>Thuộc tính cố định</h2>{#if error}<p role="alert" class="error-msg">{error}</p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#each rows as x}<p><b>{x.label}:</b> {display(x)}{x.active?'':' · ngừng dùng'}</p>{:else}<p class="muted">Chưa thiết lập thuộc tính.</p>{/each}
{#if !readOnly}<details bind:open={expanded}><summary>Chỉnh sửa thuộc tính cố định</summary><div class="form-grid"><label>Định nghĩa thuộc tính<select value={did} onchange={(e)=>{did=e.currentTarget.value;raw='';}}><option value="">Chọn thuộc tính</option>{#each all.filter(x=>x.active&&x.kind==='definition') as r}<option value={r.id}>{r.name}</option>{/each}</select></label>
{#if current}{#if current.value_kind==='boolean'}<label>Giá trị<select bind:value={raw}><option value="">Chọn</option><option value="true">Có</option><option value="false">Không</option></select></label>
{:else if current.value_kind==='number'}<label>Độ dài<input type="number" min="0" step="any" value={raw} oninput={e=>raw=e.currentTarget.value}/></label><label>Đơn vị<select bind:value={unit}><option>mm</option><option>cm</option></select></label>
{:else if current.value_kind==='enum'||current.value_kind==='master_reference'}<label>Giá trị<select bind:value={raw}><option value="">Chọn giá trị</option>{#each options as x}<option value={x.id}>{x.name}</option>{/each}</select></label>
{:else}<label>Giá trị<input bind:value={raw}/></label>{/if}{/if}</div><div class="actions"><Button compact variant="secondary" disabled={!did||!raw||busy} onclick={apply}>Lưu thuộc tính</Button><a href="#/admin/references">Quản lý danh mục</a></div></details>{/if}</section>

<style>details{margin:12px 0 0}summary{cursor:pointer;color:var(--accent);font:var(--label)}</style>
