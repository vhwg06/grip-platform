<script lang="ts">
 import {onDestroy,untrack} from 'svelte';import {Button} from '../../lib/foundation';import {staff} from './request';import {refs,type Ref} from './refs';import {technicalValueChanges,technicalSnapshotRevision} from './technicalValueChanges';
 type Def={definition_id:string;code:string;label:string;kind:string;unit:string|null;target_kind:string|null;active:boolean};type Evidence={definition_id:string;label:string;value:unknown;reference_name?:string};
 let {id,variantId='',disabled=false,onChange}:{id:string;variantId?:string;disabled?:boolean;onChange:()=>void}=$props();
 let revision=$state(0),defs=$state<Def[]>([]),all=$state<Ref[]>([]),assigned=$state<string[]>([]),values=$state<Evidence[]>([]),raw=$state<Record<string,string>>({}),units=$state<Record<string,string>>({}),clearIds=$state<string[]>([]),err=$state(''),msg=$state(''),busy=$state(false),loaded=$state(false),loading=$state(true),seq=0;
 const root=(k:string)=>'products/'+encodeURIComponent(k)+'/';const route=(k:string,v:string)=>root(k)+'typed-variants/'+encodeURIComponent(v)+'/technical';
 async function load(k:string,v:string){
  const n=++seq;loaded=false;loading=true;err='';
  try{
   const [d,r]=await Promise.all([staff<{revision:number;definitions:Def[]}>(root(k)+'technical-definitions'),refs()]);
   if(n!==seq)return;
   const known=v?await staff<{revision:number;values:Evidence[]}>(route(k,v)):null;
   if(n!==seq)return;
   const coherent=technicalSnapshotRevision(d.revision,known?known.revision:null);
   revision=coherent;defs=d.definitions;all=r;assigned=d.definitions.map(x=>x.definition_id);values=known?.values||[];raw={};units={};clearIds=[];loaded=true;
  }catch(e){if(n===seq)err=(e as Error).message;}finally{if(n===seq)loading=false;}
 }
 onDestroy(()=>{seq++;});
 $effect(()=>{const k=id,v=variantId;untrack(()=>{void load(k,v);});});
 const choice=(d:Def)=>all.filter(x=>x.active&&(d.kind==='enum'?x.kind==='option'&&x.parent_id===d.definition_id:x.kind===d.target_kind));
 async function save(){if(busy||!loaded||loading||disabled)return;busy=true;err='';try{if(variantId){const changes=technicalValueChanges(defs,raw,units,clearIds,values.map(v=>v.definition_id));await staff(route(id,variantId),'PUT',{revision,values:changes});}else await staff(root(id)+'technical-definitions','PUT',{revision,definition_ids:assigned});msg='Đã lưu thuộc tính kỹ thuật.';await load(id,variantId);onChange();}catch(e){err=(e as Error).message;}finally{busy=false;}}
</script>
<section class="panel"><h3>{variantId?'Thuộc tính kỹ thuật phiên bản':'Định nghĩa kỹ thuật'}</h3>{#if err}<p class="error-msg" role="alert">{err}</p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#if loading}<p role="status">Đang tải thuộc tính kỹ thuật…</p>
{:else if loaded}{#if variantId}
{#each defs as d}<div><p>{d.label}: {values.find(v=>v.definition_id===d.definition_id)?.reference_name||JSON.stringify(values.find(v=>v.definition_id===d.definition_id)?.value??'Chưa có')}</p>{#if !disabled&&d.active}
{#if values.some(v=>v.definition_id===d.definition_id)}<label class="check"><input type="checkbox" bind:group={clearIds} value={d.definition_id}/> Bỏ giá trị {d.label} khi lưu thay đổi</label>{/if}
{#if clearIds.includes(d.definition_id)}<p class="muted">Chỉ bỏ giá trị kỹ thuật này. Phiên bản và tổ hợp lựa chọn giữ nguyên.</p>
{:else}{#if d.kind==='enum'||d.kind==='master_reference'}<label>Giá trị {d.label}<select bind:value={raw[d.definition_id]}><option value="">Giữ giá trị</option>{#each choice(d) as c}<option value={c.id}>{c.name}</option>{/each}</select></label>
{:else if d.kind==='boolean'}<label>Giá trị {d.label}<select bind:value={raw[d.definition_id]}><option value="">Giữ giá trị</option><option value="true">Có</option><option value="false">Không</option></select></label>
{:else if d.kind==='number'}<label>Độ dài {d.label}<input type="number" step="any" value={raw[d.definition_id]||''} oninput={e=>raw[d.definition_id]=e.currentTarget.value}/></label><label>Đơn vị<select value={units[d.definition_id]||'mm'} onchange={e=>units[d.definition_id]=e.currentTarget.value}><option>mm</option><option>cm</option></select></label>
{:else}<label>Giá trị {d.label}<input value={raw[d.definition_id]||''} oninput={e=>raw[d.definition_id]=e.currentTarget.value}/></label>{/if}{/if}{/if}</div>{:else}<p>Chưa có định nghĩa kỹ thuật.</p>{/each}
{:else}<p class="muted">Thuộc tính kỹ thuật không tham gia định danh tổ hợp. Máy chủ kiểm tra xung đột scope.</p>{#each all.filter(r=>r.kind==='definition'&&(r.active||assigned.includes(r.id))) as d}<label class="check"><input type="checkbox" bind:group={assigned} value={d.id} disabled={disabled||!d.active}/>{d.name}</label>{/each}{/if}
{#if !disabled}<Button compact variant="secondary" disabled={busy} onclick={save}>Lưu thuộc tính kỹ thuật</Button>{/if}{:else}<p role="status">Chưa đọc được dữ liệu kỹ thuật. Tải lại trước khi tiếp tục.</p><Button compact variant="secondary" disabled={busy} onclick={()=>load(id,variantId)}>Tải lại</Button>{/if}</section>
