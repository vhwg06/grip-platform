<script lang="ts">
 import {onMount,tick} from 'svelte';
 import {captureEditorFeatureIntent,editorFeatureCurrent,editorFeatureAcknowledgement,type EditorFeatureContext} from './editor-feature';
 import {formatScheduledTime} from './schedule-time';
 import {contentApi,ContentError,type StaffItem} from './repository';
 import {blank,documentOf,kinds,statuses,taxonomy,blockTypes,validDocument,resolveCategory,referenceMatches,categoryPickerOptions,comparePublicOrder,relatedPickerOptions,relatedReferenceIssues,matchesScheduleFilter,scheduleFieldErrors,SCHEDULE_ORDER_ERROR,schedulePublicationBlockers,seoFieldErrors,canConfirmPublicationAction,classifyDraftSaveReadback,canSaveDraft,mediaUploadTargetMatches,type MediaUploadTarget,type DraftSaveIntent,type PublicationIntent,type ScheduleFieldErrors,type ScheduleFilter,type CategoryOption,type Doc,type Kind,type Block,type BlockType,type Mutation,type PublicItem} from './domain';
 import {isLive} from '../../lib/api-config';
 import {listCatalog} from '../storefront/repository';
 import type {CatalogProduct} from '../storefront/catalog';
 import {Button,Input,StatusBadge} from '../../lib/foundation';
 import Reading from './Reading.svelte';
 import ScheduleOrderConflict from './ScheduleOrderConflict.svelte';
 let {path}:{path:string}=$props();
 let placementFilter=$state('featured'),placementRanks=$state<Record<string,number|undefined>>({});
 let data=$state<StaffItem[]>([]),published=$state<PublicItem[]>([]),catalog=$state<CatalogProduct[]>([]),categories=$state<CategoryOption[]>([]),waiting=$state(true),working=$state(false),error=$state(''),message=$state(''),unauthorized=$state(false);
 type Operation='save'|'publish'|'unpublish'|'archive'|'schedule'|'cancelSchedule'|'feature'|'refresh'|'upload'|'taxonomy';
 let operation=$state<Operation|null>(null),failedOperation=$state<Operation|null>(null),loadFailed=$state(false),uncertain=$state(false),projectionStale=$state(false),projectionWarning=$state(''),reloadConfirm=$state(false),conflict=$state(false);
 const operationNames:Record<Operation,string>={save:'lưu bản nháp',publish:'xuất bản',unpublish:'ngừng xuất bản',archive:'lưu trữ nội dung',schedule:'lưu lịch',cancelSchedule:'hủy lịch',feature:'cập nhật vị trí nổi bật',refresh:'đọc lại trạng thái',upload:'tải ảnh',taxonomy:'lưu phân loại'};
 let tagName=$state(''),tags=$state<string[]>([...taxonomy]),pickerQuery=$state(''),query=$state(''),typeFilter=$state(''),statusFilter=$state('active'),scheduleFilter=$state<ScheduleFilter>(''),tagFilter=$state(''),draft=$state<Doc>(blank()),currentId=$state(''),revision=$state(0);
 let activeBlock=$state<number|null>(null),scheduleOpen=$state(false),pendingSave=$state<DraftSaveIntent|null>(null);
 type InvalidOrder={path:string;id:string;publishAt:string;unpublishAt:string};
 let invalidOrder=$state<InvalidOrder|null>(null);
 let pubTime=$state(''),offTime=$state(''),scheduleIssues=$state<ScheduleFieldErrors>({publish:'',unpublish:''}),rank=$state<number|undefined>(undefined),action=$state<PublicationIntent|null>(null),newBlock=$state<BlockType>('paragraph'),removing=$state<number|null>(null),cancelSchedule=$state(false);
 const segments=$derived(path.split('?')[0].split('/').filter(Boolean)),id=$derived(segments[2]||''),preview=$derived(segments[3]==='preview'),source=$derived(data.find(x=>x.id===id));
 const creating=$derived(id==='new'),curation=$derived(id==='featured');
 const requestedKind=$derived(new URLSearchParams(path.split('?')[1]??'').get('kind'));
 const selectedKind=$derived(requestedKind&&Object.hasOwn(kinds,requestedKind)?requestedKind as Kind:null);
 const typeChoosing=$derived(creating&&!selectedKind),editing=$derived(!!id&&!preview&&!curation&&!typeChoosing);
 const formType=$derived(draft.kind==='guide'?'Hướng dẫn':draft.kind==='landing'?'Trang biên tập':'Bài viết ý tưởng');
 const structureTitle=$derived(draft.kind==='guide'?'Các bước hướng dẫn':draft.kind==='landing'?'Cấu trúc trang biên tập':'Cấu trúc nội dung');
 const editorTitle=$derived(draft.kind==='guide'?'Biên tập hướng dẫn':draft.kind==='landing'?'Biên tập trang biên tập':'Biên tập bài viết ý tưởng');
 const liveSource=$derived(source?.status==='published'&&!projectionStale?published.find(x=>x.id===source?.id):undefined);
 const locked=$derived(source?.status==='archived'||working||!!pendingSave);
 const saveAllowed=$derived(canSaveDraft(working,uncertain,conflict,source?.status==='archived',!!pendingSave));
 const unsaved=$derived(!creating&&!!source&&JSON.stringify(documentOf(draft))!==JSON.stringify(documentOf(source)));
 const lifecycleLocked=$derived(working||unsaved||uncertain||conflict||!!pendingSave);
 const canSaveEditorFeature=$derived(!!captureEditorFeatureIntent(featureContext(),rank??null));
 const typeChoices:{kind:Kind;label:string;description:string}[]=[
  {kind:'article',label:'Bài viết ý tưởng',description:'Câu chuyện, ngữ cảnh và sản phẩm liên quan.'},
  {kind:'guide',label:'Hướng dẫn',description:'Giúp người đọc đưa ra một quyết định cụ thể.'},
  {kind:'landing',label:'Trang biên tập',description:'Tuyển chọn nội dung đã xuất bản và điểm đến phù hợp.'}
 ];
 let filtersOpen=$state(true),creationKey=$state<Kind|null>(null);
 const zone=Intl.DateTimeFormat().resolvedOptions().timeZone||null;
 function formatUpdated(value:string){return new Date(value).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}
 function scheduleText(row:StaffItem){return [row.publish_at?'Xuất bản '+formatScheduledTime(row.publish_at,row.schedule_timezone):'',row.unpublish_at?'Gỡ '+formatScheduledTime(row.unpublish_at,row.schedule_timezone):''].filter(Boolean).join(' · ')||'Không có';}
 let visible=$derived(data.filter(r=>(statusFilter==='active'?r.status!=='archived':!statusFilter||r.status===statusFilter)&&(!typeFilter||r.kind===typeFilter)&&(!tagFilter||r.tags.includes(tagFilter))&&matchesScheduleFilter(r,scheduleFilter)&&(r.title+' '+r.slug).toLocaleLowerCase('vi').includes(query.trim().toLocaleLowerCase('vi'))));
 const curated=$derived(data.filter(r=>r.status==='published'&&(placementFilter==='all'||(placementFilter==='featured'?(r.featured_rank!==null):(r.featured_rank===null)))).sort(comparePublicOrder));
 let seoIssues=$derived(seoFieldErrors(draft));
 let productIds=$derived(catalog.map(p=>p.id)),issues=$derived([...validDocument(draft,true,productIds,tags),...relatedReferenceIssues(draft,published,creating?'':id,!projectionStale),...draft.blocks.flatMap((b,i)=>b.kind==='category'&&b.value!=='all'&&!resolveCategory(b.value,categories)?['Khối '+(i+1)+': Danh mục tham chiếu không còn khả dụng. Chọn danh mục khác.']:[])]),pickerProducts=$derived(catalog.filter(p=>p.name.toLocaleLowerCase('vi').includes(pickerQuery.toLocaleLowerCase('vi'))));
 const publicationContext=$derived({id,revision,status:source?.status,locked:lifecycleLocked||source?.id!==id||source?.revision!==revision,readinessIssues:issues.length});
 const canConfirmAction=$derived(action?canConfirmPublicationAction(action,publicationContext):false);
 const scheduleContentBlockers=$derived(schedulePublicationBlockers(pubTime,issues));
 // Browser Fetch deliberately does not distinguish a request that never reached
 // the server from a response that was lost. Keep the recovery state separate
 // from the display copy; never interpret these failures as a rejected write.
 function recoveryCopy(e:unknown):string{
  if(e instanceof ContentError)return e.status>=500?'Máy chủ chưa trả về kết quả thành công (HTTP '+e.status+'). '+e.message:e.message;
  if(e instanceof Error){
   if(e.name==='TypeError'&&/^(Failed to fetch|NetworkError when attempting to fetch resource\.?|Load failed|fetch failed)$/i.test(e.message))
    return 'Không nhận được phản hồi từ máy chủ. Kiểm tra kết nối mạng rồi thử lại.';
   if(e.name==='AbortError')return 'Yêu cầu đã bị gián đoạn trước khi nhận được kết quả.';
   if(e.name==='TimeoutError')return 'Đã hết thời gian chờ phản hồi từ máy chủ.';
   return e.message||'Không thể hoàn tất thao tác.';
  }
  return 'Không thể hoàn tất thao tác.';
 }
 function setError(e:unknown){error=recoveryCopy(e);unauthorized=e instanceof ContentError&&(e.status===401||e.status===403);}
 function begin(op:Operation){working=true;operation=op;failedOperation=null;error='';message='';reloadConfirm=false;}
 function end(){working=false;operation=null;}
 // A rejected save for an occupied slug is recoverable by correcting input;
 // every other 409 (including stale revisions) still requires reconciliation.
 function failed(e:unknown,op:Operation){setError(e);failedOperation=op;uncertain=!(e instanceof ContentError)||e.status>=500;conflict=e instanceof ContentError&&e.status===409&&!(op==='save'&&e.message==='Slug đã thuộc về nội dung khác.');}
 
 function localTime(iso:string|null){if(!iso)return '';const d=new Date(iso);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16);}
 function reset(s?:StaffItem){draft=s?documentOf(s):blank();currentId=s?.id??'new';revision=s?.revision??0;rank=s?.featured_rank??undefined;pubTime=localTime(s?.publish_at??null);offTime=localTime(s?.unpublish_at??null);scheduleIssues={publish:'',unpublish:''};invalidOrder=null;action=null;removing=null;cancelSchedule=false;activeBlock=s?null:0;scheduleOpen=false;}
 function url(id:string,suffix=''){return '#/admin/content/'+encodeURIComponent(id)+suffix;}
 let epoch=0,featureVisit=0,featureRoute:string|undefined,featureAlive=true;
 $effect(()=>{const here=path;if(here!==featureRoute){featureRoute=here;featureVisit++;if(invalidOrder?.path!==here)invalidOrder=null;}});
 function featureContext():EditorFeatureContext{return {path,visit:featureVisit,read:epoch,id,currentId,revision,editing,alive:featureAlive,waiting,blocked:lifecycleLocked,source};}
 async function load(){const ticket=++epoch;waiting=true;error='';unauthorized=false;loadFailed=false;
  try{const [a,b,c,t,opts]=await Promise.all([contentApi.inventory(),contentApi.public(),listCatalog(new AbortController().signal),contentApi.taxonomy(),contentApi.categories()]);if(ticket!==epoch)return false;data=a;published=b;if(!editing&&!pendingSave){uncertain=false;conflict=false;failedOperation=null;}projectionStale=false;projectionWarning='';catalog=c;tags=t;categories=opts;return true;}
  catch(e){if(ticket===epoch){setError(e);loadFailed=true;}return false;}finally{if(ticket===epoch)waiting=false;}}
 onMount(()=>{const mq=window.matchMedia('(max-width:760px)');const update=()=>filtersOpen=!mq.matches;update();mq.addEventListener('change',update);void load();return()=>{mq.removeEventListener('change',update);featureAlive=false;epoch++;};});
 $effect(()=>{if(waiting)return;const key=id;if(creating){
  if(!selectedKind){if(currentId)currentId='';creationKey=null;return;}
  if(currentId!=='new'||creationKey!==selectedKind){reset();draft.kind=selectedKind;creationKey=selectedKind;}
 }else{creationKey=null;if(source&&currentId!==source.id)reset(source);else if(!key&&currentId)currentId='';}});
 async function refreshProjection(acknowledged=false){
  try{published=await contentApi.public();projectionStale=false;projectionWarning='';}
  catch{published=[];projectionStale=true;projectionWarning=acknowledged?'Thao tác đã được ghi nhận, nhưng chưa đọc lại được trạng thái công khai. Không cần gửi lại thao tác.':'Chưa đọc lại được trạng thái công khai. Kiểm tra lại trước khi dựa vào bản công khai.';}
 }
 async function command(fn:()=>Promise<StaffItem>,success:string,op:Operation,saveIntent?:DraftSaveIntent){
  if(working||uncertain||pendingSave||(conflict&&op!=='save'))return;
  if(conflict&&op==='save'){error='Bản đã lưu đã thay đổi. Đọc lại bản đã lưu trước khi ghi đè.';return;}
  const fromPath=path,wasCreating=creating;begin(op);action=null;
  try{
   const r=await fn();
   data=[r,...data.filter(a=>a.id!==r.id)];
   uncertain=false;conflict=false;error='';failedOperation=null;
   if(path===fromPath){reset(r);message=success;if(wasCreating)location.hash=url(r.id).slice(1);}
   operation='refresh';await refreshProjection(true);
  }catch(e){failed(e,op);if(op==='save'&&uncertain&&saveIntent)pendingSave=saveIntent;}finally{end();}
 }
 async function restoreProjection(){if(working)return;begin('refresh');try{await refreshProjection();if(!projectionStale)message='Đã đọc lại trạng thái công khai.';}finally{end();}}
 /** Read back the authoritative row after an uncertain response; never repeat
  * the mutation automatically or overwrite unsaved local work. */
 async function readPendingSave(){
  if(working||!pendingSave)return;
  const intent=pendingSave,fromPath=path,local=documentOf(draft);
  begin('refresh');
  try{
   const rows=await contentApi.inventory();data=rows;await refreshProjection();
   const result=classifyDraftSaveReadback(intent,rows),sameEditor=path===fromPath&&path===intent.path&&editing;
   pendingSave=null;uncertain=false;conflict=false;
   if(result.kind==='matched'){
    if(sameEditor){const changed=JSON.stringify(local)!==JSON.stringify(intent.document);reset(result.row);if(changed)draft=local;if(intent.creating)location.hash=url(result.row.id).slice(1);message=changed?'Bản đã lưu khớp nội dung đã gửi. Thay đổi đang nhập vẫn chưa được lưu.':'Đã đọc lại bản đã lưu khớp nội dung đã gửi.';}
    else message='Đã đọc lại bản đã lưu trước khớp nội dung đã gửi. Không thay đổi bản đang nhập.';
   }else if(result.kind==='unchanged')message='Đã đọc lại bản đã lưu; chưa thấy revision mới. Yêu cầu chưa được gửi lại.';
   else if(result.kind==='missing'&&intent.creating)message='Không tìm thấy bản nháp theo đường dẫn đã gửi. Chưa gửi lại yêu cầu; có thể thử lưu lại sau khi kiểm tra.';
   else{if(sameEditor){conflict=true;error=result.kind==='missing'?'Không tìm thấy bản ghi đã gửi. Giữ thay đổi đang nhập và trở lại kho nội dung.':'Bản ghi tìm được không khớp nội dung đã gửi. Giữ thay đổi đang nhập và kiểm tra bản đã lưu.';}else message='Bản lưu trước cần kiểm tra ở kho nội dung. Yêu cầu chưa được gửi lại.';}
  }catch(e){setError(e);uncertain=true;}finally{end();}
 }
 async function readCurrent(){
  if(working)return;
  if(pendingSave)return readPendingSave();
  const fromPath=path,wasCreating=creating,local=documentOf(draft),hadUnsaved=unsaved,priorRevision=revision,priorId=id;
  begin('refresh');
  try{
   const rows=await contentApi.inventory();data=rows;
   await refreshProjection();
   if(path!==fromPath)return;
   const actual=wasCreating?rows.find(r=>r.slug===local.slug):rows.find(r=>r.id===priorId);
   if(wasCreating&&actual){
    if(JSON.stringify(documentOf(actual))===JSON.stringify(local)){reset(actual);uncertain=false;conflict=false;location.hash=url(actual.id).slice(1);message='Đã đọc lại bản nháp đã lưu.';}
    else{uncertain=false;conflict=true;error='Đường dẫn này đã có bản ghi. Giữ lại thay đổi đang nhập và kiểm tra bản đã lưu.';}
   }else if(actual&&actual.revision!==priorRevision){
    if(hadUnsaved&&JSON.stringify(documentOf(actual))!==JSON.stringify(local)){uncertain=false;conflict=true;error='Bản đã lưu đã thay đổi. Thay đổi chưa lưu vẫn được giữ trên màn hình.';}
    else{reset(actual);uncertain=false;conflict=false;message='Đã đọc lại trạng thái hiện tại.';}
   }else if(actual||wasCreating){uncertain=false;conflict=false;message='Đã đọc lại trạng thái hiện tại. Có thể tiếp tục thao tác.';}
   else{uncertain=true;error='Chưa đọc lại được bản ghi. Trở lại kho nội dung để kiểm tra.';}
  }catch(e){setError(e);uncertain=true;}finally{end();}
 }
 async function reloadSaved(){
  const key=id;reloadConfirm=false;
  const ok=await load();if(ok&&id===key){const row=data.find(r=>r.id===key);if(row){reset(row);conflict=false;uncertain=false;failedOperation=null;message='Đã tải lại bản đã lưu.';}else if(creating){reset();draft.kind=selectedKind??'article';conflict=false;uncertain=false;}}
 }
 function askReload(){if(unsaved||(creating&&!!draft.title.trim()))reloadConfirm=true;else void reloadSaved();}
 function save(){
  if(!saveAllowed)return;
  const errs=validDocument(draft,false,undefined,tags);if(errs.length){message='';error=errs.join(' ');failedOperation='save';return;}
  const d=documentOf(draft),intent:DraftSaveIntent={path,id,revision,creating,document:d};return command(()=>intent.creating?contentApi.create(d):contentApi.save(intent.id,intent.revision,d),'Đã lưu bản nháp.','save',intent);
 }
 function checkSchedule(publishAt=pubTime,unpublishAt=offTime){scheduleIssues=scheduleFieldErrors(publishAt,unpublishAt,source?.status??'draft',Date.now());}
 async function dismissInvalidOrder(edit:boolean){
  const issued=invalidOrder,visit=featureVisit;if(!issued||issued.path!==path||issued.id!==id)return;
  invalidOrder=null;
  if(!edit){
   // Discard only the staged schedule, never the saved schedule or the document.
   pubTime=localTime(source?.publish_at??null);offTime=localTime(source?.unpublish_at??null);
   scheduleIssues={publish:'',unpublish:''};scheduleOpen=false;
  }else scheduleOpen=true;
  await tick();
  if(!featureAlive||visit!==featureVisit||issued.path!==path||issued.id!==id)return;
  const target=document.getElementById(edit?'schedule-unpublish-time':'schedule-summary');
  // The native modal restores the former trigger before this field/summary focus.
  if(target&&!target.matches(':disabled'))target.focus();
 }
 function schedule(){
  if(publicationContext.locked||invalidOrder)return;
  checkSchedule();
  if(scheduleIssues.publish||scheduleIssues.unpublish){
   message='';
   if(scheduleIssues.unpublish===SCHEDULE_ORDER_ERROR){
    error='';failedOperation=null;invalidOrder={path,id,publishAt:pubTime,unpublishAt:offTime};return;
   }
   error='Kiểm tra thời điểm xuất bản và gỡ. Hệ thống chưa lưu lịch này.';failedOperation='schedule';return;
  }
  if(schedulePublicationBlockers(pubTime,issues).length){
   message='';error='Bản đã lưu chưa đủ điều kiện lên lịch xuất bản. Kiểm tra các mục cần xử lý. Hệ thống chưa lưu lịch này.';failedOperation='schedule';return;
  }
  const p=pubTime?new Date(pubTime):null,o=offTime?new Date(offTime):null;
  return command(()=>contentApi.schedule(id,revision,p?.toISOString()??null,o?.toISOString()??null,zone),'Đã cập nhật lịch.','schedule');
 }
 async function createTag(){if(working||!tagName.trim())return;begin('taxonomy');try{tags=await contentApi.addTag(tagName);tagName='';message='Đã tạo phân loại.';}catch(e){failed(e,'taxonomy');}finally{end();}}
 async function saveEditorFeature(){
  const intent=captureEditorFeatureIntent(featureContext(),rank??null);
  if(!intent)return;
  begin('feature');action=null;
  try{
   const updated=await contentApi.feature(intent.id,intent.revision,intent.rank);
   const decision=editorFeatureAcknowledgement(intent,featureContext(),updated);
   if(decision.kind==='ignore')return;
   if(decision.kind==='read-required'){
    uncertain=true;conflict=false;failedOperation='feature';error='Chưa xác nhận được vị trí nổi bật. Đọc lại trạng thái trước khi tiếp tục; các thay đổi đang nhập vẫn được giữ.';return;
   }
   // Feature updates placement/revision only. In particular do not reset the
   // working document, active block, or staged publication/schedule fields.
   data=data.map(r=>r.id===updated.id?updated:r);revision=decision.revision;rank=decision.rank??undefined;
   uncertain=false;conflict=false;error='';failedOperation=null;
   message='Đã cập nhật thứ tự nổi bật. Các thay đổi đang nhập vẫn được giữ.';
   operation='refresh';await refreshProjection(true);
  }catch(e){if(editorFeatureCurrent(intent,featureContext()))failed(e,'feature');}finally{end();}
 }
 async function place(r:StaffItem,rank:number|null){if(working||uncertain||conflict)return;begin('feature');try{const updated=await contentApi.feature(r.id,r.revision,rank);data=data.map(x=>x.id===updated.id?updated:x);delete placementRanks[r.id];message='Đã cập nhật vị trí nổi bật.';operation='refresh';await refreshProjection(true);}catch(e){failed(e,'feature');}finally{end();}}
 function toggleTag(t:string){draft.tags=draft.tags.includes(t)?draft.tags.filter(x=>x!==t):[...draft.tags,t];}
 function blockElement(n:number){return document.getElementById('content-block-'+n);}
 async function openBlock(n:number){activeBlock=n;removing=null;pickerQuery='';await tick();const el=blockElement(n);el?.scrollIntoView({block:'nearest'});el?.querySelector<HTMLElement>('textarea,input:not([type="hidden"]),select')?.focus();}
 async function closeBlock(n:number){activeBlock=null;await tick();blockElement(n)?.querySelector<HTMLElement>('.edit-block')?.focus();}
 async function moveBlock(n:number,by:number){const other=n+by;if(other<0||other>=draft.blocks.length)return;
  [draft.blocks[n],draft.blocks[other]]=[draft.blocks[other],draft.blocks[n]];
  if(activeBlock===n)activeBlock=other;else if(activeBlock===other)activeBlock=n;removing=null;
  await tick();const el=blockElement(other);const selector=by<0?'.move-up:not(:disabled)':'.move-down:not(:disabled)';(el?.querySelector<HTMLElement>(selector)??el?.querySelector<HTMLElement>('.edit-block'))?.focus();
 }
 async function deleteBlock(n:number){draft.blocks=draft.blocks.filter((_,i)=>i!==n);if(activeBlock===n)activeBlock=null;else if(activeBlock!==null&&activeBlock>n)activeBlock--;removing=null;await tick();(blockElement(Math.min(n,draft.blocks.length-1))?.querySelector<HTMLElement>('.edit-block')??document.getElementById('content-add-block'))?.focus();}
 function blockLabel(b:Block){
  if(b.kind==='product'||b.kind==='products'){const ids=b.value.split(',').filter(Boolean);return ids.length?ids.map(id=>catalog.find(p=>p.id===id)?.name??'Sản phẩm không khả dụng').join(' · '):'Chưa chọn sản phẩm';}
  if(b.kind==='related'){return published.find(i=>i.id!==id&&(i.id===b.value||i.slug===b.value))?.title??(b.value?(projectionStale?'Chưa xác nhận nội dung công khai':'Nội dung không khả dụng'):'Chưa chọn nội dung');}
  if(b.kind==='category')return b.value==='all'?'Tất cả sản phẩm':resolveCategory(b.value,categories)?.label??'Danh mục không khả dụng';
  if(b.kind==='media')return b.alt?.trim()|| (b.value?'Thiếu mô tả thay thế':'Chưa chọn hình ảnh');
  return b.value.trim()||'Chưa nhập nội dung';
 }
 const compactText=(value:string)=>value.length>200?value.slice(0,200)+'…':value;
 async function goSchedule(){scheduleOpen=true;await tick();document.getElementById('publication-schedule')?.scrollIntoView({block:'nearest'});document.getElementById('schedule-publish-time')?.focus();}
 async function focusSettings(){document.getElementById('content-taxonomy')?.scrollIntoView({block:'nearest'});document.querySelector<HTMLElement>('#content-taxonomy input')?.focus();}
 async function requestAction(op:Mutation){
  const pending={id,revision,op};
  if(!canConfirmPublicationAction(pending,publicationContext))return;
  action=pending;await tick();const el=document.getElementById('publication-confirm');el?.scrollIntoView({block:'nearest'});el?.querySelector<HTMLElement>('.cancel-action')?.focus();
 }
 function confirmPublication(){
  const pending=action;
  if(!pending||!canConfirmPublicationAction(pending,publicationContext))return;
  void command(()=>contentApi.action(pending.id,pending.revision,pending.op),'Đã cập nhật trạng thái xuất bản.',pending.op);
 }
 async function askRemove(n:number){removing=n;await tick();blockElement(n)?.querySelector<HTMLElement>('.keep-block')?.focus();}
 
 async function uploadImage(index:number,e:Event){
  const input=e.currentTarget as HTMLInputElement,file=input.files?.[0],block=draft.blocks[index];
  if(!file||locked||!block||block.kind!=='media')return;
  const target:MediaUploadTarget={path,documentId:currentId,epoch,index,block};
  const current=()=>mediaUploadTargetMatches(target,path,currentId,epoch,draft.blocks);
  begin('upload');
  try{
   const value=await contentApi.upload(file);
   if(current()){block.value=value;message='Đã tải ảnh. Lưu bản nháp để giữ vị trí ảnh.';}
  }catch(err){if(current())failed(err,'upload');}finally{input.value='';end();}
 }
 function addBlock(){draft.blocks=[...draft.blocks,{kind:newBlock,value:newBlock==='category'?'all':newBlock==='business'?'Xem giải pháp doanh nghiệp':''}];void openBlock(draft.blocks.length-1);}
 function toggleProduct(n:number,key:string){const ids=draft.blocks[n].value.split(',').filter(Boolean);draft.blocks[n].value=(ids.includes(key)?ids.filter(i=>i!==key):[...ids,key]).join(',');}

</script>
<div class="cms">
 {#if waiting}<p role="status">Đang tải kho nội dung…</p>
 {:else if unauthorized}<h1>Quản trị nội dung</h1><p role="alert">{error}</p><a href="#/admin/products">Đăng nhập quản trị</a> <Button variant="secondary" onclick={load}>Kiểm tra lại</Button>
 {:else if loadFailed}<section class="inventory-empty"><h1>Chưa tải được kho nội dung</h1><p role="alert">{error}</p><Button variant="secondary" onclick={load}>Thử lại</Button></section>
 {:else}
 {#if !isLive}<p class="demo">Chế độ mẫu · Thay đổi chỉ lưu trên trình duyệt này.</p>{/if}
 {#if operation}<div class="operation-progress" role="status" aria-live="polite"><span aria-hidden="true" class="progress-dot"></span>Đang {operationNames[operation]}…</div>{/if}
 {#if pendingSave}<div class="operation-error" role="status"><p>Chưa xác nhận kết quả lưu bản nháp theo đường dẫn {pendingSave.document.slug}. Bản đang nhập được giữ nguyên; đọc lại kết quả trước khi gửi yêu cầu mới.</p><Button compact variant="secondary" disabled={working} onclick={readPendingSave}>Đọc lại kết quả lưu</Button></div>{/if}
 {#if error}<div class="operation-error" role="alert"><h2>{failedOperation?'Không thể '+operationNames[failedOperation]:'Cần kiểm tra lại'}</h2><p>{error}</p>{#if failedOperation==='save'}<p>{uncertain?'Bản đang nhập vẫn được giữ trong lúc xác nhận kết quả.':'Thay đổi chưa lưu vẫn còn trên màn hình.'}</p>{/if}{#if uncertain}<p>Chưa xác nhận được kết quả. Đọc lại trạng thái trước khi gửi lại thao tác.</p>{/if}<div class="recovery-actions">{#if uncertain&&!pendingSave}<Button compact variant="secondary" onclick={editing?readCurrent:load}>Đọc lại trạng thái</Button>{/if}{#if failedOperation==='save'&&!uncertain&&!conflict&&!pendingSave}<Button compact variant="secondary" onclick={save}>Thử lưu lại</Button>{/if}{#if conflict||(!failedOperation&&editing)}<Button compact variant="secondary" onclick={askReload}>Tải lại bản đã lưu</Button>{/if}{#if !editing&&!uncertain}<Button compact variant="secondary" onclick={load}>Tải lại</Button>{/if}</div>{#if reloadConfirm}<div class="confirm"><p>Thay đổi chưa lưu sẽ không được giữ lại khi tải bản đã lưu. Bạn muốn tiếp tục?</p><Button compact onclick={reloadSaved}>Xác nhận tải lại</Button><Button compact variant="ghost" onclick={()=>reloadConfirm=false}>Giữ thay đổi</Button></div>{/if}</div>{/if}
 {#if message}<p class="ok" role="status">{message}</p>{/if}
 {#if projectionWarning}<div class="projection-warning" role="status"><p>{projectionWarning}</p><Button compact variant="secondary" disabled={working} onclick={restoreProjection}>Đọc lại trạng thái công khai</Button></div>{/if}
 {#if curation}
  <nav class="back" aria-label="Đường dẫn nội dung"><a href="#/admin/content">← Kho nội dung</a><span> / Nổi bật</span></nav>
  <div class="titlebar"><div><h1>Nội dung nổi bật</h1><p class="muted">Xếp thứ tự các mục đã xuất bản tại trang Ý tưởng. Mục có số nhỏ hơn sẽ hiển thị trước.</p></div></div>
  <div class="curation-header"><label>Vị trí<select aria-label="Vị trí" bind:value={placementFilter}><option value="featured">Đang nổi bật</option><option value="available">Đã xuất bản, chưa nổi bật</option><option value="all">Tất cả đã xuất bản</option></select></label><p class="muted" aria-live="polite">{curated.length} nội dung</p></div>
  {#snippet placementControls(r:StaffItem)}
   <div class="rank-control"><label><span>Thứ tự {r.title}</span><input aria-label={'Thứ tự '+r.title} type="number" min="0" max="10000" step="1" value={placementRanks[r.id]??r.featured_rank??''} oninput={e=>placementRanks[r.id]=e.currentTarget.value===''?undefined:e.currentTarget.valueAsNumber}/></label><Button compact variant="secondary" disabled={working||uncertain||conflict||!Number.isInteger(placementRanks[r.id])||(placementRanks[r.id]??-1)<0||(placementRanks[r.id]??10001)>10000} onclick={()=>place(r,placementRanks[r.id]??null)}>Lưu vị trí</Button>{#if r.featured_rank!==null}<Button compact variant="ghost" disabled={working||uncertain||conflict} onclick={()=>place(r,null)}>Bỏ nổi bật</Button>{/if}</div>
  {/snippet}
  {#if curated.length}
   <div class="desktop-table"><table class="inventory-table placement-table"><thead><tr><th scope="col">Thứ tự</th><th scope="col">Nội dung</th><th scope="col">Hiển thị công khai</th><th scope="col">Hành động</th></tr></thead><tbody>{#each curated as r (r.id)}<tr><td class="position-number">{r.featured_rank??'—'}</td><td><a href={url(r.id)}>{r.title}</a><small>{kinds[r.kind]}</small></td><td><StatusBadge tone="success">{statuses[r.status]}</StatusBadge><small>{r.featured_rank===null?'Chưa nổi bật':'Đang nổi bật'}</small></td><td>{@render placementControls(r)}</td></tr>{/each}</tbody></table></div>
   <ul class="mobile-cards curation-cards">{#each curated as r (r.id)}<li><span class="position-number">{r.featured_rank??'—'}</span><div class="curation-copy"><a class="item-title" href={url(r.id)}>{r.title}</a><small>{kinds[r.kind]}</small><StatusBadge tone="success">{statuses[r.status]}</StatusBadge><small>{r.featured_rank===null?'Chưa nổi bật':'Đang nổi bật'}</small>{@render placementControls(r)}</div></li>{/each}</ul>
  {:else}<section class="inventory-empty"><h2>Chưa có nội dung phù hợp.</h2><p>Thử chọn Tất cả đã xuất bản hoặc quay lại kho nội dung.</p><Button variant="secondary" onclick={()=>placementFilter='all'}>Tất cả đã xuất bản</Button></section>{/if}
  <p class="inventory-note">Nổi bật không thay thế xuất bản. Chỉ các nội dung đang xuất bản được xếp thứ tự trong vị trí này.</p>
 {:else if !id}
  <div class="titlebar"><div><h1>Nội dung</h1><p class="muted">Tạo, chỉnh sửa và đưa nội dung hữu ích lên cửa hàng.</p></div><div class="title-actions"><a class="primary" href={url('new')}>Tạo nội dung</a><a class="secondary-link" href={url('featured')}>Nội dung nổi bật</a></div></div>
  <div class="inventory-filters">
   <label class="inventory-search"><span class="grip-sr">Tìm theo tiêu đề hoặc slug</span><input aria-label="Tìm theo tiêu đề hoặc slug" type="search" bind:value={query} placeholder="Tìm theo tiêu đề hoặc đường dẫn"/></label>
   <details class="filter-disclosure" bind:open={filtersOpen}><summary>Lọc theo loại, trạng thái, chủ đề, lịch</summary><div class="filters">
    <label>Loại<select aria-label="Loại" bind:value={typeFilter}><option value="">Tất cả loại</option>{#each Object.entries(kinds) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
    <label>Trạng thái<select aria-label="Trạng thái" bind:value={statusFilter}><option value="active">Đang quản lý (trừ lưu trữ)</option><option value="">Tất cả trạng thái</option>{#each Object.entries(statuses) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
    <label>Phân loại<select aria-label="Phân loại" bind:value={tagFilter}><option value="">Tất cả chủ đề</option>{#each tags as t}<option>{t}</option>{/each}</select></label>
    <label>Trạng thái lịch<select aria-label="Trạng thái lịch" bind:value={scheduleFilter}><option value="">Tất cả lịch</option><option value="pending">Có lịch đang chờ</option><option value="failed">Lịch lỗi</option><option value="none">Không có lịch</option></select></label>
   </div></details>
   <p class="inventory-count muted" aria-live="polite">{visible.length} nội dung</p>
  </div>
  {#if visible.length}
   <div class="desktop-table"><table class="inventory-table"><thead><tr><th scope="col">Tiêu đề</th><th scope="col">Loại</th><th scope="col">Trạng thái</th><th scope="col">Lịch</th><th scope="col">Cập nhật</th><th scope="col"><span class="grip-sr">Thao tác</span></th></tr></thead><tbody>
   {#each visible as row (row.id)}<tr><td><a href={url(row.id)}>{row.title}</a><small>{row.slug}</small></td><td>{kinds[row.kind]}</td><td><StatusBadge tone={row.status==='published'?'success':'neutral'}>{statuses[row.status]}</StatusBadge>{#if row.status==='published'&&row.has_draft_changes}<small>Có bản nháp mới</small>{/if}</td><td class={row.publish_at||row.unpublish_at?'has-schedule':'muted'}>{#if row.publish_at||row.unpublish_at||!row.schedule_error}{scheduleText(row)}{/if}{#if row.schedule_error}<small class="schedule-failed">Lỗi lịch · Mở để kiểm tra</small>{/if}</td><td><time datetime={row.updated_at}>{formatUpdated(row.updated_at)}</time></td><td><a class="open-link" href={url(row.id)} aria-label={'Mở '+row.title}>Mở</a></td></tr>{/each}
   </tbody></table></div>
   <ul class="mobile-cards inventory-cards">{#each visible as row (row.id)}<li><div class="mobile-card-main"><a class="item-title" href={url(row.id)}>{row.title}</a><small>{kinds[row.kind]}</small><div><StatusBadge tone={row.status==='published'?'success':'neutral'}>{statuses[row.status]}</StatusBadge></div>{#if row.status==='published'&&row.has_draft_changes}<small>Có bản nháp mới</small>{/if}{#if row.publish_at||row.unpublish_at}<small class="has-schedule">{scheduleText(row)}</small>{/if}{#if row.schedule_error}<small class="schedule-failed">Lỗi lịch · Mở để kiểm tra</small>{/if}<small>Cập nhật: <time datetime={row.updated_at}>{formatUpdated(row.updated_at)}</time></small></div><a class="open-link" href={url(row.id)} aria-label={'Mở '+row.title}>Mở</a></li>{/each}</ul>
  {:else if query.trim()}<section class="inventory-empty inventory-search-empty" aria-labelledby="inventory-search-empty-heading">
   <h2 id="inventory-search-empty-heading">Không tìm thấy nội dung phù hợp.</h2>
   <p class="inventory-search-query">Tìm kiếm: “{query.trim()}”</p>
   <div class="inventory-search-guidance">Thử từ khóa khác hoặc xóa bộ lọc.</div>
   <Button compact class="inventory-search-clear" onclick={()=>{query='';typeFilter='';tagFilter='';scheduleFilter='';statusFilter='active';}}>Xóa bộ lọc</Button>
   <small class="inventory-search-note">Không tìm kiếm theo ID nội bộ.</small>
  </section>
  {:else if typeFilter||tagFilter||scheduleFilter||statusFilter!=='active'}<section class="inventory-empty"><h2>Không tìm thấy nội dung phù hợp.</h2><p>Thử từ khóa khác hoặc xóa bộ lọc.</p><Button variant="secondary" onclick={()=>{query='';typeFilter='';tagFilter='';scheduleFilter='';statusFilter='active';}}>Xóa bộ lọc</Button></section>
  {:else}<section class="inventory-empty inventory-initial"><h2>Chưa có nội dung nào</h2><p>Bài viết ý tưởng · Hướng dẫn · Trang biên tập</p>
   <div class="inventory-empty-message"><strong>Bắt đầu từ một nhu cầu của khách hàng</strong><p>Sau đó thêm cấu trúc, media và tham chiếu Catalog khi cần.</p></div>
   <a class="primary" href={url('new')} aria-label="Tạo nội dung từ kho trống">Tạo nội dung</a>
   <small>Không tạo nội dung bằng template kỹ thuật.</small>
  </section>{/if}
  <div class="inventory-footer"><p class="inventory-note">Trạng thái xuất bản và lịch tương lai được hiển thị riêng. Nội dung đã lưu trữ không xuất hiện trong danh sách mặc định.</p>
  <details class="taxonomy-settings"><summary>Quản lý phân loại</summary><p>Chủ đề đã duyệt: {tags.join(' · ')}</p><Input label="Tên phân loại mới" bind:value={tagName} maxlength={80}/><Button compact variant="secondary" disabled={working||!tagName.trim()} onclick={createTag}>Thêm phân loại</Button></details></div>
 {:else if typeChoosing}
  <div class="chooser-workspace"><div class="choose-head"><nav class="back" aria-label="Đường dẫn nội dung"><a href="#/admin/content">Nội dung</a> / Tạo mới</nav><a class="secondary-link" href="#/admin/content">Hủy</a></div>
  <section class="type-chooser"><h1>Chọn loại nội dung</h1><p class="muted">Chọn một kiểu để mở trình biên tập phù hợp.</p>
  <div class="type-cards">{#each typeChoices as t}<a class="type-card" href={url('new')+'?kind='+t.kind} aria-label={'Chọn '+t.label}><div><h2>{t.label}</h2><p>{t.description}</p></div><span>Chọn</span></a>{/each}</div><p class="inventory-note">Nổi bật là curation riêng, không phải loại nội dung.</p></section></div>
 {:else if preview&&source}
  <a class="back" href={url(id)}>← Quay lại bản nháp</a><Reading doc={source} items={published} products={catalog} {categories} preview />
 {:else if editing&&(creating||source||(conflict&&currentId===id))}
  <div class="editor-workspace">
   <div class="editor-toolbar"><nav class="editor-crumb" aria-label="Đường dẫn nội dung"><a href="#/admin/content" class="back">← Kho nội dung</a><span> / {formType}</span></nav>
    <div class="editor-actions">
     <StatusBadge tone={source?.status==='published'?'success':'neutral'}>{source?statuses[source.status]:creating?'Bản nháp':'Chưa xác nhận'}</StatusBadge>
     {#if source}<a class="toolbar-link" href={url(id,'/preview')}>Xem trước bản đã lưu →</a>{/if}
     <Button compact variant="secondary" onclick={save} disabled={!saveAllowed}>{operation==='save'?'Đang lưu…':'Lưu bản nháp'}</Button>
     {#if source&&source.status!=='archived'}
      <Button compact variant="secondary" disabled={lifecycleLocked} onclick={goSchedule}>Lên lịch</Button>
      <Button compact disabled={publicationContext.locked||!!issues.length} onclick={()=>requestAction('publish')}>Xuất bản ngay</Button>
     {/if}
    </div>
   </div>
   <div class="editor">
    <section class="panel editor-main"><h1>{editorTitle}</h1><p class="muted">{draft.kind==='guide'?'Hướng dẫn giúp người đọc đưa ra một quyết định cụ thể bằng các bước có thể làm theo.':draft.kind==='landing'?'Trang biên tập tuyển chọn nội dung và điểm đến phù hợp.':'Nội dung được xây từ các khối ngữ nghĩa theo đúng thứ tự đọc.'}</p>
   {#if source?.status==='published'}
    <section class="version-state" aria-label="Bản đang hiển thị và bản nháp">
     {#if source.has_draft_changes}
      <h2>Bản nháp sau khi xuất bản</h2><p class="muted">Bản đang live giữ nguyên cho đến khi xuất bản thay đổi.</p>
      <div class="version-grid"><div class="version-card"><StatusBadge tone="success">Đang live</StatusBadge>{#if liveSource}<h3>{liveSource.title}</h3><p>{liveSource.summary}</p>{:else}<p>Chưa tải được bản đang hiển thị.</p>{/if}<small>Bản đang công khai trên cửa hàng.</small></div><div class="version-card"><StatusBadge tone="neutral">Bản nháp đã lưu</StatusBadge><h3>{source.title}</h3><p>{source.summary}</p><small>Chưa hiển thị công khai.</small></div></div>
     {:else}<h2>Đã xuất bản · Không có thay đổi</h2><p class="muted">Bản đã lưu đang đồng bộ với bản công khai. Chỉnh sửa và lưu bản nháp không tự xuất bản thay đổi.</p>{/if}
    </section>
   {/if}
     <fieldset disabled={locked} class="editor-fields">
      <!-- Native maxlength counts UTF-16 units; allow valid astral characters. validDocument enforces the canonical character limit. -->
      <Input label="Tiêu đề" bind:value={draft.title} maxlength={360}/>
      <div class="editor-meta"><Input label="Slug (đường dẫn công khai)" bind:value={draft.slug} maxlength={90} placeholder="vi-du-bai-viet"/><label>Loại nội dung<select aria-label="Loại nội dung" bind:value={draft.kind}>{#each Object.entries(kinds) as [k,v]}<option value={k as Kind}>{v}</option>{/each}</select></label></div>
      <label>Giới thiệu<textarea bind:value={draft.summary} maxlength={1000} rows="3"></textarea></label>
      <button type="button" class="taxonomy-summary" onclick={focusSettings}><small>Phòng / Chủ đề</small><b>{draft.tags.join(' · ')||'Chưa chọn phân loại'}</b><span>Sửa phân loại</span></button>
      <div class="block-heading"><h2>{structureTitle}</h2><p class="muted">Dùng nút Lên/Xuống để thay đổi thứ tự đọc. Mở một khối để chỉnh sửa.</p></div>
      {#each draft.blocks as b,i}
      <section id={'content-block-'+i} class={['block',activeBlock===i&&'active-block',b.kind==='media'&&'media-block',(b.kind==='product'||b.kind==='products')&&'product-block',b.kind==='related'&&'related-block']} aria-label={'Khối '+(i+1)+': '+blockTypes[b.kind]}>
       <div class="block-head"><span class="block-type">{i+1}. {blockTypes[b.kind]}</span><div class="block-moves"><button type="button" class="move-up" aria-label={'Di chuyển khối '+(i+1)+' lên'} disabled={i===0} onclick={()=>moveBlock(i,-1)}>Lên</button><button type="button" class="move-down" aria-label={'Di chuyển khối '+(i+1)+' xuống'} disabled={i===draft.blocks.length-1} onclick={()=>moveBlock(i,1)}>Xuống</button></div></div>
       {#if activeBlock!==i}<p class="block-summary">{compactText(blockLabel(b))}</p>{#if b.kind==='media'&&b.alt}<small>Văn bản thay thế · {compactText(b.alt)}</small>{/if}
       {:else}<div class="block-editor">
        {#if b.kind==='product'||b.kind==='products'}<Input label="Lọc sản phẩm theo tên" type="search" bind:value={pickerQuery}/>{/if}
        {#if b.kind==='product'}<label>Sản phẩm<select aria-label="Sản phẩm" bind:value={b.value}><option value="">Chọn sản phẩm</option>{#if b.value&&!catalog.some(p=>p.id===b.value)}<option value={b.value} disabled>Sản phẩm không khả dụng</option>{/if}{#each catalog.filter(p=>p.id===b.value||pickerProducts.some(x=>x.id===p.id)) as p}<option value={p.id}>{p.name}</option>{/each}</select></label>
        {:else if b.kind==='products'}<div class="tags">{#each catalog.filter(p=>b.value.split(',').includes(p.id)||pickerProducts.some(x=>x.id===p.id)) as p}<label><input type="checkbox" checked={b.value.split(',').includes(p.id)} onchange={()=>toggleProduct(i,p.id)}/>{p.name}</label>{/each}</div>{#each b.value.split(',').filter(key=>key&&!catalog.some(p=>p.id===key)) as key}<div class="missing-ref"><span>Sản phẩm tham chiếu không khả dụng</span><button type="button" onclick={()=>toggleProduct(i,key)}>Bỏ tham chiếu</button></div>{/each}
        {:else if b.kind==='related'}<Input label="Lọc nội dung theo tiêu đề hoặc đường dẫn" type="search" bind:value={pickerQuery}/>
         {#if !published.some(r=>r.id!==id)}<p role="status" class="muted">Chưa có nội dung đã xuất bản khác để chọn.</p>
         {:else if pickerQuery.trim()&&!published.some(r=>r.id!==id&&referenceMatches(pickerQuery,r.title,r.slug))}<p role="status" class="muted">Không tìm thấy nội dung phù hợp. Thử từ khóa khác.</p>{/if}
         <label>Nội dung liên quan<select aria-label="Nội dung liên quan" bind:value={b.value}><option value="">Chọn nội dung</option>{#if b.value&&!published.some(r=>r.id!==id&&(r.id===b.value||r.slug===b.value))}<option value={b.value} disabled>Nội dung không khả dụng</option>{/if}{#each relatedPickerOptions(published,pickerQuery,b.value,id) as other}<option value={b.value===other.slug?other.slug:other.id}>{other.title}</option>{/each}</select></label>
        {:else if b.kind==='category'}<Input label="Lọc danh mục theo tên" type="search" bind:value={pickerQuery}/>
         {#if !categories.length}<p role="status" class="muted">Chưa có danh mục riêng để chọn. Vẫn có thể chọn Tất cả sản phẩm.</p>
         {:else if pickerQuery.trim()&&!categories.some(c=>referenceMatches(pickerQuery,c.label,c.key))}<p role="status" class="muted">Không tìm thấy danh mục phù hợp. Thử từ khóa khác.</p>{/if}
         <label>Danh mục<select aria-label="Danh mục" bind:value={b.value}><option value="all">Tất cả sản phẩm</option>{#if b.value!=='all'&&!resolveCategory(b.value,categories)}<option value={b.value} disabled>Danh mục không khả dụng ({b.value})</option>{/if}{#each categoryPickerOptions(categories,pickerQuery,b.value) as c (c.key)}<option value={b.value===c.label?c.label:c.key}>{c.label}</option>{/each}</select></label>
        {:else if b.kind==='media'}{#if isLive}<label>Ảnh nội dung (PNG/JPEG/WebP, tối đa 4 MiB)<input type="file" accept="image/png,image/jpeg,image/webp" onchange={e=>uploadImage(i,e)} disabled={working}/></label>{/if}<Input label="Tài nguyên ảnh" bind:value={b.value}/><Input label="Mô tả thay thế" value={b.alt??''} maxlength={1000} oninput={e=>b.alt=e.currentTarget.value}/>

        {:else}<label>Nội dung<textarea bind:value={b.value} maxlength={10000} rows={b.kind==='paragraph'?4:2}></textarea></label>{/if}
       </div>{/if}
       {#if removing===i}<div class="block-confirm" role="alert"><b>Xóa khối nội dung khỏi bản nháp?</b><p>Chỉ bản nháp hiện tại bị thay đổi. Bản công khai không thay đổi.</p><button type="button" onclick={()=>deleteBlock(i)}>Bỏ khối</button><button type="button" class="keep-block" onclick={()=>removing=null}>Giữ lại</button></div>{/if}
       <div class="block-footer"><button type="button" class="remove-block" aria-label={'Xóa khối '+(i+1)} onclick={()=>askRemove(i)}>Xóa</button><button type="button" class="edit-block" aria-label={activeBlock===i?'Thu gọn khối '+(i+1):'Sửa khối '+(i+1)} onclick={()=>activeBlock===i?closeBlock(i):openBlock(i)}>{activeBlock===i?'Thu gọn':'Sửa'}</button></div>
      </section>{/each}
      <div class="inline add-block"><label>Loại khối<select aria-label="Loại khối" bind:value={newBlock}>{#each Object.entries(blockTypes) as [k,v]}<option value={k as BlockType}>{v}</option>{/each}</select></label><Button id="content-add-block" variant="secondary" compact onclick={addBlock} disabled={draft.blocks.length>=60}>Thêm khối</Button></div>
      <small>Chỉ các loại khối được hỗ trợ mới có thể xuất bản. Giá và tình trạng hàng đến từ Catalog. Tránh sao chép giá, tình trạng hàng hoặc ưu đãi vào văn bản. Dùng khối Sản phẩm hoặc Nhóm sản phẩm để lấy thông tin Catalog hiện tại.</small>
     </fieldset>
    </section>
    <aside class="panel rail editor-settings"><h2>{draft.kind==='guide'?'Thiết lập hướng dẫn':draft.kind==='landing'?'Thiết lập trang biên tập':'Thiết lập nội dung'}</h2>
     <section class="setting-card"><h3>Mục lục block</h3>{#if draft.blocks.length}<ol class="block-outline">{#each draft.blocks as b,i}<li><button type="button" disabled={locked} onclick={()=>openBlock(i)}><span>{String(i+1).padStart(2,'0')}</span>{blockTypes[b.kind]}</button></li>{/each}</ol>{:else}<p class="muted">Chưa có khối nội dung.</p>{/if}<small>Thứ tự đọc từ trên xuống.</small></section>
     <section class="setting-card" id="content-taxonomy"><h3>Phân loại</h3><fieldset disabled={locked}><div class="tags">{#each tags as t}<label><input type="checkbox" checked={draft.tags.includes(t)} onchange={()=>toggleTag(t)}/>{t}</label>{/each}</div></fieldset></section>
     <section class="setting-card"><h3>SEO</h3><fieldset disabled={locked}><Input label="Tiêu đề SEO" value={draft.seo_title??''} error={seoIssues.title} oninput={e=>draft.seo_title=e.currentTarget.value}/><Input label="Mô tả SEO" value={draft.seo_description??''} error={seoIssues.description} oninput={e=>draft.seo_description=e.currentTarget.value}/></fieldset></section>
     {#if draft.kind==='guide'||draft.kind==='landing'}<section class="setting-card"><h3>{draft.kind==='guide'?'Định hướng quyết định':'Điều kiện hiển thị'}</h3><p class="muted">{draft.kind==='guide'?'Dùng tiêu đề, giới thiệu và các khối theo thứ tự để hướng dẫn một quyết định cụ thể.':'Liên kết nội dung và sản phẩm hiện còn công khai; nổi bật không thay thế xuất bản.'}</p></section>{/if}
     <section class="setting-card publication-card"><h3>Xuất bản</h3>
      {#if !source}<p>{creating?'Lưu bản nháp để xem trước và xuất bản.':'Chưa đọc được bản ghi. Giữ nội dung đang nhập và kiểm tra kho nội dung.'}</p>
      {:else}<StatusBadge tone={source.status==='published'?'success':'neutral'}>{statuses[source.status]}</StatusBadge>
       <p class="muted">{source.status==='published'?'Bản công khai chỉ thay đổi khi xuất bản.':'Bản nháp chưa hiển thị công khai.'}</p>
       {#if source.has_draft_changes&&source.status==='published'}<p>Bản đã lưu có thay đổi chưa xuất bản.</p>{/if}
       {#if unsaved}<p role="status">Có thay đổi chưa lưu. Lưu bản nháp trước khi thực hiện thao tác xuất bản.</p>{/if}
       {#if source.schedule_error}<p class="alert" role="alert">{source.schedule_error}</p>{/if}
       {#if source.status!=='archived'}<fieldset disabled={lifecycleLocked}>
        {#if issues.length}<div class="validation-panel"><b>Chưa sẵn sàng xuất bản</b><ul class="validation">{#each issues as v}<li>{v}</li>{/each}</ul></div>{:else}<p class="readiness">Đủ điều kiện xuất bản bản đã lưu.</p>{/if}
        {#if source.status==='published'}<Button variant="secondary" disabled={publicationContext.locked} onclick={()=>requestAction('unpublish')}>Ngừng xuất bản</Button>{/if}
        {#if source.publish_at||source.unpublish_at}<div class="schedule-state"><b>Đã lên lịch</b><p class="has-schedule">{scheduleText(source)}</p><small>Bản hiện tại giữ nguyên cho đến thời điểm thực thi.</small><Button compact variant="ghost" onclick={()=>cancelSchedule=true}>Hủy lịch</Button>{#if cancelSchedule}<div class="confirm"><p>Hủy lịch xuất bản và gỡ đang chờ?</p><Button compact onclick={()=>{cancelSchedule=false;void command(()=>contentApi.schedule(id,revision,null,null),'Đã hủy lịch.','cancelSchedule');}}>Xác nhận hủy lịch</Button><Button compact variant="ghost" onclick={()=>cancelSchedule=false}>Giữ lịch</Button></div>{/if}</div>{/if}
        <details id="publication-schedule" bind:open={scheduleOpen}><summary id="schedule-summary">Lên lịch</summary><p class="muted">Nhập giờ theo múi giờ trình duyệt: {zone??'Không xác định'}. Khi lưu, lịch ghi lại múi giờ này; lịch đang chờ ở trên hiển thị theo múi giờ đã lưu.</p>
         <label>Giờ xuất bản<input id="schedule-publish-time" type="datetime-local" bind:value={pubTime} oninput={e=>checkSchedule(e.currentTarget.value,offTime)} aria-invalid={scheduleIssues.publish?'true':undefined} aria-describedby={scheduleIssues.publish?'schedule-publish-error':undefined}/>{#if scheduleIssues.publish}<small id="schedule-publish-error" class="alert">{scheduleIssues.publish}</small>{/if}</label>
         <label>Giờ gỡ<input id="schedule-unpublish-time" type="datetime-local" bind:value={offTime} oninput={e=>checkSchedule(pubTime,e.currentTarget.value)} aria-invalid={scheduleIssues.unpublish?'true':undefined} aria-describedby={scheduleIssues.unpublish?'schedule-unpublish-error':undefined}/>{#if scheduleIssues.unpublish}<small id="schedule-unpublish-error" class="alert">{scheduleIssues.unpublish}</small>{/if}</label>
         
         {#if scheduleContentBlockers.length}<p role="status" class="alert">Chưa đủ điều kiện lên lịch xuất bản. Sửa các mục trong phần điều kiện xuất bản, lưu bản nháp rồi thử lại.</p>{/if}
         <Button compact variant="secondary" disabled={publicationContext.locked||(!pubTime&&!offTime)||!!scheduleContentBlockers.length} onclick={schedule}>Lưu lịch</Button>
         
        </details>
        {#if source.status==='published'}<details><summary>Vị trí nổi bật</summary><label>Thứ tự (0–10000)<input type="number" min="0" max="10000" step="1" bind:value={rank}/></label><Button compact variant="secondary" disabled={!canSaveEditorFeature} onclick={saveEditorFeature}>Lưu vị trí</Button></details>{/if}
        <Button variant="ghost" disabled={publicationContext.locked} onclick={()=>requestAction('archive')}>Lưu trữ nội dung</Button>
       </fieldset>{/if}
       {#if action}<section id="publication-confirm" class="confirm" aria-label="Xác nhận thao tác"><p>{action.op==='publish'?'Xuất bản bản đã lưu để khách hàng có thể xem?':action.op==='unpublish'?'Ngừng hiển thị nội dung này trên website?':'Lưu trữ nội dung? Bản ghi được giữ lại và không còn hiển thị công khai.'}</p>
        {#if !canConfirmAction}<p role="status">Chưa thể xác nhận thao tác trên bản đã lưu này. Hủy xác nhận và kiểm tra thay đổi, trạng thái hoặc điều kiện xuất bản.</p>{/if}<Button compact disabled={!canConfirmAction} onclick={confirmPublication}>Xác nhận</Button><Button compact class="cancel-action" variant="ghost" onclick={()=>action=null}>Hủy</Button></section>{/if}
      {/if}
     </section>
    </aside>
   </div>
  </div>
 {:else}<h1>Không tìm thấy bản ghi</h1><a href="#/admin/content">Về kho nội dung</a>{/if}
 {/if}
 {#if invalidOrder&&invalidOrder.path===path&&invalidOrder.id===id&&editing}
  <ScheduleOrderConflict publishAt={invalidOrder.publishAt} unpublishAt={invalidOrder.unpublishAt} {zone} edit={()=>dismissInvalidOrder(true)} cancel={()=>dismissInvalidOrder(false)}/>
 {/if}
</div>
<style>
 .cms{max-width:1440px;margin:auto;padding:32px clamp(16px,3.5vw,50px) 80px}.cms h1{font:var(--page-heading);margin:4px 0 8px}.cms h2{font:var(--section-heading);margin:0 0 20px}.cms h3{font-size:16px;margin:0 0 8px}
 .titlebar,.inline,.block-head{display:flex;gap:16px;justify-content:space-between;align-items:center}.titlebar{margin:16px 0 32px}.demo,small{font:var(--label);color:var(--muted)}.muted{color:var(--muted)}.demo{margin:0 0 16px}.primary{background:var(--accent);color:var(--surface);padding:12px 18px;text-decoration:none;border-radius:8px;white-space:nowrap}
 .filters{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:16px}label{display:grid;gap:6px;font:var(--label)}select,textarea,input[type=datetime-local],input[type=number]{max-width:100%;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:10px;min-height:40px;font:var(--body)}.filters select{height:52px}
 table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:14px 10px;border-bottom:1px solid var(--line)}td a{font-weight:600}small{display:block;margin-top:4px}.back{color:var(--accent)}.editor{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,340px);gap:24px;align-items:start}.panel{background:var(--surface);border-radius:12px;padding:clamp(16px,2vw,28px)}fieldset{display:grid;gap:16px;border:0;padding:0;margin:16px 0;min-width:0}.tags{display:flex;flex-wrap:wrap;gap:6px 12px}.tags label{display:flex;align-items:center;gap:4px}.block,.confirm{padding:16px;border:1px solid var(--line);border-radius:8px}.block-head{margin-bottom:10px}.block-head button{border:0;background:var(--subtle);border-radius:4px;margin:2px;padding:5px 9px}.inline{justify-content:flex-start;align-items:end}
 details{border-top:1px solid var(--line);padding-top:12px}summary{cursor:pointer;font-weight:550}details label{margin:12px 0}.rail fieldset{align-items:stretch}.alert,.validation{color:var(--danger)}.ok{color:var(--success)}.confirm{margin-top:16px}.alert,.ok,.confirm{background:var(--subtle);padding:12px}.confirm p{margin-top:0}
 .cms{background:var(--surface);min-height:calc(100vh - 64px);overflow-wrap:anywhere}
 .titlebar .muted{font:400 14px/20px var(--font);margin:0}.title-actions{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.title-actions .primary{background:var(--ink);text-align:left;min-width:180px}.secondary-link,.open-link{color:var(--accent);font:var(--label);text-decoration:none}.secondary-link:hover,.open-link:hover{text-decoration:underline}
 .inventory-filters{display:grid;grid-template-columns:minmax(260px,1.5fr) minmax(0,2fr) auto;align-items:end;gap:16px;margin:0 0 22px}.inventory-search input{border:1px solid var(--line);border-radius:8px;min-height:44px;font:400 14px/20px var(--font);color:var(--ink);background:var(--surface);padding:10px 14px}.inventory-search input:focus{outline:2px solid var(--accent);outline-offset:-2px;background:var(--subtle)}
 .filter-disclosure{border:0;padding:0;margin:0;min-width:0}.filter-disclosure>summary{display:none}.filter-disclosure .filters{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}.filter-disclosure label{min-width:0;margin:0;color:var(--muted);font-size:12px}.filter-disclosure select{font:400 14px/20px var(--font);height:44px;padding:8px;min-width:0;width:100%}.inventory-count{font:400 13px/18px var(--font);margin:0 0 12px;white-space:nowrap}.inventory-table .schedule-failed,.mobile-cards .schedule-failed{color:var(--danger)}
 .desktop-table{width:100%;overflow-x:auto}.inventory-table{table-layout:auto;width:100%;font:400 14px/20px var(--font)}.inventory-table th{font:400 12px/18px var(--font);color:var(--muted);white-space:nowrap}.inventory-table th,.inventory-table td{padding:14px 12px 14px 0;border-bottom:1px solid var(--line);vertical-align:middle}.inventory-table td:first-child{min-width:160px}.inventory-table a{color:var(--ink);text-decoration:none;font-weight:600}.inventory-table .open-link{color:var(--accent);font-weight:500}.inventory-table a:hover{text-decoration:underline}.inventory-table small,.mobile-cards small{font:400 12px/18px var(--font);color:var(--muted);margin-top:6px;display:block}.has-schedule,.mobile-cards .has-schedule{color:var(--accent);font-size:13px}.mobile-cards{display:none}
 .inventory-empty{border:1px solid var(--line);border-radius:12px;padding:28px;min-height:180px;background:var(--subtle);max-width:780px}.inventory-empty h2{margin:0 0 8px;font-size:20px}.inventory-empty p,.inventory-note{font:400 13px/20px var(--font);color:var(--muted);margin:12px 0}.inventory-footer{margin:56px 0 0}.taxonomy-settings{max-width:720px;padding:16px 0}.curation-header{display:flex;align-items:end;gap:24px;justify-content:space-between;margin:24px 0}.curation-header>label{width:min(100%,300px)}.position-number{font:600 20px/26px var(--font);color:var(--accent)}.placement-table td:first-child{min-width:48px}.rank-control{display:flex;align-items:end;flex-wrap:wrap;gap:8px}.rank-control label{margin:0;min-width:90px;max-width:200px}.rank-control input{width:100%;font:var(--label);min-height:36px;padding:6px 8px}.rank-control label span{font:400 12px/18px var(--font);color:var(--muted)}
 .choose-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:24px}.back a{color:var(--accent);text-decoration:none}.type-chooser{max-width:720px;padding:24px;border:1px solid var(--line);background:var(--canvas);border-radius:12px;margin:24px auto}.type-chooser h1{font:var(--section-heading)}.type-chooser>.muted{margin:0 0 28px;font-size:14px}.type-cards{display:grid;gap:12px}.type-card{display:flex;align-items:center;justify-content:space-between;gap:20px;background:var(--surface);border:1px solid var(--line);padding:18px;border-radius:10px;min-height:110px;text-decoration:none;color:var(--ink)}.type-card h2{font:600 16px/22px var(--font);margin:0 0 8px}.type-card p{font:400 13px/19px var(--font);color:var(--muted);margin:0}.type-card>div{min-width:0}.type-card>span{font:var(--label);color:var(--accent);flex:none;white-space:nowrap}.type-card:hover{border-color:var(--accent)}
 @media(max-width:980px) and (min-width:761px){.inventory-filters{grid-template-columns:minmax(240px,1fr) minmax(0,2fr)}.filter-disclosure .filters{grid-template-columns:repeat(2,minmax(0,1fr))}.inventory-count{grid-column:1/-1;margin:0}.inventory-table th,.inventory-table td{padding-right:10px}}
 @media(max-width:760px){.cms{padding:24px 24px 40px}.cms h1{font:600 26px/32px var(--font)}.titlebar{display:block;margin:0 0 24px}.title-actions{margin-top:22px;gap:14px}.title-actions .primary{min-width:160px}.inventory-filters{grid-template-columns:minmax(0,1fr);gap:16px;margin-bottom:22px}.filter-disclosure>summary{display:block;padding:10px 12px;font:var(--label);color:var(--ink);background:var(--canvas);border-radius:8px}.filter-disclosure .filters{grid-template-columns:minmax(0,1fr);gap:12px;margin:12px 0}.inventory-count{margin:8px 0 0}.desktop-table{display:none}.mobile-cards{display:grid;list-style:none;padding:0;margin:0;gap:16px}.mobile-cards li{border:1px solid var(--line);border-radius:12px;background:var(--surface);padding:16px;min-width:0;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px;min-height:120px}.mobile-cards li:nth-child(2n){background:var(--subtle)}.mobile-card-main,.curation-copy{display:grid;gap:8px;min-width:0}.mobile-cards small{margin:0}.item-title{font:600 14px/20px var(--font);color:var(--ink);text-decoration:none}.item-title:hover{text-decoration:underline}.mobile-cards .open-link{align-self:end;padding:8px}.curation-header{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;margin:16px 0}.curation-header>label{width:100%}.curation-cards li{grid-template-columns:28px minmax(0,1fr);align-items:start;min-height:164px}.rank-control{align-items:end}.rank-control label{flex:1}.inventory-footer{margin-top:34px}.type-chooser{padding:16px;margin:16px auto}.type-chooser h1{font:600 23px/30px var(--font)}.type-cards{gap:12px}.type-card{min-height:108px;padding:14px;gap:12px}.choose-head{margin:0 0 16px}}
 @media(max-width:359px){.type-card{display:grid;grid-template-columns:minmax(0,1fr);gap:8px}.type-card>span{justify-self:end}}
  .cms:has(.editor-workspace){padding:0 24px 48px}.editor-workspace{min-width:0}.editor-toolbar{position:sticky;top:0;z-index:10;background:var(--canvas);border-bottom:1px solid var(--line);margin:0 -24px 24px;padding:10px 24px;display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap}.editor-crumb{font:var(--label);color:var(--muted);min-width:0;overflow-wrap:anywhere}.editor-actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.toolbar-link{display:inline-flex;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:10px 12px;min-height:40px;color:var(--ink);font:var(--label);text-decoration:none}.toolbar-link:hover{text-decoration:underline}
 .editor{grid-template-columns:minmax(0,1.95fr) minmax(280px,1fr);align-items:stretch;gap:24px}.editor-main,.editor-settings{border:1px solid var(--line);border-radius:14px;min-width:0}.editor-main{padding:24px;background:var(--surface)}.editor-main h1{font:var(--section-heading);margin:0 0 4px}.editor-main>.muted{margin:0 0 20px;font:400 13px/20px var(--font)}.editor-fields{gap:16px;margin:0}.editor-meta{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.editor-fields input,.editor-fields textarea,.editor-fields select{max-width:100%;min-width:0}.taxonomy-summary{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;text-align:left;background:var(--subtle);border:1px solid var(--line);border-radius:10px;min-height:68px;padding:12px;color:var(--ink);cursor:pointer}.taxonomy-summary small{grid-column:1/-1;margin:0}.taxonomy-summary b{font:400 14px/20px var(--font)}.taxonomy-summary span{color:var(--accent);font:var(--label)}
 .block-heading{margin:12px 0 0}.block-heading h2{font:600 17px/24px var(--font);margin:0 0 6px}.block-heading p{font:400 13px/18px var(--font);margin:0}.block{display:grid;align-content:start;gap:10px;min-height:156px;padding:16px;border-radius:12px;scroll-margin-top:100px;background:var(--surface)}.block:nth-of-type(2n){background:var(--subtle)}.block.media-block{background:#f0e9df}.block.product-block{background:#e5eee8}.block.related-block{background:#f0e9df}.block.active-block{border-color:var(--accent)}.block-head{align-items:start;gap:8px;margin:0;flex-wrap:wrap}.block-type{font:400 12px/18px var(--font);color:var(--accent)}.block-moves,.block-footer{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.block-moves button,.block-footer button,.block-confirm button,.missing-ref button{font:var(--label);color:var(--accent);background:transparent;border:0;border-radius:6px;padding:7px 9px;cursor:pointer;min-height:32px}.block-moves button:disabled{color:var(--muted);opacity:.5;cursor:not-allowed}.block-moves button:hover:not(:disabled),.block-footer button:hover,.block-confirm button:hover{background:var(--subtle);text-decoration:underline}.block-footer{justify-content:flex-end;margin-top:auto;min-height:34px}.block-footer .remove-block{color:var(--danger)}.block-summary{font:600 14px/21px var(--font);color:var(--ink);margin:0;overflow-wrap:anywhere;white-space:pre-line}.block-editor{display:grid;gap:10px;min-width:0}.block-confirm{padding:12px;border-radius:8px;background:#f8e9e6;color:var(--danger)}.block-confirm p{margin:8px 0}.missing-ref{display:flex;justify-content:space-between;gap:8px;color:var(--danger);font:var(--label)}.add-block{flex-wrap:wrap;gap:12px}.add-block label{min-width:180px;flex:1}
 .editor-settings{background:#f0e9df;padding:24px;display:grid;align-content:start;gap:18px}.editor-settings>h2{font:600 18px/24px var(--font);margin:0}.setting-card{background:var(--surface);border-radius:10px;padding:18px;min-width:0}.setting-card h3{font:600 15px/20px var(--font);margin:0 0 14px}.setting-card fieldset{margin:0;gap:12px}.setting-card .muted{font:400 13px/19px var(--font)}.block-outline{padding:0;list-style:none;margin:0 0 12px}.block-outline button{display:flex;gap:8px;align-items:start;width:100%;text-align:left;border:0;background:transparent;padding:7px 4px;color:var(--ink);font:var(--label);cursor:pointer}.block-outline button span{color:var(--muted)}.block-outline button:hover{text-decoration:underline}.publication-card{background:#e5eee8}.validation-panel{border:1px solid #dfc7bf;border-radius:8px;padding:12px;background:#fff7f3}.validation-panel b{color:var(--danger);font:var(--label)}.validation{padding-left:20px;font:400 13px/19px var(--font);overflow-wrap:anywhere}.readiness{color:var(--success);font:var(--label);margin:0}.confirm{scroll-margin-top:160px}.version-state{background:var(--canvas);border-radius:12px;border:1px solid var(--line);padding:22px;margin-bottom:24px}.version-state h2{font:600 22px/28px var(--font);margin:0 0 8px}.version-state>.muted{margin:0 0 12px}.version-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}.version-card{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:18px;min-height:155px}.version-card h3{margin:14px 0 6px}.version-card p{font:400 14px/21px var(--font);color:var(--muted);overflow-wrap:anywhere}.version-card small{margin:12px 0 0}
 @media(max-width:800px){.cms:has(.editor-workspace){padding:0 16px 32px}.editor-toolbar{margin:0 -16px 20px;padding:10px 16px;gap:8px}.editor-actions{gap:6px}.editor-actions :global(.button),.toolbar-link{padding:6px 10px;min-height:38px}.editor{grid-template-columns:minmax(0,1fr);gap:16px}.editor-main{background:var(--canvas);padding:16px}.editor-main h1{font:600 22px/28px var(--font)}.editor-meta{grid-template-columns:minmax(0,1fr);gap:12px}.block{min-height:144px;padding:14px;scroll-margin-top:160px}.block-moves,.block-footer{gap:3px}.block-moves button,.block-footer button{padding:7px;min-height:34px}.editor-settings{background:var(--canvas);padding:16px;gap:14px}.version-state{padding:16px}.version-grid{grid-template-columns:1fr;gap:12px}.version-card{min-height:0}.version-state h2{font:600 20px/26px var(--font)}.taxonomy-summary{min-height:68px}.editor-actions .toolbar-link{font-size:12px}}
  .operation-progress,.operation-error,.projection-warning{border:1px solid var(--line);border-radius:10px;padding:14px;margin:12px 0;background:var(--subtle);color:var(--ink);font:400 14px/20px var(--font)}.operation-progress{display:flex;align-items:center;gap:10px}.progress-dot{width:12px;height:12px;border:2px solid var(--line);border-top-color:var(--accent);border-radius:50%;animation:progress-spin .8s linear infinite;flex-shrink:0}@keyframes progress-spin{to{transform:rotate(360deg)}}@media(prefers-reduced-motion:reduce){.progress-dot{animation:none}}.operation-error{background:#f8e9e6;border-color:#edd0c9;color:var(--danger)}.operation-error h2{font:600 18px/24px var(--font);margin:0 0 8px}.operation-error p,.projection-warning p{margin:0 0 12px;overflow-wrap:anywhere}.recovery-actions{display:flex;gap:8px;flex-wrap:wrap}.projection-warning{background:#f0e9df;color:var(--ink)}.schedule-state{padding:14px;border:1px solid var(--line);border-radius:10px;background:var(--surface)}.schedule-state b{font:var(--label);color:var(--accent)}.schedule-state p{margin:8px 0 0}.schedule-state small{color:var(--muted);font:var(--label);margin:8px 0}.schedule-state :global(.button){align-self:start}
  @media(max-width:800px){.editor,.filters{grid-template-columns:1fr}.titlebar{align-items:flex-start;flex-wrap:wrap;gap:8px}.cms{padding-top:20px}}
 /* Corroborated composite component states, not a full-shell pixel reference. */
 .inventory-empty.inventory-initial{box-sizing:border-box;max-width:720px;min-height:560px;padding:43px 31px 36px;background:var(--surface);display:flex;flex-direction:column;align-items:flex-start}
 .inventory-empty.inventory-initial h2{font:600 22px/28px var(--font);margin:0 0 8px}
 .inventory-empty.inventory-initial>p{margin:0;color:var(--muted);font:400 14px/20px var(--font)}
 .inventory-empty-message{box-sizing:border-box;width:100%;min-height:148px;border-radius:12px;background:var(--subtle);padding:24px;display:grid;align-content:center;gap:10px;margin:46px 0 0}
 .inventory-empty-message strong{font:600 16px/22px var(--font)}.inventory-empty-message p{margin:0;color:var(--muted);font:400 13px/19px var(--font)}
 .inventory-empty.inventory-initial>a.primary{margin-top:50px;min-height:40px;background:var(--ink);color:var(--surface);padding:8px 16px}
 .inventory-empty.inventory-initial>small{margin:30px 0 0;font:400 12px/18px var(--font);color:var(--muted)}
 /* Search-query no-result, source 864:4368: distinct from an empty inventory or filter-only state. */
 .inventory-empty.inventory-search-empty{box-sizing:border-box;max-width:720px;min-height:560px;padding:43px 31px 36px;background:var(--surface);border-radius:14px;display:flex;flex-direction:column;align-items:flex-start;min-width:0;overflow-wrap:anywhere}
 .inventory-empty.inventory-search-empty h2{font:600 22px/28px var(--font);margin:0 0 8px}
 .inventory-empty.inventory-search-empty>.inventory-search-query{margin:0;max-width:100%;min-width:0;white-space:pre-wrap;overflow-wrap:anywhere;font:400 14px/20px var(--font);color:var(--muted)}
 .inventory-search-empty>.inventory-search-guidance{box-sizing:border-box;width:100%;min-height:140px;margin:38px 0 0;padding:24px;display:flex;align-items:center;border-radius:12px;background:var(--subtle);color:var(--ink);font:500 15px/22px var(--font)}
 .inventory-search-empty :global(.button.inventory-search-clear){box-sizing:border-box;margin:46px 0 0;width:126px;max-width:100%;min-height:44px;padding:0 16px;justify-content:flex-start;background:var(--ink);color:var(--surface);border-radius:8px}
 .inventory-search-empty :global(.button.inventory-search-clear:focus-visible){outline:2px solid var(--accent);outline-offset:2px}
 .inventory-search-empty>.inventory-search-note{margin:32px 0 0;color:var(--muted);font:400 12px/18px var(--font)}
 @media(max-width:480px){.inventory-empty.inventory-search-empty{min-height:620px;padding:43px 23px 36px}}
 .type-chooser{padding:23px}.type-chooser h1{font:600 23px/30px var(--font);margin:0 0 4px}
 .type-chooser>.muted{font:400 14px/20px var(--font);margin:0 0 28px}
 .type-chooser .type-card{min-height:110px}.type-chooser .inventory-note{margin:10px 0 0;color:var(--accent)}
 @media(max-width:480px){
  .inventory-empty.inventory-initial{padding:32px 23px;min-height:0}.inventory-empty-message{margin-top:32px;padding:16px}
  .inventory-empty.inventory-initial>a.primary{margin-top:34px}
  .type-chooser{padding:15px;margin-inline:-8px}
  .type-chooser .type-card{display:flex;flex-direction:column;align-items:flex-start;justify-content:space-between;min-height:150px;gap:12px;padding:15px}
  .type-chooser .type-card>span{margin-left:15px;margin-bottom:6px}
  .type-chooser>.muted{font:400 13px/19px var(--font)}
  .type-chooser .inventory-note{margin-top:18px}
 }
 /* Local chooser bar follows the corroborated 720/390 component, without changing the Admin shell. */
 .inventory-empty.inventory-initial>a.primary{box-sizing:border-box;width:160px;min-width:0;max-width:100%}
 .cms:has(.chooser-workspace){padding:0 0 40px}
 .chooser-workspace{max-width:768px;margin:0 auto}
 .chooser-workspace .choose-head{box-sizing:border-box;min-height:64px;padding:12px 24px;gap:16px;margin:0;background:var(--canvas);display:flex;align-items:center;justify-content:space-between}
 .chooser-workspace .choose-head nav{margin:0;color:var(--ink);font:var(--label)}
 .chooser-workspace .choose-head nav a{color:inherit;text-decoration:none}
 .chooser-workspace .choose-head nav a:hover{text-decoration:underline}
 .chooser-workspace .choose-head .secondary-link{box-sizing:border-box;display:inline-flex;align-items:center;min-width:86px;min-height:38px;padding:8px 16px;background:var(--surface);color:var(--ink);border-radius:8px;text-decoration:none;font:var(--label)}
 .chooser-workspace .type-chooser{margin:28px 24px 32px}
 @media(max-width:480px){
  .chooser-workspace .choose-head{display:grid;grid-template-columns:minmax(0,1fr);align-content:space-between;gap:4px;min-height:92px;padding:12px 16px 10px}
  .chooser-workspace .choose-head .secondary-link{justify-self:end;min-width:70px}
  .chooser-workspace .type-chooser{margin:20px 16px 24px}
 }
</style>
