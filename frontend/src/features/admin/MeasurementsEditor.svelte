<script lang="ts">
 import {onDestroy,tick,untrack} from 'svelte';
 import {staff} from './request';import {ApiError} from './adminApi';
 import {overallLengthPayload,canonicalOverallLength,measurementSnapshotValid,measurementMatches,type LengthUnit,type MeasurementSnapshot,type MeasurementParentRequest} from './overallLength';
 import {overallLengthText} from '../../lib/catalogMeasurements';
 let {id,routeKey,productName='',revision,readOnly=false,onChange,onModalState,onParentBlocked}:{id:string;routeKey:string;productName?:string;revision:number;readOnly?:boolean;onChange:(request:MeasurementParentRequest)=>Promise<boolean>;onModalState:(open:boolean,productId:string)=>void;onParentBlocked:(blocked:boolean,productId:string)=>void}=$props();
 type Visit={id:string;route:string;visit:number};
 let summary=$state<MeasurementSnapshot|null>(null),summaryLoading=$state(true),summaryError=$state(''),notice=$state('');
 let open=$state(false),snapshot=$state<MeasurementSnapshot|null>(null),raw=$state(''),unit=$state<LengthUnit>('mm'),clear=$state(false),loading=$state(false),busy=$state(false),blocked=$state(false),error=$state(''),fieldError=$state(false);
 let dialog=$state<HTMLDialogElement>(),heading=$state<HTMLHeadingElement>(),lengthInput=$state<HTMLInputElement>();
 let visit=0,summaryRead=0,modalRead=0,alive=true,modalOwner:Visit|null=null;
 const route=(key:string)=>'products/'+encodeURIComponent(key)+'/measurements';
 const scope=():Visit=>({id,route:routeKey,visit});
 const current=(s:Visit)=>alive&&s.id===id&&s.route===routeKey&&s.visit===visit;
 const modalCurrent=(s:Visit,n:number)=>current(s)&&open&&modalOwner?.visit===s.visit&&modalOwner.id===s.id&&modalOwner.route===s.route&&modalRead===n;
 let pendingParent=$state<MeasurementParentRequest|null>(null);
 // Unknown transport/ack state is not a success; persist the need to read
 // current data even if the operator closes and reopens the dialog.
 let uncertain=$state(false),uncertainPrevious=$state<number|null>(null);
 let formReady=$derived(!!snapshot&&!readOnly&&!loading&&!busy&&!blocked);
 function resetFields(){snapshot=null;raw='';unit='mm';clear=false;fieldError=false;}
 function install(v:MeasurementSnapshot){snapshot=v;summary=v;summaryLoading=false;summaryError='';raw=v.measurements.overallLength?String(v.measurements.overallLength.value):'';unit='mm';clear=false;fieldError=false;}
 async function readSummary(s:Visit){
  const n=++summaryRead;summaryLoading=true;summaryError='';
  try{const v=await staff<MeasurementSnapshot>(route(s.id));if(current(s)&&n===summaryRead&&!open){if(!measurementSnapshotValid(v))throw Error('Dữ liệu kích thước không hợp lệ.');summary=v;}}
  catch(e){if(current(s)&&n===summaryRead&&!open){summary=null;summaryError=(e as Error).message;}}
  finally{if(current(s)&&n===summaryRead&&!open)summaryLoading=false;}
 }
 $effect(()=>{const key=id,r=routeKey;untrack(()=>{
  if(modalOwner)onModalState(false,modalOwner.id);visit++;modalRead++;summaryRead++;open=false;modalOwner=null;busy=false;loading=false;blocked=false;uncertain=false;uncertainPrevious=null;pendingParent=null;notice='';error='';resetFields();summary=null;void readSummary({id:key,route:r,visit});
 });});
 $effect(()=>{const v=revision;untrack(()=>{if(!open&&summary&&summary.revision!==v)void readSummary(scope());});});
 onDestroy(()=>{alive=false;visit++;summaryRead++;modalRead++;if(modalOwner)onModalState(false,modalOwner.id);});
 async function readModal(s:Visit){
  if(!current(s)||!open||busy)return;
  const n=++modalRead;loading=true;blocked=true;error='';resetFields();
  try{
   const v=await staff<MeasurementSnapshot>(route(s.id));if(!modalCurrent(s,n))return;
   if(!measurementSnapshotValid(v))throw Error('Dữ liệu kích thước không hợp lệ.');
   install(v);
   if(v.revision!==revision&&!uncertain&&!pendingParent)pendingParent={productId:s.id,previousRevision:revision,revision:v.revision,confirmedWrite:false};
   // A previous response may have been lost or the parent revision read may
   // not have completed. This is a factual read of current data, not a retry.
   if(uncertain||pendingParent){
    onParentBlocked(true,s.id);
    const previous=pendingParent?.previousRevision??uncertainPrevious??v.revision;
    pendingParent={productId:s.id,previousRevision:previous,revision:v.revision,confirmedWrite:false};
    const parent=await onChange(pendingParent);if(!modalCurrent(s,n))return;
    if(!parent){error='Đã đọc lại kích thước hiện tại, nhưng chưa xác nhận được phiên bản thông tin sản phẩm. Tải lại sản phẩm trước khi lưu các thay đổi khác.';blocked=true;return;}
    pendingParent=null;uncertain=false;uncertainPrevious=null;onParentBlocked(false,s.id);notice='Đã đọc lại kích thước hiện tại.';
   }
   blocked=false;
  }catch(e){if(modalCurrent(s,n)){error=(e as Error).message;blocked=true;summary=null;summaryError='Chưa xác nhận được kích thước hiện tại.';}}
  finally{if(modalCurrent(s,n))loading=false;}
 }
 async function edit(){
  if(open||readOnly||!alive)return;
  const s=scope();modalOwner=s;summaryRead++;summaryLoading=false;open=true;loading=true;busy=false;blocked=true;error='';resetFields();notice='';onModalState(true,s.id);
  await tick();if(!current(s)||!open||modalOwner?.visit!==s.visit||!dialog?.isConnected)return;
  dialog.showModal();heading?.focus({preventScroll:true});void readModal(s);
 }
 function close(message=''){
  if(busy||!open)return;
  const s=modalOwner;
  dialog?.close();open=false;modalRead++;loading=false;blocked=false;modalOwner=null;resetFields();error='';
  if(message)notice=message;else if(uncertain||pendingParent)notice='Chưa xác nhận được phiên bản kích thước hoặc thông tin sản phẩm; đọc lại trước khi lưu tiếp.';
  if(s){onModalState(false,s.id);if(current(s)&&!uncertain&&!pendingParent&&summary?.revision!==revision)void readSummary(s);}
 }
 function cancel(e?:Event){e?.preventDefault();if(!busy)close();}
 function preventParentSubmit(e:KeyboardEvent){if(e.key==='Enter'&&e.target instanceof HTMLInputElement)e.preventDefault();}
 function editField(){if(fieldError){fieldError=false;error='';}}
 async function save(){
  const s=modalOwner,v=snapshot,n=modalRead;
  if(!s||!v||!formReady||!modalCurrent(s,n))return;
  let payload,expected;
  try{payload=overallLengthPayload(raw,unit,clear,!!v.measurements.overallLength);expected=canonicalOverallLength(payload);}
  catch(e){error=(e as Error).message;fieldError=true;await tick();if(modalCurrent(s,n))lengthInput?.focus();return;}
  busy=true;error='';fieldError=false;notice='';
  let confirmed=false,receivedAcknowledgement=false;
  try{
   const ack=await staff<MeasurementSnapshot>(route(s.id),'PUT',{revision:v.revision,overallLength:payload});
   if(!modalCurrent(s,n))return;receivedAcknowledgement=true;
   // Show success only when the versioned acknowledgement and an independent
   // authoritative read agree with this exact semantic command.
   if(!measurementMatches(ack,v.revision+1,expected))throw Error('Phản hồi lưu kích thước không khớp.');
   const fresh=await staff<MeasurementSnapshot>(route(s.id));
   if(!modalCurrent(s,n))return;
   if(!measurementMatches(fresh,ack.revision,expected))throw Error('Kích thước hoặc phiên bản đã thay đổi khi đọc lại.');
   install(fresh);
   pendingParent={productId:s.id,previousRevision:v.revision,revision:fresh.revision,confirmedWrite:true};onParentBlocked(true,s.id);
   const parent=await onChange(pendingParent);
   if(!modalCurrent(s,n))return;
   if(!parent){blocked=true;error='Đã xác nhận kích thước đã lưu, nhưng chưa xác nhận phiên bản thông tin sản phẩm. Đọc lại trước khi lưu các thay đổi khác.';return;}
   pendingParent=null;uncertain=false;uncertainPrevious=null;onParentBlocked(false,s.id);confirmed=true;
  }catch(e){
   if(!modalCurrent(s,n))return;
   onParentBlocked(true,s.id);
   if(!receivedAcknowledgement&&e instanceof ApiError&&e.status===409){
    blocked=true;pendingParent={productId:s.id,previousRevision:v.revision,revision:v.revision,confirmedWrite:false};summary=null;summaryError='Kích thước cần được tải lại.';error=(e as Error).message+' · Tải lại kích thước trước khi lưu tiếp.';
   }else{
    blocked=true;uncertain=true;uncertainPrevious=v.revision;summary=null;summaryError='Chưa xác nhận được kích thước hiện tại.';error=(e as Error).message+' · Chưa xác nhận được kết quả lưu. Tải lại kích thước trước khi tiếp tục.';
   }
  }finally{
   if(modalCurrent(s,n)){busy=false;if(confirmed)close('Đã lưu kích thước sản phẩm.');}
  }
 }
</script>

<section class="panel measurement-summary" aria-label="Kích thước sản phẩm">
 <h3>Kích thước sản phẩm</h3>
 {#if summaryLoading}<p role="status">Đang tải kích thước…</p>
 {:else if summary}<p><b>Chiều dài tổng thể:</b> {overallLengthText(summary.measurements)??'Chưa thiết lập'}</p>
 {:else}<p class="muted">{summaryError||'Chưa đọc được kích thước sản phẩm.'}</p>{/if}
 <p class="muted">Thông tin chung của sản phẩm, không làm thay đổi tổ hợp phiên bản.</p>
 {#if notice}<p role="status">{notice}</p>{/if}
 {#if !readOnly}<button type="button" class="measurement-trigger" onclick={edit} aria-haspopup="dialog">Chỉnh sửa kích thước</button>{/if}
</section>
{#if open}
<dialog class="measurement-dialog" bind:this={dialog} aria-labelledby="measurement-title" data-design-reference="803:612 761:2233" oncancel={cancel} onkeydown={preventParentSubmit}>
 <header class="measurement-header"><span class="measurement-context">{productName} / Thông tin sản phẩm</span><h2 id="measurement-title" tabindex="-1" bind:this={heading}>Chỉnh sửa kích thước</h2><button type="button" class="measurement-close" aria-label="Đóng" disabled={busy} onclick={()=>cancel()}><span class="wide-close">Đóng</span><span class="narrow-close" aria-hidden="true">×</span></button></header>
 <div class="measurement-body">
  <h3>Kích thước sản phẩm</h3><p class="measurement-note">Thông tin dùng chung cho sản phẩm, không phải dữ liệu tồn kho hay khiếu nại. Chiều dài tổng thể không làm thay đổi tổ hợp phiên bản.</p>
  {#if loading}<p role="status">Đang tải kích thước…</p>
  {:else if snapshot}
   <p class="measurement-current"><b>Chiều dài tổng thể đã lưu:</b> {overallLengthText(snapshot.measurements)??'Chưa thiết lập'}</p>
   {#if snapshot.measurements.overallLength}<label class="check clear-option"><input type="checkbox" bind:checked={clear} disabled={!formReady} onchange={editField}/> Bỏ chiều dài tổng thể đã lưu khi lưu thay đổi</label>{/if}
   {#if clear}<p class="measurement-note">Chỉ bỏ thông tin kích thước này; không thay đổi phiên bản.</p>
   {:else}<div class="measurement-fields">
    <label>Chiều dài tổng thể<input type="number" min="0" step="any" bind:this={lengthInput} value={raw} oninput={e=>{raw=e.currentTarget.value;editField();}} aria-invalid={fieldError||undefined} aria-describedby={fieldError?'measurement-error':undefined} disabled={!formReady}/></label>
    <label>Đơn vị<select bind:value={unit} disabled={!formReady} onchange={editField}><option value="mm">mm</option><option value="cm">cm</option></select></label>
   </div>{/if}
  {:else}<p role="status">Chưa đọc được kích thước sản phẩm.</p>{/if}
  {#if error}<p id="measurement-error" role="alert" class="measurement-error">{error}</p>{/if}
  {#if blocked&&!loading&&!busy}<button type="button" class="measurement-secondary reread" onclick={()=>modalOwner&&readModal(modalOwner)}>Tải lại kích thước</button>{/if}
  <p class="measurement-note scope-note">Thuộc tính cố định và tóm tắt bảo hành được chỉnh sửa riêng trong không gian làm việc sản phẩm.</p>
 </div>
 <footer class="measurement-footer"><button type="button" class="measurement-secondary" disabled={busy} onclick={()=>cancel()}>Hủy</button><button type="button" class="measurement-primary" disabled={!formReady||(!clear&&!raw.trim())} onclick={save}>{busy?'Đang lưu…':'Lưu kích thước'}</button></footer>
</dialog>
{/if}

<style>
 .measurement-summary h3{margin-top:0!important}.measurement-summary p{margin-block:6px 10px!important}.measurement-trigger{min-height:44px;padding:8px 16px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);font:var(--label)}
 .measurement-dialog{box-sizing:border-box;width:min(720px,100%);max-width:100%;height:min(820px,100dvh);max-height:100dvh;margin:auto;border:1px solid var(--line);border-radius:14px;padding:0;background:var(--surface);color:var(--ink);overflow:hidden;font:400 14px/20px var(--font)}
 .measurement-dialog[open]{display:flex;flex-direction:column}.measurement-dialog::backdrop{background:rgb(36 33 29 / .45)}
 .measurement-header{flex:none;display:grid;grid-template-columns:minmax(0,1fr) max-content minmax(44px,1fr);align-items:center;gap:8px;padding:10px 23px;min-height:64px;background:var(--canvas);box-sizing:border-box}
 .measurement-header h2{font:600 16px/22px var(--font);margin:0!important}.measurement-context{font:400 12px/18px var(--font);color:var(--muted);overflow-wrap:anywhere}
 .measurement-close{justify-self:end;min-height:44px;min-width:44px;padding:5px;background:none;border:0;color:var(--accent);font:500 12px/18px var(--font)}.narrow-close{display:none}
 .measurement-body{flex:1;min-height:0;min-width:0;overflow:auto;overflow-wrap:anywhere;padding:34px 23px 20px}
 .measurement-body h3{font:600 18px/24px var(--font);margin:0 0 12px!important}.measurement-body .measurement-note{font:400 13px/19px var(--font);color:var(--muted);margin:0 0 24px!important}
 .measurement-current{margin:18px 0 14px!important}.measurement-fields{display:grid;grid-template-columns:minmax(0,1fr) minmax(82px,.38fr);gap:12px;align-items:end;margin:20px 0 26px}
 .measurement-fields label{min-width:0;color:var(--muted)}.measurement-fields :is(input,select){min-height:44px;box-sizing:border-box}.clear-option{display:flex!important;align-items:flex-start!important}.clear-option input{flex:none}
 .scope-note{background:var(--canvas);border:1px solid var(--line);border-radius:8px;padding:16px;margin-top:26px!important}
 .measurement-error{color:var(--danger);border:1px solid var(--danger);border-radius:8px;padding:12px}
 .measurement-footer{flex:none;display:flex;align-items:center;justify-content:flex-end;gap:18px;padding:16px 23px 55px;background:var(--surface)}
 .measurement-primary,.measurement-secondary{box-sizing:border-box;min-height:44px;padding:8px 16px;border:1px solid transparent;border-radius:8px;font:500 13px/18px var(--font)}
 .measurement-primary{background:var(--ink);color:var(--surface);border-color:var(--ink)}.measurement-secondary{color:var(--accent);background:var(--surface)}.measurement-primary:disabled{background:var(--subtle);border-color:var(--line);color:var(--muted)}
 .reread{border-color:var(--line);color:var(--ink)}.measurement-dialog :is(button,[tabindex="-1"]):focus-visible,.measurement-trigger:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
 @media(max-width:600px){.measurement-dialog{height:min(720px,100dvh)}.measurement-header{grid-template-columns:minmax(0,1fr) 44px;padding:10px 11px 10px 23px;gap:4px}.measurement-header h2{font:600 18px/24px var(--font)}.measurement-context,.wide-close{display:none}.narrow-close{display:block;font:600 20px/24px var(--font)}.measurement-body{padding:26px 23px 16px}.measurement-footer{justify-content:flex-start;flex-direction:row-reverse;gap:8px;padding:14px 23px 34px}.measurement-primary{flex:1}}
 @media(max-width:359px){.measurement-header,.measurement-body,.measurement-footer{padding-inline:15px}}
</style>
