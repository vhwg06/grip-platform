<script lang="ts">
 import {untrack,onDestroy,tick} from 'svelte';import {Button} from '../../lib/foundation';import {refs,type Ref} from './refs';import {staff} from './request';import {fixedLengthPayload} from './fixedLength';
 import {fixedSameVisit,fixedReadCurrent,fixedWriteCurrent,fixedIntent,fixedAckCurrent,fixedPostAckReadCurrent,type FixedContext,type FixedScope,type FixedAck} from './fixedValueScope';
 let {id,readOnly=false,revision,onChange}:{id:string;readOnly?:boolean;revision:number;onChange:()=>void|Promise<void>}=$props();type Fixed={definition_id:string;label:string;value:unknown;reference_name:string|null;active:boolean};
 let rows=$state<Fixed[]>([]),all=$state<Ref[]>([]),did=$state(''),raw=$state(''),unit=$state('mm'),error=$state(''),msg=$state(''),busy=$state(false),expanded=$state(true);
 let current=$derived(all.find(x=>x.id===did)),options=$derived(all.filter(x=>x.active&&(current?.value_kind==='enum'?x.kind==='option'&&x.parent_id===did:current?.target_kind===x.kind)));
 let visit=$state(0),seq=$state(0),visitKey=$state(''),alive=$state(true),loaded=$state<FixedScope|null>(null),loading=$state(false);
 const context=():FixedContext=>({id,visit,read:seq,revision,alive,readOnly});
 let fresh=$derived(loaded!==null&&fixedReadCurrent(loaded,context()));
 function resetDraft(){did='';raw='';unit='mm';}
 async function load(k:string,first=false){
  if(!alive||id!==k||visitKey!==k)return;
  const scope:FixedScope={id:k,visit,read:++seq,revision};loaded=null;loading=true;error='';
  try{
   const [v,r]=await Promise.all([staff<Fixed[]>('products/'+encodeURIComponent(k)+'/fixed-values'),refs()]);
   if(fixedReadCurrent(scope,context())){rows=v;all=r;loaded=scope;if(first)expanded=!v.length;}
  }catch(e){if(fixedReadCurrent(scope,context()))error=(e as Error).message;}
  finally{if(fixedSameVisit(scope,context())&&seq===scope.read)loading=false;}
 }
 $effect(()=>{const k=id;untrack(()=>{visit++;visitKey=k;rows=[];all=[];loaded=null;loading=false;resetDraft();error='';msg='';expanded=true;void load(k,true);});});
 onDestroy(()=>{alive=false;});
 function reread(){
  if(!alive||id!==visitKey||busy||loading)return;
  // Explicitly discard the staged fields now, never when a later read returns.
  resetDraft();msg='';void load(id);
 }
 function display(x:Fixed){if(x.reference_name)return x.reference_name;if(x.value&&typeof x.value==='object'&&'mm' in x.value)return x.value.mm+' mm';if(typeof x.value==='boolean')return x.value?'Có':'Không';return String(x.value);}
 async function apply(){
  if(!current||busy||!raw||!loaded||!fixedWriteCurrent(loaded,context()))return;
  const scope:FixedScope={...loaded};let intent;
  try{const value=current.value_kind==='number'?fixedLengthPayload(raw,unit):current.value_kind==='boolean'?raw==='true':raw;intent=fixedIntent(scope,did,value);}
  catch(e){error=(e as Error).message;return;}
  busy=true;error='';msg='';
  try{
   const ack=await staff<FixedAck>('products/'+encodeURIComponent(intent.scope.id)+'/fixed-values/'+encodeURIComponent(intent.definitionId),'PUT',{value:intent.value,revision:intent.scope.revision});
   if(!fixedWriteCurrent(intent.scope,context()))return;
   if(!fixedAckCurrent(intent,context(),ack)){loaded=null;error='Phản hồi lưu thuộc tính không khớp. Hãy tải lại trước khi lưu tiếp.';return;}
   loaded=null;resetDraft();msg='Đã lưu thuộc tính.';
   await onChange();await tick();
   if(fixedPostAckReadCurrent(intent,context()))await load(intent.scope.id);
  }catch(e){if(fixedWriteCurrent(intent.scope,context())&&loaded!==null)error=(e as Error).message;}
  finally{busy=false;}
 }
</script>
<section class="panel"><h2>Thuộc tính cố định</h2>{#if error}<p role="alert" class="error-msg">{error}</p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#if fresh}{#each rows as x}<p><b>{x.label}:</b> {display(x)}{x.active?'':' · ngừng dùng'}</p>{:else}<p class="muted">Chưa thiết lập thuộc tính.</p>{/each}{:else}<p class="muted">{loading?'Đang tải thuộc tính…':'Cần tải lại thuộc tính để tiếp tục.'}</p>{#if !loading}<div class="actions"><Button compact variant="secondary" disabled={busy||id!==visitKey} onclick={reread}>{did||raw?'Tải lại và bỏ chỉnh sửa chưa lưu':'Tải lại thuộc tính'}</Button></div>{/if}{/if}
{#if !readOnly&&id===visitKey}<details bind:open={expanded}><summary>Chỉnh sửa thuộc tính cố định</summary><div class="form-grid"><label>Định nghĩa thuộc tính<select disabled={!fresh||busy} value={did} onchange={(e)=>{did=e.currentTarget.value;raw='';}}><option value="">Chọn thuộc tính</option>{#each all.filter(x=>x.active&&x.kind==='definition') as r}<option value={r.id}>{r.name}</option>{/each}</select></label>
{#if current}{#if current.value_kind==='boolean'}<label>Giá trị<select disabled={!fresh||busy} bind:value={raw}><option value="">Chọn</option><option value="true">Có</option><option value="false">Không</option></select></label>
{:else if current.value_kind==='number'}<label>Độ dài<input disabled={!fresh||busy} type="number" min="0" step="any" value={raw} oninput={e=>raw=e.currentTarget.value}/></label><label>Đơn vị<select disabled={!fresh||busy} bind:value={unit}><option>mm</option><option>cm</option></select></label>
{:else if current.value_kind==='enum'||current.value_kind==='master_reference'}<label>Giá trị<select disabled={!fresh||busy} bind:value={raw}><option value="">Chọn giá trị</option>{#each options as x}<option value={x.id}>{x.name}</option>{/each}</select></label>
{:else}<label>Giá trị<input disabled={!fresh||busy} bind:value={raw}/></label>{/if}{/if}</div><div class="actions"><Button compact variant="secondary" disabled={!did||!raw||busy||!fresh} onclick={apply}>Lưu thuộc tính</Button><a href="#/admin/references">Quản lý danh mục</a></div></details>{/if}</section>

<style>details{margin:12px 0 0}summary{cursor:pointer;color:var(--accent);font:var(--label)}</style>
