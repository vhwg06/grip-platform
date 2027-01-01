<script lang="ts">
 import {onDestroy,untrack} from 'svelte';import {Button} from '../../lib/foundation';import {staff} from './request';
 import {overallLengthPayload,type LengthUnit,type MeasurementSnapshot} from './overallLength';import {overallLengthText} from '../../lib/catalogMeasurements';
 let {id,readOnly=false,onChange}:{id:string;readOnly?:boolean;onChange:()=>void}=$props();
 let snapshot=$state<MeasurementSnapshot|null>(null),raw=$state(''),unit=$state<LengthUnit>('mm'),clear=$state(false),loading=$state(true),busy=$state(false),error=$state(''),notice=$state('');
 let seq=0;const route=(key:string)=>'products/'+encodeURIComponent(key)+'/measurements';
 function apply(v:MeasurementSnapshot){snapshot=v;raw=v.measurements.overallLength?String(v.measurements.overallLength.value):'';unit='mm';clear=false;}
 async function load(key:string){const n=++seq;loading=true;snapshot=null;error='';try{const v=await staff<MeasurementSnapshot>(route(key));if(n===seq&&id===key)apply(v);}catch(e){if(n===seq&&id===key)error=(e as Error).message;}finally{if(n===seq&&id===key)loading=false;}}
 onDestroy(()=>{seq++;});
 $effect(()=>{const key=id;untrack(()=>{busy=false;notice='';void load(key);});});
 async function save(){if(!snapshot||readOnly||busy||loading)return;const key=id,n=seq,revision=snapshot.revision;busy=true;error='';notice='';
  try{const overallLength=overallLengthPayload(raw,unit,clear,!!snapshot.measurements.overallLength);const v=await staff<MeasurementSnapshot>(route(key),'PUT',{revision,overallLength});if(n===seq&&id===key){apply(v);notice='Đã lưu kích thước sản phẩm.';onChange();}}
  catch(e){if(n===seq&&id===key)error=(e as Error).message;}finally{if(n===seq&&id===key)busy=false;}}
</script>
<section class="panel"><h3>Kích thước sản phẩm</h3><p class="muted">Chiều dài tổng thể là thông tin chung của sản phẩm, không làm thay đổi tổ hợp phiên bản.</p>
 {#if error}<p role="alert" class="error-msg">{error} <button class="textlink" type="button" disabled={busy||loading} onclick={()=>load(id)}>Tải lại</button></p>{/if}
 {#if notice}<p role="status">{notice}</p>{/if}
 {#if loading}<p role="status">Đang tải kích thước…</p>
 {:else if !snapshot}<p role="status">Chưa đọc được kích thước sản phẩm.</p>
 {:else}
  <p><b>Chiều dài tổng thể:</b> {overallLengthText(snapshot.measurements)??'Chưa thiết lập'}</p>
  {#if !readOnly}
   {#if snapshot.measurements.overallLength}<label class="check"><input type="checkbox" bind:checked={clear} disabled={busy}/> Bỏ chiều dài tổng thể đã lưu khi lưu thay đổi</label>{/if}
   {#if clear}<p class="muted">Chỉ bỏ thông tin kích thước này; không thay đổi phiên bản.</p>
   {:else}<div class="form-grid measurement-fields"><label>Chiều dài tổng thể<input type="number" min="0" step="any" value={raw} oninput={e=>raw=e.currentTarget.value} disabled={busy}/></label><label>Đơn vị<select bind:value={unit} disabled={busy}><option value="mm">mm</option><option value="cm">cm</option></select></label></div>{/if}
   <Button compact variant="secondary" disabled={busy||(!clear&&!raw.trim())} onclick={save}>Lưu kích thước</Button>
  {/if}
 {/if}
</section>

<style>
 section .measurement-fields{grid-template-columns:minmax(0,1fr) minmax(82px,.38fr);align-items:end;gap:12px}.measurement-fields label{min-width:0}
</style>
