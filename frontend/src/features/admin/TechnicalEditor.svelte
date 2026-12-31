<script lang="ts">
 import {technicalDefinitionChoices,canToggleTechnicalDefinition,toggleTechnicalDefinition,captureTechnicalDefinitionIds,retiredTechnicalDefinitionNote,technicalDefinitionReadCurrent,type TechnicalDefinitionReadScope} from './technicalDefinitionSelection';
 import {technicalValueLabel} from './technicalValuePresentation';
 import {onDestroy,untrack} from 'svelte';import {Button} from '../../lib/foundation';import {staff} from './request';import {refs,type Ref} from './refs';import {technicalValueChanges,technicalSnapshotRevision} from './technicalValueChanges';
 type Def={definition_id:string;code:string;label:string;kind:string;unit:string|null;target_kind:string|null;active:boolean;has_values?:boolean};type Evidence={definition_id:string;label:string;value:unknown;reference_name?:string|null};
 let {id,variantId='',disabled=false,onChange}:{id:string;variantId?:string;disabled?:boolean;onChange:()=>void}=$props();
 let declarationRead=$state<TechnicalDefinitionReadScope|null>(null),modelStatus=$state<unknown>(undefined),revision=$state(0),defs=$state<Def[]>([]),all=$state<Ref[]>([]),assigned=$state<string[]>([]),values=$state<Evidence[]>([]),raw=$state<Record<string,string>>({}),units=$state<Record<string,string>>({}),clearIds=$state<string[]>([]),err=$state(''),msg=$state(''),busy=$state(false),loaded=$state(false),loading=$state(true),seq=0,saveSeq=0;
 let definitionChoices=$derived(technicalDefinitionChoices(all,defs));
 const root=(k:string)=>'products/'+encodeURIComponent(k)+'/';const route=(k:string,v:string)=>root(k)+'typed-variants/'+encodeURIComponent(v)+'/technical';
 function currentRead(k:string,v:string,n:number){return n===seq&&id===k&&variantId===v;}
 function currentSave(k:string,v:string,n:number){return n===saveSeq&&id===k&&variantId===v;}
 async function load(k:string,v:string):Promise<number|null>{
  if(id!==k||variantId!==v)return null;
  const n=++seq;loaded=false;loading=true;declarationRead=null;modelStatus=undefined;err='';
  try{
   const [d,r]=await Promise.all([staff<{revision:number;status?:unknown;definitions:Def[]}>(root(k)+'technical-definitions'),refs()]);
   if(!currentRead(k,v,n))return null;
   const known=v?await staff<{revision:number;values:Evidence[]}>(route(k,v)):null;
   if(!currentRead(k,v,n))return null;
   const coherent=technicalSnapshotRevision(d.revision,known?known.revision:null);
   revision=coherent;modelStatus=d.status;defs=d.definitions;all=r;assigned=d.definitions.map(x=>x.definition_id);values=known?.values||[];raw={};units={};clearIds=[];declarationRead=v?null:{productId:k,sequence:n,revision:coherent};loaded=true;
  }catch(e){if(currentRead(k,v,n))err=(e as Error).message;}finally{if(currentRead(k,v,n))loading=false;}
  return currentRead(k,v,n)?n:null;
 }
 onDestroy(()=>{seq++;saveSeq++;});
 $effect(()=>{const k=id,v=variantId;untrack(()=>{saveSeq++;busy=false;msg='';void load(k,v);});});
 const choice=(d:Def)=>all.filter(x=>x.active&&(d.kind==='enum'?x.kind==='option'&&x.parent_id===d.definition_id:x.kind===d.target_kind));
 function currentDefinitionRead(){return technicalDefinitionReadCurrent(declarationRead,{productId:id,variantId,sequence:seq,revision,loaded,loading,disabled});}
 function changeDefinition(id:string,selected:boolean){
  if(busy||!currentDefinitionRead())return;
  const next=toggleTechnicalDefinition(definitionChoices,defs,assigned,modelStatus,id,selected);
  if(next)assigned=next;
 }
 async function save(){
  if(busy||!loaded||loading||disabled||!variantId&&!currentDefinitionRead())return;
  const k=id,v=variantId,requestRevision=revision,ticket=++saveSeq;let readGeneration=seq;
  busy=true;err='';msg='';
  try{
   if(v){
    const changes=technicalValueChanges(defs,raw,units,clearIds,values.map(row=>row.definition_id));
    await staff(route(k,v),'PUT',{revision:requestRevision,values:changes});
   }else{
    const definition_ids=captureTechnicalDefinitionIds(definitionChoices,defs,assigned,modelStatus);
    if(!definition_ids)throw Error('Không thể thay đổi định nghĩa kỹ thuật không còn khả dụng. Tải lại trước khi tiếp tục.');
    await staff(root(k)+'technical-definitions','PUT',{revision:requestRevision,definition_ids});
   }
   if(!currentSave(k,v,ticket)||!currentRead(k,v,readGeneration))return;
   msg='Đã lưu thuộc tính kỹ thuật.';
   const reloaded=await load(k,v);
   if(reloaded===null||!currentSave(k,v,ticket)||!currentRead(k,v,reloaded))return;
   readGeneration=reloaded;onChange();
  }catch(e){if(currentSave(k,v,ticket)&&currentRead(k,v,readGeneration))err=(e as Error).message;}
  finally{if(currentSave(k,v,ticket))busy=false;}
 }
</script>
<section class="panel"><h3>{variantId?'Thuộc tính kỹ thuật phiên bản':'Định nghĩa kỹ thuật'}</h3>{#if err}<p class="error-msg" role="alert">{err}</p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#if loading}<p role="status">Đang tải thuộc tính kỹ thuật…</p>
{:else if loaded}{#if variantId}
{#each defs as d}<div><p>{d.label}: {technicalValueLabel(d.kind,values.find(v=>v.definition_id===d.definition_id))}</p>{#if !disabled&&d.active}
{#if values.some(v=>v.definition_id===d.definition_id)}<label class="check"><input type="checkbox" bind:group={clearIds} value={d.definition_id}/> Bỏ giá trị {d.label} khi lưu thay đổi</label>{/if}
{#if clearIds.includes(d.definition_id)}<p class="muted">Chỉ bỏ giá trị kỹ thuật này. Phiên bản và tổ hợp lựa chọn giữ nguyên.</p>
{:else}{#if d.kind==='enum'||d.kind==='master_reference'}<label>Giá trị {d.label}<select bind:value={raw[d.definition_id]}><option value="">Giữ giá trị</option>{#each choice(d) as c}<option value={c.id}>{c.name}</option>{/each}</select></label>
{:else if d.kind==='boolean'}<label>Giá trị {d.label}<select bind:value={raw[d.definition_id]}><option value="">Giữ giá trị</option><option value="true">Có</option><option value="false">Không</option></select></label>
{:else if d.kind==='number'}<label>Độ dài {d.label}<input type="number" step="any" value={raw[d.definition_id]||''} oninput={e=>raw[d.definition_id]=e.currentTarget.value}/></label><label>Đơn vị<select value={units[d.definition_id]||'mm'} onchange={e=>units[d.definition_id]=e.currentTarget.value}><option>mm</option><option>cm</option></select></label>
{:else}<label>Giá trị {d.label}<input value={raw[d.definition_id]||''} oninput={e=>raw[d.definition_id]=e.currentTarget.value}/></label>{/if}{/if}{/if}</div>{:else}<p>Chưa có định nghĩa kỹ thuật.</p>{/each}
{:else}<p class="muted">Thuộc tính kỹ thuật không tham gia định danh tổ hợp. Máy chủ kiểm tra xung đột scope.</p>
 {#each definitionChoices as d (d.id)}<label class="check"><input type="checkbox" checked={assigned.includes(d.id)} disabled={busy||!currentDefinitionRead()||!canToggleTechnicalDefinition(d,modelStatus)} onchange={e=>changeDefinition(d.id,e.currentTarget.checked)}/>{d.name}{#if d.retiredAttached}<small> · {retiredTechnicalDefinitionNote(d,modelStatus,assigned.includes(d.id))}</small>{/if}</label>{/each}{/if}
{#if !disabled}<Button compact variant="secondary" disabled={busy||!variantId&&!currentDefinitionRead()} onclick={save}>Lưu thuộc tính kỹ thuật</Button>{/if}{:else}<p role="status">Chưa đọc được dữ liệu kỹ thuật. Tải lại trước khi tiếp tục.</p><Button compact variant="secondary" disabled={busy} onclick={()=>load(id,variantId)}>Tải lại</Button>{/if}</section>
