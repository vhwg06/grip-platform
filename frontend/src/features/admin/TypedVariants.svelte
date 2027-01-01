<script lang="ts">
 import {activePackChoices,packChoiceLabel,variantPackSummary,variantPackRetired,packReferenceId,captureVariantPackIntent,variantPackCurrent,variantPackAcknowledgement,variantPackPostAckReadCurrent,variantPackDeferredReadCurrent,packEditorBlocked,type PackDetails,type VariantPackScope,type VariantPackAck} from './variantPackSelection';
 import {needsDefaultReplacement,defaultReplacementOptions,defaultReplacementCurrent,captureDefaultReplacementIntent,defaultReplacementAcknowledgement,defaultReplacementPostReadCurrent,defaultReplacementParentRequest,defaultReplacementParentConfirmed,defaultReplacementUncertaintyBlocks,defaultReplacementRecoveryRequest,defaultReplacementRecoveryConfirmed,type DefaultReplacementUncertainty,type DefaultReplacementParentRequest,type DefaultReplacementParentReadback,type DefaultReplacementScope,type DefaultReplacementAck} from './defaultVariantReplacement';
 import TechnicalEditor from './TechnicalEditor.svelte';import MediaEditor from './MediaEditor.svelte';
 import {generationPreviewCurrent,generationVisitCurrent,captureNewGenerationRows,captureDimensionSchema,dimensionSchemaAcknowledgement,type GenerationContext,type GenerationPreviewScope} from './variantGenerationScope';
 import {captureManualVariantIntent,manualVariantCurrent,manualVariantAcknowledgement,manualPostAckReadCurrent,manualCreateRejectionCanEdit,type ManualVariantAck} from './manualVariantSelection';
 import {ApiError} from './adminApi';
 import {onDestroy,tick,untrack} from 'svelte';import {Button,StatusBadge} from '../../lib/foundation';import {staff} from './request';import {refs,type Ref} from './refs';import {money} from './catalog';import {labelGenerationResults,type VariantResult} from './variantGenerationResults';import {variantSaleReadinessLabel} from './variantReadinessPresentation';import {canUsePackDimensionRole} from './packDimensionRole';import {beginDimensionOrder,moveOrderedDimension,moveOrderedValue,removeOrderedValue,canSaveDimensionOrder,dimensionOrderPayload,type DimensionOrderDraft} from './dimensionOrder';import {bulkSellingChange,sellingEditChange,sellingEditCurrent,sellingScopeCurrent,type SellingEditSnapshot} from './sellingChange';
 type Value=unknown;type Choice={key:string;label:string;active:boolean;value:Value};
 type Dim={definition_id:string;code:string;label:string;role:string;values:Choice[];kind:string;active:boolean};
 type Schema={revision:number;dimensions:Dim[]};
 type Row={variant_id:string;sku:string;label:string;price_vnd:number;active:boolean;sale_ready?:boolean;stock:number;canonical:string;pack?:string;pack_details?:PackDetails|null;selection:Record<string,Value>};
 type Preview={revision:number;total:number;warning:string|null;rows:{selection:Record<string,Value>;canonical:string;status:string;excluded_reason?:string|null}[]};
 type Media={id:string;path:string;alt:string;primary_image:boolean};type Gallery={revision:number;media:Media[]};
 type MediaMutation={revision:number;media?:Media[];previous_schema_revision?:number;schema_revision?:number};
 type Result=VariantResult;
 const batchGroups=[{status:"updated",label:"Đã cập nhật"},{status:"skipped",label:"Bỏ qua"},{status:"failed",label:"Thất bại"}] as const;
 let resultKind=$state<"generation"|"bulk">("generation");
 let {id,productName='',defaultId='',disabled=false,legacyCount=0,onChange,onSchema,mediaMutation=null}:{id:string;productName?:string;defaultId?:string;disabled?:boolean;legacyCount?:number;mediaMutation?:MediaMutation|null;onChange:{():void|Promise<void>;(request:DefaultReplacementParentRequest):void|Promise<DefaultReplacementParentReadback|void>};onSchema:(r:number)=>void}=$props();
 let gallery=$state<Gallery>({revision:0,media:[]}),bulkMedia=$state<string[]>([]),bulkPrimary=$state(''),mediaOverrides=$state<Record<string,{ids:string[];primary:string}>>({}),bulkPack=$state('');let variantDetails=$state(''),technicalOpen=$state(false);let schema=$state<Schema>({revision:0,dimensions:[]}),rows=$state<Row[]>([]),all=$state<Ref[]>([]),options=$state<Preview|null>(null),selection=$state<string[]>([]),results=$state<Result[]>([]),err=$state(''),msg=$state(''),busy=$state(false),loading=$state(true),readFresh=$state(false),editor=$state(false),definition=$state(''),role=$state('other'),raw=$state(''),unit=$state('mm'),refsSelected=$state<string[]>([]),editId=$state(''),price=$state(0),stock=$state(0),active=$state(false),makeDefault=$state(false),bulkPrice=$state(0),bulkType=$state('price'),checked=$state<string[]>([]);
 let seq=0,routeGeneration=0,alive=true;const root=(k:string)=>'products/'+encodeURIComponent(k)+'/';
 type BulkScope={productId:string;generation:number;sequence:number;revision:number;galleryRevision:number;targets:{id:string;label:string}[]};
 let bulkScope=$state<BulkScope|null>(null),bulkMenu=$state(false),bulkNarrow=$state(false),bulkError=$state(''),bulkInputError=$state(false);
 let bulkDialog=$state<HTMLDialogElement>(),bulkHeading=$state<HTMLElement>(),bulkResultSummary=$state<HTMLElement>(),bulkCommandHeading=$state<HTMLElement>();
 let bulkCurrent=$derived(!!bulkScope&&bulkScope.productId===id&&bulkScope.generation===routeGeneration&&bulkScope.sequence===seq&&bulkScope.revision===schema.revision&&bulkScope.galleryRevision===gallery.revision&&readFresh&&!loading&&!disabled);
 let bulkCanApply=$derived(bulkCurrent&&(!bulkMenu)&&(bulkType!=='pack'||!!bulkPack)&&!busy);
 const bulkCommands=[{key:'price',wide:'Giá bán',narrow:'Đổi giá'},{key:'active',wide:'Trạng thái',narrow:'Đổi trạng thái'},{key:'pack',wide:'Đóng gói',narrow:'Đổi đóng gói'},{key:'media',wide:'Ảnh',narrow:'Ảnh'}];
 function commandSelected(key:string){return key==='active'?(bulkType==='active'||bulkType==='inactive'):bulkType===key;}
 function resetBulkDraft(){bulkType='price';bulkPrice=0;bulkPack='';bulkMedia=[];bulkPrimary='';mediaOverrides={};bulkError='';bulkInputError=false;}
 async function openBulk(){
  if(busy||loading||!readFresh||disabled||!checked.length||bulkScope)return;
  resetBulkDraft();
  bulkNarrow=window.matchMedia('(max-width:600px)').matches;bulkMenu=bulkNarrow;
  const scope:BulkScope={productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision,galleryRevision:gallery.revision,targets:checked.map(vid=>({id:vid,label:rows.find(row=>row.variant_id===vid)?.label||vid}))};
  bulkScope=scope;
  await tick();
  if(alive&&bulkScope?.productId===scope.productId&&bulkScope.generation===scope.generation&&bulkDialog){
   bulkDialog.showModal();bulkHeading?.focus({preventScroll:true});
  }
 }
 async function chooseBulkCommand(key:string){
  if(busy)return;
  bulkType=key;bulkMenu=false;bulkError='';bulkInputError=false;
  await tick();if(bulkNarrow)bulkCommandHeading?.focus({preventScroll:true});
 }
 async function backBulkMenu(){if(busy)return;bulkMenu=true;bulkError='';bulkInputError=false;await tick();bulkHeading?.focus({preventScroll:true});}
 function dismissBulk(event?:Event){event?.preventDefault();if(busy)return;closeBulk();}
 function closeBulk(){bulkDialog?.close();bulkScope=null;resetBulkDraft();}
 let orderDraft=$state<DimensionOrderDraft|null>(null);
 let sellingEdit=$state<SellingEditSnapshot|null>(null);
 let replacementScope=$state<DefaultReplacementScope|null>(null),replacementId=$state(''),replacementUncertainty=$state<DefaultReplacementUncertainty|null>(null);
 let replacementUncertain=$derived(defaultReplacementUncertaintyBlocks(replacementUncertainty,generationContext(),editId));
 let replacementNeeded=$derived(!!sellingEdit&&needsDefaultReplacement(sellingEdit,{price_vnd:price,stock,active,makeDefault}));
 let replacementOptions=$derived(defaultReplacementOptions(rows,editId));
 let replacementCurrent=$derived(!!replacementScope&&defaultReplacementCurrent(replacementScope,generationContext(),defaultId,sellingEdit,rows));
 let previewScope=$state<GenerationPreviewScope|null>(null);
 let previewDialog=$state<HTMLDialogElement>(),previewHeading=$state<HTMLElement>(),variantError=$state<HTMLElement>(),previewFailure=$state('');
 let previewOpener:HTMLElement|null=null;
 let previewCurrent=$derived(!!options&&!!previewScope&&generationPreviewCurrent(previewScope,generationContext(),options.revision));
 let previewRows=$derived(options?[...options.rows.filter(row=>row.status==='existing'),...options.rows.filter(row=>row.status!=='existing'&&row.status!=='excluded'),...options.rows.filter(row=>row.status==='excluded')]:[]);
 let previewExisting=$derived(options?.rows.filter(row=>row.status==='existing').length??0);
 let previewNew=$derived(options?.rows.filter(row=>row.status==='new').length??0);
 let previewExcluded=$derived(options?.rows.filter(row=>row.status==='excluded').length??0);
 let manualSchemaFresh=$state(false),manualScope=$state<GenerationPreviewScope|null>(null),manualKeys=$state<Record<string,string>>({}),manualSku=$state(''),manualLabel=$state('');
 let packSchemaFresh=$state(false),packScope=$state<VariantPackScope|null>(null),packChoice=$state(''),deferredPackAck=$state<{scope:VariantPackScope;revision:number}|null>(null);
 let replacementRecoveryBlocked=$derived(!!manualScope||!!orderDraft||editor||!!packScope||technicalOpen||rows.some(row=>row.variant_id===variantDetails)||!!editId&&editId!==replacementUncertainty?.scope.variantId);
 let packDimension=$derived(schema.dimensions.some(d=>d.role==='pack'));
 let packRow=$derived(rows.find(row=>row.variant_id===packScope?.variantId));
 let packOptions=$derived(activePackChoices(all));
 let packReadReady=$derived(readFresh&&manualSchemaFresh&&packSchemaFresh&&!deferredPackAck);
 let packBlockedByEditor=$derived(packEditorBlocked(!!manualScope,!!orderDraft,editor,!!editId,technicalOpen,rows.some(row=>row.variant_id===variantDetails),manualSchemaFresh));
 let packCurrent=$derived(!!packScope&&variantPackCurrent(packScope,packContext(),packRow,packDimension));
 let packCanSave=$derived(!!packScope&&!packBlockedByEditor&&!!captureVariantPackIntent(packScope,packContext(),packRow,packDimension,all,packChoice));
 let manualCurrent=$derived(!!manualScope&&manualVariantCurrent(manualScope,manualContext()));
 let manualCanCreate=$derived(!!manualScope&&!editor&&!orderDraft&&!!captureManualVariantIntent(manualScope,manualContext(),schema.dimensions,manualKeys,manualSku,manualLabel));
 let orderCurrent=$derived(!!orderDraft&&orderDraft.productId===id&&orderDraft.revision===schema.revision&&readFresh&&!loading&&!disabled);
 let orderCanSave=$derived(!!orderDraft&&orderCurrent&&canSaveDimensionOrder(orderDraft,id,schema.revision,schema.dimensions));
 let groupedResults=$derived(batchGroups.map(group=>({...group,items:results.filter(r=>r.status===group.status)})));
 let definitionRef=$derived(all.find(x=>x.id===definition)),packRoleAllowed=$derived(canUsePackDimensionRole(role,definitionRef)),refChoices=$derived(all.filter(x=>x.active&&(definitionRef?.value_kind==='enum'?x.kind==='option'&&x.parent_id===definition:definitionRef?.target_kind===x.kind)));
 function generationContext():GenerationContext{return {productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision,alive,readFresh,loading,disabled};}
 function manualContext():GenerationContext{return {...generationContext(),readFresh:readFresh&&manualSchemaFresh};}
 function packContext():GenerationContext{return {...generationContext(),readFresh:packReadReady};}
 function clearDefaultReplacement(){replacementScope=null;replacementId='';}
 function clearPack(){packScope=null;packChoice='';}
 async function rereadPack(){
  if(busy||loading||!alive||disabled||packBlockedByEditor)return;
  const deferred=deferredPackAck,key=id,nextRead=seq+1;
  if(!deferred){void reload(key);return;}
  await reload(key);
  if(deferredPackAck===deferred&&!packBlockedByEditor&&variantPackDeferredReadCurrent(deferred.scope,generationContext(),nextRead,deferred.revision)){
   deferredPackAck=null;msg='Đã đọc lại quy cách bán hiện tại.';onChange();
  }
 }
 function openPack(row:Row){
  if(busy||loading||!packReadReady||packBlockedByEditor||disabled||packDimension||schema.revision<=0||packScope||!rows.some(r=>r.variant_id===row.variant_id))return;
  packScope={productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision,variantId:row.variant_id,currentPackId:packReferenceId(row.pack_details)};packChoice='';
 }
 function clearPreview(){previewDialog?.close();options=null;previewScope=null;selection=[];previewFailure='';}
 function canRestorePreviewFocus(opener:HTMLElement|null){
  const active=document.activeElement;
  return active===document.body||active===opener||active===null;
 }
 async function dismissPreview(event?:Event){
  event?.preventDefault();if(busy)return;
  const scope=previewScope,opener=previewOpener;clearPreview();await tick();
  if(scope&&generationVisitCurrent(scope,generationContext())&&opener?.isConnected&&canRestorePreviewFocus(opener))opener.focus({preventScroll:true});
 }
 function clearManual(){manualScope=null;manualKeys={};manualSku='';manualLabel='';}
 function rereadManual(){if(busy||loading||!alive||disabled)return;void reload(id);}
 function openManual(){if(busy||loading||!readFresh||!manualSchemaFresh||disabled||!schema.revision||editor||orderDraft)return;clearManual();manualScope={productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision};}
 // Do not expose a schema with stale/unknown variant rows or call onSchema from a superseded read.
 async function reload(key:string){
  const n=++seq,visit={productId:key,generation:routeGeneration,sequence:n,revision:schema.revision};
  const current=()=>n===seq&&generationVisitCurrent(visit,generationContext());
  loading=true;readFresh=false;manualSchemaFresh=false;packSchemaFresh=false;err='';clearPreview();clearManual();clearPack();clearDefaultReplacement();
  try{
   const [s,r,g]=await Promise.all([staff<Schema>(root(key)+'dimensions'),refs(),staff<Gallery>(root(key)+'gallery')]);
   if(!current())return;
   const v=s.revision>0?await staff<{revision:number;variants:Row[]}>(root(key)+'typed-variants'):null;
   if(!current())return;
   if(v&&v.revision!==s.revision)throw Error('Dữ liệu phiên bản đã thay đổi trong khi tải. Tải lại để xem trạng thái mới nhất.');
   schema=s;all=r;gallery=g;rows=v?.variants??[];readFresh=true;manualSchemaFresh=true;packSchemaFresh=true;onSchema(s.revision);
  }catch(e){if(current())err=(e as Error).message;}finally{if(current())loading=false;}
 }
 onDestroy(()=>{alive=false;routeGeneration++;seq++;});
 $effect(()=>{const k=id;untrack(()=>{
  routeGeneration++;clearPreview();clearManual();clearPack();clearDefaultReplacement();replacementUncertainty=null;deferredPackAck=null;results=[];resultKind="generation";editor=false;orderDraft=null;editId='';sellingEdit=null;technicalOpen=false;
  // These selections refer to this ProductModel's exact variant/media identities.
  closeBulk();checked=[];msg='';void reload(k);
 });});
 let seenMedia:MediaMutation|null=null;
 $effect(()=>{const m=mediaMutation;if(!m||m===seenMedia)return;seenMedia=m;untrack(()=>{
  // The acknowledged gallery mutation is newer than any still-pending snapshot.
  // Supersede that read rather than letting its old schema/gallery overwrite this event.
  if(loading){clearPreview();void reload(id);return;}
  if(m.media)gallery={revision:m.revision,media:m.media};if(typeof m.previous_schema_revision==='number'&&typeof m.schema_revision==='number'){if(schema.revision===m.previous_schema_revision){schema={...schema,revision:m.schema_revision};onSchema(m.schema_revision);clearPreview();clearManual();clearPack();}else if(schema.revision!==m.schema_revision){manualSchemaFresh=false;packSchemaFresh=false;clearPreview();clearManual();clearPack();err='Dữ liệu có thay đổi đồng thời. Tải lại trước khi lưu phiên bản.';}}});});
 const values=(ds:Dim[])=>ds.map(d=>({definition_id:d.definition_id,role:d.role,values:d.values.map(v=>v.value)}));
 async function setSchema(ds:{definition_id:string;role:string;values:Value[]}[]){
  if(busy||loading||!readFresh||disabled)return;
  const scope:GenerationPreviewScope={productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision};
  const current=()=>generationPreviewCurrent(scope,generationContext(),scope.revision);
  busy=true;err='';msg='';
  try{
   const dimensions=captureDimensionSchema(ds);
   const next=await staff<Schema>(root(scope.productId)+'dimensions','PUT',{revision:scope.revision,dimensions});
   const decision=dimensionSchemaAcknowledgement(scope,generationContext(),next?.revision);
   // Do not refresh or clear work from a newer visit/read just because the
   // command was acknowledged. Any already pending read owns that context.
   if(decision==='ignore')return;
   if(decision==='read-required'||!Array.isArray(next?.dimensions)){
    readFresh=false;err='Chưa xác nhận được cấu hình đã lưu. Tải lại trước khi tiếp tục.';return;
   }
   schema=next;manualSchemaFresh=false;packSchemaFresh=false;clearPreview();clearManual();clearPack();msg='Đã lưu nhóm phiên bản.';definition='';raw='';refsSelected=[];editor=false;orderDraft=null;
   onSchema(next.revision);
   if(generationVisitCurrent(scope,generationContext())&&seq===scope.sequence&&schema.revision===next.revision&&readFresh&&!loading&&!disabled)await reload(scope.productId);
  }catch(e){if(current())err=(e as Error).message;}finally{if(alive)busy=false;}
 }
 function beginOrder(){if(busy||loading||!readFresh||disabled||editor||!schema.dimensions.length)return;orderDraft=beginDimensionOrder(id,schema.revision,schema.dimensions);}
 function shiftGroup(key:string,direction:-1|1){if(orderDraft&&orderCurrent&&!busy)orderDraft=moveOrderedDimension(orderDraft,key,direction);}
 function shiftValue(key:string,option:string,direction:-1|1){if(orderDraft&&orderCurrent&&!busy)orderDraft=moveOrderedValue(orderDraft,key,option,direction);}
 function omitValue(key:string,option:string){if(orderDraft&&orderCurrent&&!busy)orderDraft=removeOrderedValue(orderDraft,key,option);}
 function saveOrder(){const draft=orderDraft;if(!draft||!orderCurrent||busy||!canSaveDimensionOrder(draft,id,schema.revision,schema.dimensions))return;void setSchema(dimensionOrderPayload(draft));}

 function addDimension(){try{if(!definitionRef)throw Error('Chọn định nghĩa.');if(!canUsePackDimensionRole(role,definitionRef))throw Error('Nhóm quy cách bán cần định nghĩa tham chiếu đến Pack.');const kind=definitionRef.value_kind;let vs:Value[]=kind==='enum'||kind==='master_reference'?refsSelected:kind==='boolean'?[true,false]:kind==='number'?raw.split(',').map(v=>{if(!v.trim()||!Number.isFinite(Number(v))||Number(v)<0)throw Error('Kiểm tra độ dài.');return{amount:Number(v),unit};}):raw.split(',').map(v=>v.trim()).filter(Boolean);
 if(!vs.length)throw Error('Chọn ít nhất một giá trị.');const existing=values(schema.dimensions),i=existing.findIndex(d=>d.definition_id===definition);if(i>=0)existing[i]={definition_id:definition,role,values:[...existing[i].values,...vs.filter(v=>!existing[i].values.some(x=>JSON.stringify(x)===JSON.stringify(v)))]};else existing.push({definition_id:definition,role,values:vs});void setSchema(existing);}catch(e){err=(e as Error).message;}}
 async function preview(event:MouseEvent){
  if(busy||loading||!readFresh||disabled||!schema.revision)return;
  const scope:GenerationPreviewScope={productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision};
  const opener=event.currentTarget as HTMLElement;previewOpener=opener;
  busy=true;err='';clearPreview();
  try{
   const reply=await staff<Preview>(root(scope.productId)+'combinations/preview','POST',{});
   // A superseding local read/revision silently invalidates both replies and
   // errors. Only a remote revision mismatch on the current scope needs an alert.
   if(!generationPreviewCurrent(scope,generationContext(),scope.revision))return;
   if(reply.revision!==scope.revision){
    const expected=seq+1;await reload(scope.productId);
    if(generationVisitCurrent(scope,generationContext())&&seq===expected)err='Cấu hình đã thay đổi. Đã yêu cầu đọc lại; xem trước lại tổ hợp.';
    return;
   }
   // While the read-only preview was in flight the operator may have moved
   // focus elsewhere in this workspace. Do not open an unsolicited modal.
   if(!opener.isConnected||!canRestorePreviewFocus(opener))return;
   options=reply;previewScope=scope;await tick();
   if(generationPreviewCurrent(scope,generationContext(),reply.revision)&&previewDialog&&canRestorePreviewFocus(opener)){
    previewDialog.showModal();previewHeading?.focus({preventScroll:true});
   }else if(previewScope?.productId===scope.productId&&previewScope.generation===scope.generation&&previewScope.sequence===scope.sequence)clearPreview();
  }catch(e){if(generationPreviewCurrent(scope,generationContext(),scope.revision))err=(e as Error).message;}
  finally{if(alive)busy=false;}
 }
 function labelFor(s:Record<string,Value>){return schema.dimensions.map(d=>d.values.find(v=>JSON.stringify(v.value)===JSON.stringify(s[d.definition_id]))?.label||'—').join(' · ')||'Tiêu chuẩn';}
 async function generate(){
  const approved=options,scope=previewScope;
  if(busy||!approved||!scope)return;
  const current=()=>generationVisitCurrent(scope,generationContext());
  if(!generationPreviewCurrent(scope,generationContext(),approved.revision)){clearPreview();err='Cấu hình đã thay đổi. Xem trước lại tổ hợp.';return;}
  const selected=[...selection];if(!selected.length)return;
  const key=scope.productId,revision=scope.revision;
  busy=true;err='';previewFailure='';
  const opener=previewOpener;
  let focusDestination:'result'|'error'|null=null,readSequence=0;
  try{
   const requested=captureNewGenerationRows(approved.rows,selected);
   if(!requested){previewFailure='Chọn lại tổ hợp mới.';return;}
   const labels=requested.map(row=>labelFor(row.selection));
   const result=await staff<{revision:number;results:Result[]}>(root(key)+'combinations/generate','POST',{revision,selected:requested.map(row=>row.selection)});
   if(!current())return;
   // Preserve indexed results (including existing/failed items). The original
   // fresh visit owns this response and the ensuing authoritative read.
   results=labelGenerationResults(result.results,labels);resultKind='generation';msg='Đã nhận kết quả tạo phiên bản; xem từng kết quả bên dưới.';
   clearPreview();readSequence=seq+1;await reload(key);
   if(current()&&seq===readSequence){focusDestination=readFresh?'result':'error';if(readFresh)onChange();}
  }catch(e){
   if(!current())return;
   // Known validation errors may be corrected from the still-open selection.
   // Stale revisions and unknown outcomes cannot be blindly sent a second time.
   if(e instanceof ApiError&&(e.status===400||e.status===422)&&generationPreviewCurrent(scope,generationContext(),approved.revision)){
    previewFailure=e.message;return;
   }
   const failure=(e as Error).message;
   clearPreview();readSequence=seq+1;await reload(key);
   if(current()&&seq===readSequence){
    err=failure+' · '+(readFresh?'Đã đọc lại cấu hình hiện tại. Xem trước lại trước khi tạo tiếp.':'Chưa xác nhận được kết quả hoặc cấu hình. Tải lại trước khi tạo tiếp.');
    focusDestination='error';
   }
  }finally{
   if(alive)busy=false;
   if(focusDestination){await tick();if(current()&&seq===readSequence&&canRestorePreviewFocus(opener)){
    if(focusDestination==='result')bulkResultSummary?.focus({preventScroll:true});
    else variantError?.focus({preventScroll:true});
   }}
  }
 }
 async function createManual(){
  if(busy||!manualScope||editor||orderDraft)return;
  const intent=captureManualVariantIntent(manualScope,manualContext(),schema.dimensions,manualKeys,manualSku,manualLabel);
  if(!intent)return;
  busy=true;err='';msg='';
  try{
   const reply=await staff<ManualVariantAck>(root(intent.scope.productId)+'variants/create','POST',intent.payload);
   const decision=manualVariantAcknowledgement(intent.scope,manualContext(),reply);
   if(decision==='ignore')return;
   if(decision==='read-required'){manualSchemaFresh=false;err='Chưa xác nhận được phiên bản đã tạo. Tải lại trước khi tiếp tục.';return;}
   results=labelGenerationResults([{index:0,status:reply.status,variant_id:reply.variant_id}],[intent.combinationLabel]);resultKind='generation';msg='Đã nhận kết quả tạo một phiên bản; xem kết quả bên dưới.';
   clearManual();clearPreview();const reloadSequence=seq+1;await reload(intent.scope.productId);
   if(manualPostAckReadCurrent(intent.scope,manualContext(),reloadSequence,reply.revision))onChange();
  }catch(e){if(manualVariantCurrent(intent.scope,manualContext())){
   err=(e as Error).message;
   if(!(e instanceof ApiError&&manualCreateRejectionCanEdit(e.status,e.message))){manualSchemaFresh=false;err=(err?err+' · ':'')+'Chưa xác nhận được kết quả hoặc cấu hình. Tải lại trước khi tạo tiếp.';}
  }}finally{if(alive)busy=false;}
 }
 async function savePack(){
  if(busy||!packScope||packBlockedByEditor)return;
  const intent=captureVariantPackIntent(packScope,packContext(),packRow,packDimension,all,packChoice);
  if(!intent)return;
  busy=true;err='';msg='';
  try{
   const reply=await staff<VariantPackAck>(root(intent.scope.productId)+'typed-variants/'+encodeURIComponent(intent.scope.variantId)+'/pack','PUT',intent.payload);
   const decision=variantPackAcknowledgement(intent,packContext(),packRow,packDimension,reply,packBlockedByEditor);
   if(decision==='ignore')return;
   if(decision==='read-required'){packSchemaFresh=false;err='Chưa xác nhận được quy cách bán đã lưu. Tải lại trước khi tiếp tục.';return;}
   msg='Đã lưu quy cách bán cho phiên bản.';clearPack();
   if(decision==='saved-read-deferred'){packSchemaFresh=false;deferredPackAck={scope:intent.scope,revision:reply.revision};msg+=' Hoàn tất hoặc đóng mục đang chỉnh sửa, rồi tải lại quy cách bán. Không cần lưu lại.';return;}
   const reloadSequence=seq+1;await reload(intent.scope.productId);
   if(variantPackPostAckReadCurrent(intent.scope,packContext(),reloadSequence,reply.revision))onChange();
  }catch(e){
   if(variantPackCurrent(intent.scope,packContext(),packRow,packDimension)){
    packSchemaFresh=false;err=(e as Error).message+' · Tải lại trước khi lưu quy cách bán tiếp.';
   }
  }finally{if(alive)busy=false;}
 }
 function edit(r:Row){
  if(busy||loading||!readFresh||disabled)return;
  editId=r.variant_id;price=r.price_vnd;stock=r.stock;active=r.active;makeDefault=defaultId===r.variant_id;
  sellingEdit={productId:id,variantId:r.variant_id,revision:schema.revision,price_vnd:price,stock,active,makeDefault};
  clearDefaultReplacement();if(makeDefault)replacementScope={productId:id,generation:routeGeneration,sequence:seq,revision:schema.revision,variantId:r.variant_id,defaultId};
 }
 async function update(){
  if(busy||!editId||loading||!readFresh||disabled||replacementUncertain)return;
  const snapshot=sellingEdit,key=id,vid=editId,n=seq,scope={productId:id,generation:routeGeneration};
  const current=()=>sellingScopeCurrent(scope,id,routeGeneration,alive);
  if(!snapshot||!sellingEditCurrent(snapshot,key,vid,schema.revision)){err='Phiên bản đã thay đổi. Tải lại và chỉnh sửa lại.';return;}
  if(needsDefaultReplacement(snapshot,{price_vnd:price,stock,active,makeDefault})){await replaceDefaultVariant(snapshot);return;}
  busy=true;err='';msg='';
  try{
   const change=sellingEditChange(snapshot,{price_vnd:price,stock,active,makeDefault});
   if(!Object.keys(change).length){msg='Không có thay đổi cần lưu.';editId='';sellingEdit=null;return;}
   await staff(root(key)+'typed-variants/'+encodeURIComponent(vid),'PUT',{revision:snapshot.revision,...change});
   if(!current())return;
   if(n!==seq){editId='';sellingEdit=null;await reload(key);if(current())onChange();return;}
   msg='Đã cập nhật phiên bản.';editId='';sellingEdit=null;await reload(key);if(current())onChange();
  }catch(e){if(current()&&n===seq)err=(e as Error).message;}finally{if(alive)busy=false;}
 }
 async function replaceDefaultVariant(snapshot:SellingEditSnapshot){
  if(busy||!replacementScope||replacementUncertain)return;
  let intent;
  try{intent=captureDefaultReplacementIntent(replacementScope,generationContext(),defaultId,snapshot,{price_vnd:price,stock,active,makeDefault},rows,replacementId);}
  catch(e){err=(e as Error).message;return;}
  if(!intent){err='Chọn một phiên bản sẵn sàng bán khác hoặc tải lại cấu hình.';return;}
  busy=true;err='';msg='';
  try{
   const reply=await staff<DefaultReplacementAck>(root(intent.scope.productId)+'typed-variants/'+encodeURIComponent(intent.scope.variantId),'PUT',intent.payload);
   const decision=defaultReplacementAcknowledgement(intent,generationContext(),defaultId,sellingEdit,rows,reply);
   if(decision==='ignore')return;
   if(decision==='read-required'){replacementScope=null;replacementUncertainty={scope:{...intent.scope},minimumRevision:intent.scope.revision};err='Chưa xác nhận được kết quả thay phiên bản mặc định. Tải lại trước khi tiếp tục.';return;}
   msg='Đã nhận phản hồi cập nhật phiên bản. Đang đọc lại phiên bản mặc định.';
   replacementUncertainty={scope:{...intent.scope},minimumRevision:reply.revision};
   editId='';sellingEdit=null;clearDefaultReplacement();
   const reloadSequence=seq+1;await reload(intent.scope.productId);
   const parentRequest=defaultReplacementParentRequest(intent.scope,generationContext(),reloadSequence,reply.revision);
   if(parentRequest){
    let parentReadback:DefaultReplacementParentReadback|void=undefined;try{parentReadback=await onChange(parentRequest);}catch{/* Retain the acknowledged result without claiming a default read. */}
    if(defaultReplacementPostReadCurrent(intent.scope,generationContext(),reloadSequence,reply.revision)){
     if(defaultReplacementParentConfirmed(intent,generationContext(),reloadSequence,reply.revision,parentReadback,rows)){replacementUncertainty=null;msg='Đã đọc lại phiên bản mặc định thay thế.';}
     else msg='Đã nhận phản hồi cập nhật nhưng chưa xác nhận được phiên bản mặc định thay thế. Đọc lại phiên bản mặc định.';
    }
   }else if(generationVisitCurrent(intent.scope,generationContext())&&seq===reloadSequence){
    msg='Đã nhận phản hồi cập nhật nhưng chưa đọc lại được phiên bản mặc định. Đọc lại phiên bản mặc định.';
   }
  }catch(e){
   if(defaultReplacementCurrent(intent.scope,generationContext(),defaultId,sellingEdit,rows)){
    replacementScope=null;replacementUncertainty={scope:{...intent.scope},minimumRevision:intent.scope.revision};err=(e as Error).message+' · Tải lại trước khi thay phiên bản mặc định tiếp.';
   }
  }finally{if(alive)busy=false;}
 }
 async function rereadDefaultReplacement(){
  const pending=replacementUncertainty;
  if(!pending||busy||loading||disabled||replacementRecoveryBlocked||!generationVisitCurrent(pending.scope,generationContext()))return;
  editId='';sellingEdit=null;clearDefaultReplacement();busy=true;err='';
  const rereadSequence=seq+1,stillCurrent=()=>replacementUncertainty===pending&&generationVisitCurrent(pending.scope,generationContext())&&seq===rereadSequence;
  try{
   await reload(pending.scope.productId);
   const request=defaultReplacementRecoveryRequest(pending,generationContext(),rereadSequence);
   if(!request){if(stillCurrent())msg='Chưa đọc lại được phiên bản mặc định. Thử đọc lại dữ liệu.';return;}
   const result=await onChange(request);
   if(stillCurrent()&&defaultReplacementRecoveryConfirmed(pending,generationContext(),rereadSequence,result,rows)){
    replacementUncertainty=null;msg='Đã đọc lại phiên bản mặc định hiện tại. Kiểm tra trạng thái trước khi quyết định thao tác tiếp.';
   }else if(stillCurrent())msg='Chưa xác nhận được phiên bản mặc định hiện tại. Thử đọc lại dữ liệu.';
  }catch(e){if(stillCurrent())err=(e as Error).message+' · Chưa xác nhận được phiên bản mặc định hiện tại.';}
  finally{if(alive)busy=false;}
 }
 function overrideMedia(vid:string,enabled:boolean){if(enabled)mediaOverrides[vid]={ids:[...bulkMedia],primary:bulkPrimary};else delete mediaOverrides[vid];}
 function moveMedia(vid:string,i:number,delta:number){const o=mediaOverrides[vid];const ordered=[...o.ids];[ordered[i],ordered[i+delta]]=[ordered[i+delta],ordered[i]];o.ids=ordered;}
 async function bulk(){
  if(!bulkScope||!bulkCanApply)return;
  const key=id,mode=bulkType,targets=bulkScope.targets.map(row=>row.id),packId=bulkPack,pickedPrice=bulkPrice,scope={productId:id,generation:routeGeneration};
  const current=()=>sellingScopeCurrent(scope,id,routeGeneration,alive);
  // Keep invalid local input editable. No read or write is necessary until
  // a semantic command exists; transport/ack failures instead require reread.
  let change:ReturnType<typeof bulkSellingChange>|null=null;
  bulkError='';bulkInputError=false;
  try{if(mode!=='media'&&mode!=='pack')change=bulkSellingChange(mode,pickedPrice);}
  catch(e){bulkError=(e as Error).message;bulkInputError=mode==='price';await tick();if(current()&&bulkInputError)bulkDialog?.querySelector<HTMLInputElement>('.bulk-price-input')?.focus();return;}
  const visibleIds=new Set(rows.map(r=>r.variant_id));let revision=schema.revision;
  busy=true;err='';msg='';const outcome:Result[]=[];
  try{
   if(mode==='media'){
    const reply=await staff<{revision:number;results:Result[]}>(root(key)+'typed-variants/bulk-media','POST',{revision:gallery.revision,items:targets.map(variant_id=>{const o=mediaOverrides[variant_id];const ids=o?.ids??bulkMedia,primary=o?.primary??bulkPrimary;return{variant_id,images:ids.map(media_id=>({media_id,primary_image:media_id===primary}))};})});
    if(!current())return;
    outcome.push(...reply.results);
   }else{
    for(const [i,vid] of targets.entries()){
     if(!current())return;
     if(!visibleIds.has(vid)){outcome.push({index:i,status:'skipped',variant_id:vid,error:'Phiên bản không còn trong danh sách đã đọc.'});continue;}
     try{
      const route=root(key)+'typed-variants/'+encodeURIComponent(vid);
      const reply=mode==='pack'?await staff<{revision:number}>(route+'/pack','PUT',{revision,pack_id:packId}):await staff<{revision:number}>(route,'PUT',{revision,...(change??{})});
      if(!current())return;
      revision=reply.revision;outcome.push({index:i,status:'updated',variant_id:vid});
     }catch(e){if(!current())return;outcome.push({index:i,status:'failed',variant_id:vid,error:(e as Error).message});}
    }
   }
   if(!current())return;
   results=outcome;resultKind='bulk';msg='Đã xử lý từng dòng; xem kết quả.';
   await reload(key);
   if(current()){
    closeBulk();checked=[];await tick();if(current())bulkResultSummary?.focus();
    if(current())onChange();
   }
  }catch(e){if(current()){bulkError=(e as Error).message;await reload(key);}}finally{if(alive)busy=false;}
 }
</script>
<section class="panel variant-workspace"><h2>Lựa chọn</h2><p class="muted">Nhóm và tổ hợp phiên bản</p>{#if err}<p class="error-msg" role="alert" bind:this={variantError} tabindex="-1">{err} <button class="textlink" onclick={()=>{editId='';clearPreview();void reload(id);}}>Tải lại</button></p>{/if}{#if msg}<p role="status">{msg}</p>{/if}
{#if loading}<p role="status">Đang tải cấu hình…</p>{:else if !readFresh}<p role="status" class="muted">Chưa đọc được cấu hình và danh sách phiên bản. Tải lại trước khi tiếp tục.</p>{:else if !schema.revision}
 <p class="muted">Mô hình chưa cấu hình tổ hợp có kiểu dữ liệu.</p>{#if !disabled && !legacyCount}<Button compact variant="secondary" disabled={busy} onclick={()=>setSchema([])}>Bắt đầu cấu hình phiên bản</Button>{:else if legacyCount}<p>Phiên bản có sẵn giữ nguyên SKU. Tạo bản nháp mới để cấu hình nhóm có kiểu dữ liệu.</p>{/if}
{:else}
 {#each schema.dimensions as d}<div class="dimension-row"><div><b>{d.label}</b><small class="dimension-options">{#each d.values as v,i (v.key)}{#if i>0}<span class="option-separator"> · </span>{/if}<span class="dimension-chip">{v.label}{v.active?'':' (ngừng dùng)'}</span>{/each}</small></div>{#if !disabled}<Button compact variant="secondary" disabled={busy||!!orderDraft} onclick={()=>{definition=d.definition_id;role=d.role;editor=true;raw='';refsSelected=[];}}>Thêm giá trị</Button><Button compact variant="ghost" disabled={rows.length>0||busy||!!orderDraft} onclick={()=>setSchema(values(schema.dimensions.filter(x=>x.definition_id!==d.definition_id)))}>Bỏ nhóm</Button>{/if}</div>{:else}<p>Sản phẩm có thể dùng một phiên bản tiêu chuẩn.</p>{/each}
 {#if !disabled}
 <div class="actions"><Button compact variant="secondary" disabled={busy||!!orderDraft} onclick={()=>{editor=!editor;definition='';raw='';refsSelected=[];}}>Thêm nhóm</Button><Button compact variant="secondary" disabled={busy||!!orderDraft} aria-haspopup="dialog" onclick={preview}>Xem trước tổ hợp</Button>{#if !manualScope}{#if manualSchemaFresh}<Button compact variant="secondary" disabled={busy||!!orderDraft||editor} onclick={openManual}>Tạo thủ công</Button>{:else}<Button compact variant="secondary" disabled={busy} onclick={rereadManual}>Tải lại cấu hình</Button>{/if}{/if}{#if schema.dimensions.length&&!orderDraft}<Button compact variant="ghost" disabled={busy||editor} onclick={beginOrder}>Sắp xếp nhóm và giá trị</Button>{/if}</div>
 {#if orderDraft}
  <section class="inset panel order-editor" aria-label="Sắp xếp nhóm và giá trị">
   <h3>Sắp xếp nhóm và giá trị</h3><p class="muted">Thứ tự chỉ thay đổi cách hiển thị. Chỉ bỏ giá trị chưa được phiên bản sử dụng; hệ thống kiểm tra khi lưu.</p>
   {#if !orderCurrent}<p class="error-msg" role="alert">Cấu hình đã thay đổi. Hủy rồi mở lại để sắp xếp theo dữ liệu mới nhất.</p>{/if}
   <ol class="order-groups">{#each orderDraft.dimensions as d,i (d.definition_id)}
    <li><div class="order-line"><strong>{d.label}</strong><div class="order-buttons">
     <Button compact variant="ghost" aria-label={'Đưa nhóm '+d.label+' lên'} disabled={!orderCurrent||busy||i===0} onclick={()=>shiftGroup(d.definition_id,-1)}>Lên</Button>
     <Button compact variant="ghost" aria-label={'Đưa nhóm '+d.label+' xuống'} disabled={!orderCurrent||busy||i===(orderDraft?.dimensions.length??0)-1} onclick={()=>shiftGroup(d.definition_id,1)}>Xuống</Button>
    </div></div>
    <ol class="order-values">{#each d.values as v,j (v.key)}
     <li><div class="order-line"><span>{v.label}{v.active?'':' (ngừng dùng)'}</span><div class="order-buttons">
      <Button compact variant="ghost" aria-label={'Đưa '+v.label+' trong '+d.label+' lên'} disabled={!orderCurrent||busy||j===0} onclick={()=>shiftValue(d.definition_id,v.key,-1)}>Lên</Button>
      <Button compact variant="ghost" aria-label={'Đưa '+v.label+' trong '+d.label+' xuống'} disabled={!orderCurrent||busy||j===d.values.length-1} onclick={()=>shiftValue(d.definition_id,v.key,1)}>Xuống</Button>
      <Button compact variant="ghost" aria-label={'Bỏ '+v.label+' khỏi '+d.label} disabled={!orderCurrent||busy||d.values.length<=1} onclick={()=>omitValue(d.definition_id,v.key)}>Bỏ</Button>
     </div></div></li>
    {/each}</ol></li>
   {/each}</ol>
   <div class="actions"><Button compact disabled={busy||!orderCanSave} onclick={saveOrder}>Lưu sắp xếp và giá trị</Button><Button compact variant="ghost" disabled={busy} onclick={()=>orderDraft=null}>Hủy</Button></div>
  </section>
 {/if}
 {#if editor}<div class="inset panel"><label>Định nghĩa nhóm<select bind:value={definition} onchange={()=>{raw='';refsSelected=[];}}><option value="">Chọn thuộc tính</option>{#each all.filter(x=>x.active&&x.kind==='definition') as d}<option value={d.id}>{d.name}</option>{/each}</select></label><label>Vai trò<select bind:value={role}><option value="other">Khác</option><option value="finish">Hoàn thiện</option><option value="size">Kích thước</option><option value="pack">Quy cách bán</option></select></label>
 {#if definitionRef?.value_kind==='enum'||definitionRef?.value_kind==='master_reference'}{#each refChoices as c}<label class="check"><input type="checkbox" bind:group={refsSelected} value={c.id}/>{c.name}</label>{/each}
 {:else if definitionRef?.value_kind==='number'}<label>Giá trị độ dài (phân cách dấu phẩy)<input bind:value={raw}/></label><label>Đơn vị<select bind:value={unit}><option>mm</option><option>cm</option></select></label>
 {:else if definitionRef?.value_kind==='boolean'}<p>Có / Không</p>{:else if definitionRef}<label>Giá trị phân cách dấu phẩy<input bind:value={raw}/></label>{/if}{#if !packRoleAllowed}<p role="status" class="error-msg">Nhóm quy cách bán cần định nghĩa tham chiếu đến Pack. Chọn định nghĩa hoặc vai trò khác.</p>{/if}<Button compact disabled={!definition||busy||!packRoleAllowed} onclick={addDimension}>Lưu nhóm</Button></div>{/if}
 {#if manualScope}<section class="inset panel" aria-label="Tạo thủ công một phiên bản"><h3>Tạo thủ công</h3><p class="muted">Chọn đúng một giá trị cho mỗi nhóm. Chỉ tạo phiên bản này, không tạo các tổ hợp khác.</p>
 {#if !manualCurrent}<p role="alert" class="error-msg">Cần tải lại cấu hình trước khi tạo tiếp. Các giá trị đang nhập chưa được xác nhận.</p><Button compact variant="secondary" disabled={busy} onclick={rereadManual}>Tải lại và bỏ giá trị đang nhập</Button>{/if}
 {#each schema.dimensions as d (d.definition_id)}<label>{d.label}<select bind:value={manualKeys[d.definition_id]} disabled={!manualCurrent||busy||!d.active}><option value="">Chọn giá trị</option>{#each d.values.filter(v=>v.active) as v (v.key)}<option value={v.key}>{v.label}</option>{/each}</select></label>{#if !d.active||!d.values.some(v=>v.active)}<p class="muted">Nhóm này không còn giá trị hoạt động để tạo phiên bản mới.</p>{/if}{:else}<p>Phiên bản tiêu chuẩn (không có nhóm lựa chọn).</p>{/each}
 <label>SKU<input bind:value={manualSku} disabled={!manualCurrent||busy}/></label><label>Tên phiên bản (tùy chọn)<input bind:value={manualLabel} disabled={!manualCurrent||busy}/></label>
 <div class="actions"><Button compact variant="secondary" disabled={busy||!manualCanCreate} onclick={createManual}>Tạo một phiên bản</Button><Button compact variant="ghost" disabled={busy} onclick={clearManual}>Hủy</Button></div></section>{/if}

 {/if}
 {#if results.length}<details open><summary bind:this={bulkResultSummary}>Kết quả từng phiên bản ({results.length})</summary>{#if resultKind==='bulk'}
 {#each groupedResults as group (group.status)}
 <section class="bulk-result-group" aria-label={group.label}><h3>{group.label} ({group.items.length})</h3>{#each group.items as r}<p>{r.index+1}. {group.label} {r.variant_id?rows.find(x=>x.variant_id===r.variant_id)?.sku||r.variant_id:''} {r.error||''}</p>{:else}<p class="muted">Không có mục.</p>{/each}</section>{/each}
 {:else}{#each results as r}<p class="generation-result">{r.index+1}. {#if r.combinationLabel}<strong>{r.combinationLabel}</strong> · {/if}{r.status==='created'?'Đã tạo':r.status==='existing'?'Đã tồn tại':r.status==='updated'?'Đã cập nhật':'Thất bại'} {r.variant_id?rows.find(x=>x.variant_id===r.variant_id)?.sku||r.variant_id:''} {r.error||''}</p>{/each}{/if}</details>{/if}
 <details class="technical-scope" bind:open={technicalOpen}><summary>Định nghĩa kỹ thuật</summary>{#if technicalOpen}<TechnicalEditor {id} {disabled} onChange={()=>{void reload(id);onChange();}}/>{/if}</details>
 <div class="variants-heading"><div><h2>Các phiên bản</h2><p class="muted">{rows.length} phiên bản đã lưu</p></div><div class="default-summary"><small>Phiên bản hiển thị đầu tiên</small><strong>{defaultId?(rows.find(r=>r.variant_id===defaultId)?.label||'Chưa đọc được phiên bản mặc định đã chọn'):'Chưa chọn phiên bản mặc định'}</strong></div></div>
 <p class="muted">Điều kiện bán của phiên bản không đồng nghĩa sản phẩm đã đăng bán hoặc còn hàng.</p>
 {#if !disabled&&replacementUncertainty&&!replacementUncertain}<p role="status" class="muted">Cần xác nhận lại phiên bản mặc định trước khi tiếp tục thay mặc định.{replacementRecoveryBlocked?' Đóng các mục đang chỉnh sửa trước khi đọc lại.':''}</p><Button compact variant="secondary" disabled={busy||replacementRecoveryBlocked} onclick={rereadDefaultReplacement}>Đọc lại phiên bản mặc định</Button>{/if}
 {#if !disabled&&!packDimension&&packBlockedByEditor}<p class="muted">Hoàn tất, hủy hoặc đọc lại mục đang chỉnh sửa trước khi chọn quy cách bán.</p>{/if}
 {#if !disabled&&!packDimension&&!packReadReady&&!packScope}<div class="actions"><Button compact variant="secondary" disabled={busy||packBlockedByEditor} onclick={rereadPack}>Tải lại quy cách bán</Button></div>{/if}
 <div class="variant-columns" aria-hidden="true"><span>Phiên bản · SKU</span><span>Giá bán / quy cách</span><span>Trạng thái</span><span>Thao tác</span></div>
 {#each rows as r}<article class="variant variant-record"><div class="variant-identity">{#if !disabled}<label class="check"><input type="checkbox" bind:group={checked} value={r.variant_id} disabled={busy}/><span class="grip-sr">Chọn phiên bản</span></label>{/if}<div><b>{r.label}</b><p class="desktop-sku">SKU: {r.sku}</p><details class="mobile-sku"><summary>SKU</summary><small>{r.sku}</small></details></div></div><div class="variant-price"><strong>{money(r.price_vnd)}</strong>{#if r.variant_id===defaultId}<small>Mặc định</small>{/if}{#if r.pack_details||r.pack}<small>Quy cách bán: {variantPackSummary(r.pack_details,r.pack)}{variantPackRetired(r.pack_details,all)?' · ngừng dùng':''}</small>{/if}{#if packDimension}<small>Quy cách thuộc nhóm định danh · chỉ đọc</small>{/if}</div><div class="variant-status"><StatusBadge tone={r.active?'success':'neutral'}>{r.active?'Hoạt động':'Chưa kích hoạt'}</StatusBadge><small class="variant-readiness">{variantSaleReadinessLabel(r.sale_ready)}</small></div>
 <div class="variant-actions">{#if !disabled&&editId!==r.variant_id}<Button compact variant="ghost" aria-label="Chỉnh sửa phiên bản" disabled={busy} onclick={()=>edit(r)}><span class="desktop-text">Chỉnh sửa phiên bản</span><span class="mobile-text" aria-hidden="true">Sửa</span></Button>{/if}<Button compact variant="ghost" aria-label={variantDetails===r.variant_id?'Thu gọn':'Thuộc tính kỹ thuật & ảnh'} onclick={()=>variantDetails=variantDetails===r.variant_id?'':r.variant_id}><span class="desktop-text">{variantDetails===r.variant_id?'Thu gọn':'Thuộc tính kỹ thuật & ảnh'}</span><span class="mobile-text" aria-hidden="true">{variantDetails===r.variant_id?'Thu gọn':'Kỹ thuật & ảnh'}</span></Button>{#if !disabled&&!packDimension&&packReadReady&&packScope?.variantId!==r.variant_id}<Button compact variant="ghost" disabled={busy||!!packScope||packBlockedByEditor} aria-label={'Chọn quy cách bán cho '+r.sku} onclick={()=>openPack(r)}><span class="desktop-text">Chọn quy cách bán</span><span class="mobile-text" aria-hidden="true">Quy cách</span></Button>{/if}</div>
 {#if !disabled&&editId===r.variant_id}<div class="variant-inline"><div class="form-grid"><label>Giá bán (₫)<input type="number" min="0" step="1" bind:value={price} disabled={busy}/></label><label>Tồn kho từ dịch vụ thương mại<input type="number" min="0" step="1" bind:value={stock} disabled={busy}/></label><label class="check"><input type="checkbox" bind:checked={active} disabled={busy}/>Hoạt động</label>{#if sellingEdit?.makeDefault}<label class="check"><input type="checkbox" checked={makeDefault&&active&&price!==0} disabled={busy||!active||price===0} onchange={e=>makeDefault=e.currentTarget.checked}/>Giữ phiên bản này làm mặc định</label>
 {#if replacementNeeded}<label>Phiên bản mặc định thay thế<select bind:value={replacementId} disabled={busy||replacementUncertain||!replacementCurrent}><option value="">Chọn phiên bản sẵn sàng bán</option>{#each replacementOptions as replacement (replacement.variant_id)}<option value={replacement.variant_id}>{replacement.label} · {replacement.sku}</option>{/each}</select></label><p class="muted">Chọn một phiên bản khác sẵn sàng bán. Cập nhật phiên bản này và thay mặc định cùng một lần lưu.</p>{#if !replacementCurrent}<p role="alert" class="error-msg">Cấu hình đã thay đổi. Tải lại và mở chỉnh sửa phiên bản trước khi chọn thay thế.</p>{:else if !replacementOptions.length}<p role="status" class="muted">Không có phiên bản khác sẵn sàng bán.</p>{/if}{/if}
 {:else}<label class="check"><input type="checkbox" bind:checked={makeDefault} disabled={busy}/>Phiên bản mặc định</label>{/if}</div>{#if replacementUncertain}<p role="alert" class="error-msg">Chưa xác nhận được kết quả thay mặc định của phiên bản này. Tải lại dữ liệu trước khi lưu tiếp.{replacementRecoveryBlocked?' Đóng các mục đang chỉnh sửa khác trước khi đọc lại.':''}</p><Button compact variant="secondary" disabled={busy||replacementRecoveryBlocked} onclick={rereadDefaultReplacement}>Đọc lại mặc định và bỏ chỉnh sửa đang nhập</Button>{/if}<div class="actions"><Button compact disabled={busy||replacementUncertain||replacementNeeded&&(!replacementCurrent||!replacementOptions.some(row=>row.variant_id===replacementId))} onclick={update}>Lưu phiên bản</Button><Button compact variant="ghost" disabled={busy} onclick={()=>{editId='';sellingEdit=null;clearDefaultReplacement();}}>Hủy</Button></div></div>{/if}{#if variantDetails===r.variant_id}<div class="variant-inline"><TechnicalEditor {id} variantId={r.variant_id} {disabled} onChange={()=>{void reload(id);onChange();}}/><MediaEditor {id} variantId={r.variant_id} {disabled} onChange={()=>{void reload(id);onChange();}}/></div>{/if}{#if packScope?.variantId===r.variant_id}<section class="variant-inline pack-inline" aria-label={'Quy cách bán của '+r.sku}><h3>Chọn quy cách bán</h3><p><b>Hiện tại:</b> {variantPackSummary(r.pack_details,r.pack)||'Chưa gán quy cách bán'}{variantPackRetired(r.pack_details,all)?' · ngừng dùng':''}</p>
 {#if !packCurrent}<p class="error-msg" role="alert">Cần tải lại quy cách bán trước khi lưu tiếp. Lựa chọn đang nhập chưa được xác nhận.</p><Button compact variant="secondary" disabled={busy||disabled||packBlockedByEditor} onclick={rereadPack}>Tải lại và bỏ lựa chọn đang nhập</Button>{/if}
 <p class="muted">Quy cách bán là tham chiếu đóng gói dùng chung, không phải số lượng tồn kho.</p>
 <label>Quy cách bán mới<select bind:value={packChoice} disabled={busy||!packCurrent||packBlockedByEditor}><option value="">Chọn quy cách</option>{#each packOptions as option (option.id)}<option value={option.id} disabled={option.id===packScope?.currentPackId}>{packChoiceLabel(option)}{option.id===packScope?.currentPackId?' · đang dùng':''}</option>{/each}</select></label>
 {#if !packOptions.some(option=>option.id!==packScope?.currentPackId)}<p class="muted">Không có quy cách bán hoạt động khác để chọn.</p>{/if}
 <div class="actions"><Button compact disabled={busy||!packCanSave} onclick={savePack}>Lưu quy cách bán</Button><Button compact variant="ghost" disabled={busy} onclick={clearPack}>Hủy</Button></div></section>{/if}</article>{:else}<p>Chưa có phiên bản.</p>{/each}{#if !disabled&&checked.length}<div class="bulk-selection"><strong>{checked.length} phiên bản đã chọn</strong><button type="button" class="bulk-open" disabled={busy} aria-haspopup="dialog" onclick={openBulk}>Chỉnh sửa nhiều phiên bản</button></div>{/if}
{/if}
{#if options}
<dialog bind:this={previewDialog} class="generation-dialog" aria-labelledby="generation-title" data-design-reference="744:1585 801:444" oncancel={dismissPreview}>
 <header class="generation-header"><span class="generation-product">{productName}</span><h2 id="generation-title" bind:this={previewHeading} tabindex="-1">Tạo từ lựa chọn</h2><button type="button" class="generation-close" aria-label="Đóng" disabled={busy} onclick={()=>dismissPreview()}><span class="wide-close">Đóng</span><span class="narrow-close" aria-hidden="true">×</span></button></header>
 <div class="generation-body">
  <h3 class="generation-instruction">Chọn những phiên bản mới bạn muốn tạo.</h3>
  <p class="generation-no-duplicates">Phiên bản đã có không được tạo lại.</p>
  <div class="generation-options">
   <div class="generation-dimensions"><p class="generation-dimensions-label">Các lựa chọn</p>{#each schema.dimensions as dim}<p><span>{dim.label}: </span>{dim.values.map(value=>value.label).join(', ')}</p>{:else}<p>Tiêu chuẩn</p>{/each}</div>
   <div class="generation-counts"><h3>{options.total} tổ hợp</h3><span> · {previewExisting} đã có · {previewNew} mới{previewExcluded?' · '+previewExcluded+' không còn hợp lệ':''}</span></div>
  </div>
  {#if options.warning}<p role="status" class="generation-note generation-warning">Hơn 100 tổ hợp. Chỉ chọn các phiên bản cần tạo.</p>{/if}
  <div class="combo-list generation-combinations">{#each previewRows as r (r.canonical)}
   {const selected=$derived(selection.includes(r.canonical))}
   {const status=$derived(r.status==='existing'?'Đã có':r.status==='excluded'?(r.excluded_reason==='MASTER_INACTIVE'?'Không còn hợp lệ · Pack cố định đã ngừng dùng':'Không còn hợp lệ'):selected?'Sẽ tạo':'Chọn để tạo')}
   <label class={['generation-combination', {chosen:selected,unavailable:r.status!=='new'}]}><input type="checkbox" aria-label={labelFor(r.selection)+(r.status==='new'?' · Mới':' · '+status)} bind:group={selection} value={r.canonical} onkeydown={event=>{if(event.key==='Enter')event.preventDefault();}} disabled={r.status!=='new'||busy||!previewCurrent}/><span class="generation-combination-label">{labelFor(r.selection)}</span><span class="generation-combination-status">{status}</span></label>
  {/each}</div>
  <p class="generation-selection" role="status">{selection.length} phiên bản sẽ được tạo</p>
  <p class="generation-note">Phiên bản mới bắt đầu ở trạng thái chưa bán.</p>
  {#if !previewCurrent}<p role="alert" class="generation-error">Cấu hình đã thay đổi. Đóng và xem trước lại tổ hợp.</p>{/if}
  {#if previewFailure}<p role="alert" class="generation-error">{previewFailure}</p>{/if}
 </div>
 <footer class="generation-footer"><button class="generation-secondary" type="button" disabled={busy} onclick={()=>dismissPreview()}>Hủy</button><button class="generation-primary" type="button" aria-label={'Tạo '+selection.length+' phiên bản đã chọn'} disabled={!selection.length||busy||!previewCurrent} onclick={generate}>Tạo {selection.length} phiên bản</button></footer>
</dialog>
{/if}
{#if bulkScope}
<dialog bind:this={bulkDialog} class="bulk bulk-dialog" aria-labelledby="bulk-title" data-design-reference="801:496 744:1654" oncancel={dismissBulk}>
 <header class="bulk-header"><span class="bulk-context">{productName} / Các phiên bản</span><h2 id="bulk-title" bind:this={bulkHeading} tabindex="-1">Chỉnh sửa nhiều phiên bản</h2><button type="button" class="bulk-close" aria-label="Đóng" disabled={busy} onclick={()=>dismissBulk()}><span class="bulk-wide-close">Đóng</span><span class="bulk-narrow-close" aria-hidden="true">×</span></button></header>
 <div class="bulk-body">
 {#if bulkMenu}
  <h3 class="bulk-selected">Đang chọn: {bulkScope.targets.length} phiên bản</h3>
  <p class="bulk-labels">{bulkScope.targets.map(target=>target.label).join(' · ')}</p>
  <div class="bulk-commands chooser" aria-label="Chọn thao tác">{#each bulkCommands as command (command.key)}<button type="button" disabled={busy} onclick={()=>chooseBulkCommand(command.key)}>{command.narrow}</button>{/each}</div>
  <p class="bulk-note">Áp dụng cho {bulkScope.targets.length} phiên bản đã chọn.</p>
 {:else}
  <h3 class="bulk-selected">{bulkScope.targets.length} phiên bản đã chọn</h3>
  <p class="bulk-note">Chọn một thay đổi được áp dụng cho {bulkScope.targets.length===2?'cả hai':bulkScope.targets.length} phiên bản.</p>
  <div class="bulk-commands" aria-label="Chọn thao tác">{#each bulkCommands as command (command.key)}<button type="button" aria-pressed={commandSelected(command.key)} disabled={busy} onclick={()=>chooseBulkCommand(command.key)}>{bulkNarrow?command.narrow:command.wide}</button>{/each}</div>
  {#if bulkType==='price'}
   <label class="bulk-field" bind:this={bulkCommandHeading} tabindex="-1">Đang chỉnh giá bán (₫)<input class="bulk-price-input" type="number" min="0" step="1" aria-label="Đang chỉnh giá bán (₫)" aria-invalid={bulkInputError||undefined} aria-describedby={bulkInputError?'bulk-validation-error':undefined} oninput={()=>{if(bulkInputError){bulkInputError=false;bulkError='';}}} bind:value={bulkPrice} disabled={busy||!bulkCurrent}/></label>
  {:else if bulkType==='active'||bulkType==='inactive'}
   <label class="bulk-field" bind:this={bulkCommandHeading} tabindex="-1">Đang chỉnh trạng thái<select aria-label="Trạng thái mới" bind:value={bulkType} disabled={busy||!bulkCurrent}><option value="active">Kích hoạt</option><option value="inactive">Ngừng dùng</option></select></label>
  {:else if bulkType==='pack'}
   <label class="bulk-field" bind:this={bulkCommandHeading} tabindex="-1">Quy cách bán<select aria-label="Quy cách bán" bind:value={bulkPack} disabled={busy||!bulkCurrent}><option value="">Chọn quy cách</option>{#each all.filter(x=>x.kind==='pack'&&x.active) as x}<option value={x.id}>{x.name} ({x.quantity} {x.base_unit})</option>{/each}</select></label><p class="bulk-note">Không thay đổi quy cách nếu đã là nhóm định danh phiên bản.</p>
  {:else if bulkType==='media'}
   <h3 class="bulk-command-title" bind:this={bulkCommandHeading} tabindex="-1">Gán ảnh từ thư viện</h3>
   <fieldset class="bulk-media-controls" disabled={busy||!bulkCurrent}>
   <div class="bulk-media-editor"><p>Ảnh được gán cho từng phiên bản đã chọn. Không chọn ảnh sẽ dùng ảnh sản phẩm.</p>{#each gallery.media as m}<label class="check"><input type="checkbox" bind:group={bulkMedia} value={m.id}/><span>{m.alt||m.path}</span></label>{/each}<label>Ảnh chính<select bind:value={bulkPrimary}><option value="">Không chọn</option>{#each gallery.media.filter(m=>bulkMedia.includes(m.id)) as m}<option value={m.id}>{m.alt||m.path}</option>{/each}</select></label>{#each bulkScope.targets.map(target=>target.id) as vid (vid)}<fieldset class="bulk-media-row"><legend>{rows.find(x=>x.variant_id===vid)?.sku||vid}</legend><label class="check"><input type="checkbox" checked={!!mediaOverrides[vid]} onchange={e=>overrideMedia(vid,e.currentTarget.checked)}/><span>Gán ảnh riêng cho phiên bản</span></label>{#if mediaOverrides[vid]}{#each gallery.media as m}<label class="check"><input type="checkbox" value={m.id} bind:group={mediaOverrides[vid].ids}/><span>{m.alt||m.path}</span></label>{/each}<label>Ảnh chính riêng<select bind:value={mediaOverrides[vid].primary}><option value="">Không chọn</option>{#each gallery.media.filter(m=>mediaOverrides[vid].ids.includes(m.id)) as m}<option value={m.id}>{m.alt||m.path}</option>{/each}</select></label>{#each mediaOverrides[vid].ids as mid,i}<div class="queue-row bulk-media-order"><span>{gallery.media.find(m=>m.id===mid)?.alt||mid}</span><div class="actions"><Button compact variant="ghost" disabled={i===0} onclick={()=>moveMedia(vid,i,-1)}>↑</Button><Button compact variant="ghost" disabled={i===mediaOverrides[vid].ids.length-1} onclick={()=>moveMedia(vid,i,1)}>↓</Button></div></div>{/each}{/if}</fieldset>{/each}</div>
   </fieldset>
  {/if}
  <div class="bulk-targets"><div><p class="bulk-note">Áp dụng cho:</p><ul>{#each bulkScope.targets as target (target.id)}<li>{target.label}</li>{/each}</ul></div>{#if bulkType==='price'}<p class="bulk-note">Giá bán thuộc về từng phiên bản.</p>{/if}</div>
 {/if}
 {#if !bulkCurrent}<p role="alert" class="bulk-error">Dữ liệu phiên bản đã thay đổi. Đóng và mở lại thao tác để dùng dữ liệu hiện tại.</p>{/if}
 {#if bulkError}<p id="bulk-validation-error" role="alert" class="bulk-error">{bulkError}</p>{/if}
 </div>
 <footer class="bulk-footer">
 {#if bulkMenu}<button type="button" class="bulk-primary" disabled={busy} onclick={()=>dismissBulk()}>Xong</button>
 {:else}{#if bulkNarrow}<button type="button" class="bulk-secondary bulk-back" disabled={busy} onclick={backBulkMenu}>Quay lại</button>{/if}<button type="button" class="bulk-secondary" disabled={busy} onclick={()=>dismissBulk()}>Hủy</button><button type="button" class="bulk-primary" aria-label={'Lưu thay đổi · Áp dụng cho '+bulkScope.targets.length+' phiên bản'} disabled={!bulkCanApply} onclick={bulk}>Lưu thay đổi</button>{/if}
 </footer>
</dialog>
{/if}</section>

<style>.bulk-result-group{min-inline-size:0;overflow-wrap:anywhere}.bulk-result-group h3{margin:12px 0 4px}.bulk-result-group p{margin:4px 0 8px}
/* Only the supplementary narrow workspace needs to break a generated SKU.
   Preserve the native paragraph and exact unmodified identifier. */
@media(max-width:359px){.generation-result{min-inline-size:0;overflow-wrap:anywhere}}

 .variant-workspace{border:0!important;border-radius:0!important;padding:20px 0!important;min-width:0}
 .dimension-row{border-bottom:1px solid var(--line);padding:10px 0;display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;gap:8px}.dimension-options{display:flex!important;align-items:center;flex-wrap:wrap;gap:4px;margin-top:6px!important}.dimension-chip{display:inline-block;border:1px solid var(--line);border-radius:5px;background:var(--surface);padding:5px 8px;color:var(--ink)}.option-separator{color:var(--muted)}
 .order-editor{min-width:0;margin-top:12px}.order-groups,.order-values{padding-inline-start:20px}.order-groups>li{border-bottom:1px solid var(--line);padding:8px 0}.order-values>li{padding:3px 0}.order-line{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;overflow-wrap:anywhere}.order-line>span,.order-line>strong{min-width:0}.order-buttons{display:flex;gap:4px;flex-wrap:wrap}.order-buttons :global(button){padding:4px 8px;height:auto;min-height:32px}
 .technical-scope{margin:16px 0 24px;background:var(--canvas);padding:12px 16px;border:1px solid var(--line);border-radius:8px}.technical-scope summary{cursor:pointer;color:var(--accent);font:var(--label)}
 .variants-heading{display:flex;justify-content:space-between;gap:16px;align-items:start;margin:28px 0 14px}.variants-heading h2{margin-bottom:6px!important}.default-summary{font:var(--label);color:var(--accent);text-align:right}.default-summary small{color:var(--muted)}
 .variant-columns,.variant-record{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(100px,.8fr) minmax(92px,.65fr) minmax(96px,.8fr);gap:14px;align-items:center}.variant-columns{font:var(--label);color:var(--muted);padding:10px 0;border-bottom:1px solid var(--line)}
 .variant-record{border:0!important;border-bottom:1px solid var(--line)!important;border-radius:0!important;margin:0!important;padding:14px 0!important;overflow-wrap:anywhere}.variant-identity{display:flex;gap:8px;min-width:0;align-items:start}.variant-identity p{font-size:12px;line-height:16px;color:var(--muted);margin:6px 0!important}.mobile-sku,.mobile-text{display:none}.variant-price strong{font-weight:500}.variant-price small{font-size:12px}.variant-status .variant-readiness{display:block;max-width:150px;margin-top:4px;color:var(--muted);font-size:12px;line-height:16px;overflow-wrap:anywhere}.variant-actions{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:4px}.variant-actions :global(button){height:auto;min-height:32px;padding:4px;font-size:12px;white-space:normal;text-align:left}.variant-inline{grid-column:1/-1;background:var(--canvas);padding:16px;border-radius:8px;min-width:0}

 dialog.generation-dialog{box-sizing:border-box;width:min(720px,100%);height:min(820px,100dvh);max-width:100%;max-height:100dvh;margin:auto!important;padding:0!important;border:1px solid var(--line);border-radius:14px;background:var(--surface)!important;color:var(--ink);font:400 14px/20px var(--font);overflow:hidden}
 dialog.generation-dialog[open]{display:flex;flex-direction:column}dialog.generation-dialog::backdrop{background:rgb(36 33 29 / .45)}
 .generation-header{min-height:64px;box-sizing:border-box;display:grid;grid-template-columns:minmax(0,218px) minmax(0,1fr) 52px;align-items:center;gap:8px;background:var(--canvas);padding:10px 23px;flex:none}
 .generation-header h2{font:600 16px/22px var(--font);margin:0!important}.generation-product{font:400 12px/18px var(--font);color:var(--muted);overflow-wrap:anywhere}
 .generation-close{justify-self:end;min-width:44px;min-height:44px;background:none;border:0;color:var(--accent);font:500 12px/18px var(--font)}.narrow-close{display:none}
 .generation-body{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;padding:36px 23px 12px;overflow-wrap:anywhere}
 .generation-body .generation-instruction{margin:0 0 12px!important;font:600 20px/26px var(--font)}
 .generation-no-duplicates,.generation-note{font:400 13px/18px var(--font);color:var(--muted);margin:0 0 12px!important}
 .generation-options{display:flex;justify-content:space-between;align-items:end;gap:12px;margin-top:34px;margin-bottom:18px}
 .generation-dimensions{display:flex;gap:8px 16px;flex-wrap:wrap;min-width:0}.generation-dimensions p{font:400 12px/18px var(--font);margin:0!important}
 .generation-dimensions .generation-dimensions-label{flex-basis:100%;color:var(--muted)}
 .generation-counts{flex:none;color:var(--accent);font:500 14px/20px var(--font);max-width:45%}.generation-counts h3{display:inline;font:inherit;margin:0!important}
 .generation-dialog .generation-combinations{display:grid;gap:0;max-height:none;overflow:visible;margin:0}
 .generation-dialog label.generation-combination{display:grid;grid-template-columns:20px minmax(0,1fr) minmax(124px,32%);align-items:center;gap:16px;min-height:56px;margin:0;padding:6px 0;box-sizing:border-box;border-bottom:1px solid var(--line);color:var(--ink);font:500 14px/20px var(--font);cursor:pointer}
 .generation-dialog .generation-combination input{box-sizing:border-box;width:20px!important;height:20px!important;min-height:0!important;margin:0;accent-color:var(--accent)}
 .generation-combination .generation-combination-status{color:var(--muted);font:400 14px/20px var(--font)}.generation-combination.chosen .generation-combination-status{color:var(--accent)}
 .generation-combination.unavailable{cursor:default}.generation-combination.unavailable input{opacity:.65}.generation-combination:last-child{border-bottom:0}
 .generation-selection{font:500 14px/20px var(--font);margin:20px 0 8px!important}.generation-error{padding:12px;border:1px solid var(--danger);border-radius:8px;color:var(--danger)}
 .generation-footer{flex:none;display:flex;align-items:center;justify-content:flex-end;gap:20px;padding:16px 23px 53px;background:var(--surface)}
 .generation-primary,.generation-secondary{font:500 13px/18px var(--font);min-height:44px;padding:8px 16px;border-radius:8px;border:1px solid transparent}
 .generation-primary{background:var(--ink);color:var(--surface)}.generation-secondary{background:var(--surface);color:var(--accent)}.generation-primary:disabled{background:var(--subtle);border-color:var(--line);color:var(--muted)}
 .generation-dialog button:focus-visible,.generation-dialog [tabindex="-1"]:focus-visible,.generation-dialog label:focus-within{outline:2px solid var(--accent);outline-offset:1px}
 @media(max-width:600px){
  dialog.generation-dialog{height:min(720px,100dvh)}.generation-header{grid-template-columns:minmax(0,1fr) 44px;padding:10px 11px 10px 23px}.generation-header h2{font:600 18px/24px var(--font)}.generation-product,.wide-close{display:none}.narrow-close{display:block;font:600 20px/24px var(--font)}
  .generation-body{display:flex;flex-direction:column;padding:30px 23px 12px}.generation-body .generation-instruction{font:600 16px/22px var(--font);margin-bottom:4px!important}
  .generation-body>*{flex:none}.generation-no-duplicates{display:none}.generation-options{display:contents}.generation-counts{order:0;color:var(--muted);font:400 12px/18px var(--font);max-width:none;margin:0 0 25px}.generation-dimensions{order:1;display:grid;gap:4px;padding:12px 16px;border-radius:8px;background:var(--subtle);margin-bottom:20px}.generation-dimensions .generation-dimensions-label{display:none}.generation-dimensions p:first-of-type+ p{color:var(--muted)}
  .generation-dialog .generation-combinations{order:2;gap:6px}.generation-dialog label.generation-combination{grid-template-columns:16px minmax(0,1fr) minmax(80px,24%);gap:8px;border:1px solid var(--line);border-radius:8px;min-height:40px;padding:6px 15px;font:500 13px/18px var(--font)}
  .generation-dialog .generation-combination input{width:16px!important;height:16px!important}.generation-combination .generation-combination-status{font:400 12px/18px var(--font)}.generation-combination.unavailable{color:var(--muted)!important}.generation-combination.chosen{background:var(--subtle);border-color:var(--accent)!important}
  .generation-selection{order:3;margin:30px 0 8px!important}.generation-note,.generation-error{order:4}.generation-warning{order:1}.generation-footer{padding:12px 23px 39px;gap:8px}.generation-primary{flex:1;text-align:left}.generation-footer .generation-secondary{min-width:0;padding-inline:8px}
 }
 @media(max-width:359px){.generation-header,.generation-body,.generation-footer{padding-inline:15px}.generation-dialog label.generation-combination{padding-inline:8px;gap:6px}}
 .bulk-selection{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-top:16px}
 .bulk-selection .bulk-open{background:var(--surface);border:1px solid var(--line);border-radius:8px;color:var(--ink);padding:8px 16px;min-height:44px;font:var(--label)}
 dialog.bulk-dialog{box-sizing:border-box;width:min(640px,100%);height:min(760px,100dvh);max-width:100%;max-height:100dvh;margin:auto!important;padding:0!important;border:1px solid var(--line);border-radius:14px;background:var(--surface)!important;color:var(--ink);font:400 14px/20px var(--font);overflow:hidden}
 dialog.bulk-dialog[open]{display:flex;flex-direction:column}dialog.bulk-dialog::backdrop{background:rgb(36 33 29 / .45)}
 .bulk-header{flex:none;display:grid;grid-template-columns:minmax(0,238px) minmax(0,1fr) 44px;align-items:center;gap:8px;background:var(--canvas);min-height:64px;padding:10px 23px;border-radius:13px 13px 0 0;box-sizing:border-box}
 .bulk-header h2{font:600 16px/22px var(--font);margin:0!important}.bulk-context{color:var(--muted);font:400 12px/18px var(--font);overflow-wrap:anywhere}.bulk-close{background:none;color:var(--accent);border:0;justify-self:end;min-height:44px;min-width:44px;font:500 12px/18px var(--font)}.bulk-narrow-close{display:none}
 .bulk-body{flex:1;min-height:0;min-width:0;overflow:auto;overscroll-behavior:contain;padding:34px 23px 16px;overflow-wrap:anywhere}.bulk-body .bulk-selected{font:600 20px/26px var(--font);margin:0 0 8px!important}
 .bulk-body .bulk-note,.bulk-labels{color:var(--muted);font:400 13px/18px var(--font);margin:0 0 16px!important}
 .bulk-commands{display:grid;grid-template-columns:repeat(4,minmax(0,126px));gap:20px;margin:32px 0 28px}.bulk-commands button{min-width:0;min-height:36px;padding:6px 16px;text-align:left;background:var(--surface);border:1px solid var(--line);border-radius:6px;color:var(--ink);font:500 12px/18px var(--font);overflow-wrap:anywhere}
 .bulk-commands button[aria-pressed=true],.bulk-primary{background:var(--ink);border-color:var(--ink);color:var(--surface)}.bulk-body .bulk-field{font:500 14px/20px var(--font);color:var(--muted);margin-bottom:12px}
 .bulk-field input,.bulk-field select{min-height:46px;box-sizing:border-box}.bulk-targets{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:12px;margin-top:12px}.bulk-targets ul{list-style:none;margin:0;padding:0}.bulk-targets .bulk-note{margin-bottom:10px!important}.bulk-targets>p{align-self:end}
 .bulk-command-title{font:600 15px/20px var(--font)!important;margin:0 0 8px!important}.bulk-media-controls{margin:0;padding:0;min-inline-size:0;border:0}.bulk-error{color:var(--danger);padding:12px;border:1px solid var(--danger);border-radius:8px}
 .bulk-footer{flex:none;display:flex;align-items:center;justify-content:flex-end;gap:20px;padding:16px 23px 27px;background:var(--surface)}.bulk-primary,.bulk-secondary{min-height:44px;min-width:68px;padding:8px 16px;border:1px solid transparent;border-radius:8px;font:500 13px/18px var(--font)}.bulk-secondary{background:var(--surface);color:var(--accent)}.bulk-primary:disabled,.bulk-selection .bulk-open:disabled{background:var(--subtle);border-color:var(--line);color:var(--muted)}
 .bulk-dialog button:focus-visible,.bulk-open:focus-visible,.bulk-dialog [tabindex="-1"]:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
 @media(max-width:600px){
  dialog.bulk-dialog{height:min(560px,100dvh)}.bulk-header{grid-template-columns:minmax(0,1fr) 44px;padding:10px 11px 10px 23px;gap:4px}.bulk-header h2{font:600 18px/24px var(--font)}.bulk-context,.bulk-wide-close{display:none}.bulk-narrow-close{display:block;font:600 20px/24px var(--font)}
  .bulk-body{padding:26px 23px 16px}.bulk-body .bulk-selected{font:600 15px/21px var(--font);margin-bottom:8px!important}.bulk-labels{font-size:12px}.bulk-commands{gap:8px;grid-template-columns:repeat(2,minmax(0,1fr));margin:18px 0 20px}.bulk-commands button{min-height:44px}.bulk-commands.chooser{grid-template-columns:minmax(0,1fr);margin:26px 0 26px}.bulk-commands.chooser button{font-size:13px;border-radius:8px}
  .bulk-targets{grid-template-columns:minmax(0,1fr)}.bulk-targets>p{align-self:start}.bulk-footer{gap:4px;padding:12px 23px 23px}.bulk-footer .bulk-primary{flex:1;text-align:left}.bulk-footer:has(>button:only-child){padding-bottom:55px}
 }
 @media(max-width:359px){.bulk-header,.bulk-body,.bulk-footer{padding-inline:15px}.bulk-footer{flex-wrap:wrap}}
 @media(max-width:760px){.dimension-row{grid-template-columns:minmax(0,1fr) auto;gap:6px}.dimension-row>div{grid-column:1/-1}.variants-heading{display:block;margin-top:24px}.default-summary{text-align:left;margin-bottom:8px}.variant-columns{display:none}.variant-record{grid-template-columns:minmax(0,1fr) auto;gap:6px 10px;padding:12px 0!important}.variant-identity{grid-area:1/1}.variant-status{grid-area:1/2;align-self:start}.variant-price{grid-row:2;grid-column:1/-1;min-width:0;padding-left:22px}.variant-actions{grid-row:3;grid-column:1/-1;justify-content:flex-start;max-width:none}.variant-inline{grid-row:4;grid-column:1/-1;padding:10px}.variant-actions :global(button){font-size:12px}.variant-identity b{font-size:14px}.variant-identity p{font-size:11px}.desktop-text,.desktop-sku{display:none}.mobile-text,.mobile-sku{display:block}.mobile-sku summary{color:var(--muted);font:var(--label);cursor:pointer}.mobile-sku small{font-size:11px;overflow-wrap:anywhere;line-height:14px}.variant-actions{gap:4px 12px;max-width:none;padding-left:22px}.variant-actions :global(button){min-height:36px}.variant-record .variant-price small{line-height:15px}}
 @media(max-width:760px){.pack-inline{grid-row:auto}}
</style>
