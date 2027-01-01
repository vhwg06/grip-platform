/** Content owns editorial composition only. Prices, sellability and product state come from Catalog. */
import {validScheduleTimezone} from './schedule-time.ts';
export type Kind = 'article'|'guide'|'landing';
export type BlockType = 'heading'|'paragraph'|'callout'|'product'|'products'|'media'|'category'|'related'|'business';
export type Block = {kind:BlockType; value:string; alt?:string|null};
export type MediaUploadTarget={path:string;documentId:string;epoch:number;index:number;block:Block};
/** Uploaded media belongs to the exact editor/block that requested it, not
 * whatever block happens to occupy that index after an async response. */
export function mediaUploadTargetMatches(target:MediaUploadTarget,path:string,documentId:string,epoch:number,blocks:readonly Block[]):boolean{
 return target.path===path&&target.documentId===documentId&&target.epoch===epoch&&blocks[target.index]===target.block&&target.block.kind==='media';
}
export type Doc = {slug:string; title:string; summary:string; kind:Kind; tags:string[]; blocks:Block[]; seo_title?:string; seo_description?:string};
export type Status = 'draft'|'published'|'unpublished'|'archived';
export type PublicItem = Doc & {id:string; featured_rank:number|null};
export type RecordItem = PublicItem & {status:Status; revision:number; has_draft_changes:boolean; updated_at:string; live_order_at:string|null; publish_at:string|null; unpublish_at:string|null; schedule_timezone?:string|null; schedule_error:string|null; live:Doc|null; queued:Doc|null};
export type ScheduleFilter = ''|'pending'|'failed'|'none';
export function matchesScheduleFilter(row:Pick<RecordItem,'publish_at'|'unpublish_at'|'schedule_error'>,filter:ScheduleFilter):boolean{
  const pending=!!(row.publish_at||row.unpublish_at),failed=!!row.schedule_error;
  if(filter==='pending')return pending;
  if(filter==='failed')return failed;
  if(filter==='none')return !pending&&!failed;
  return true;
}
export type ScheduleFieldErrors={publish:string;unpublish:string};
export const SCHEDULE_ORDER_ERROR='Thời điểm gỡ phải sau thời điểm xuất bản.';
/** A scheduled publication consumes a saved working revision just like
 * Publish now; a scheduled unpublish only affects the current live item. */
export function schedulePublicationBlockers(publishAt:string|null,readinessIssues:readonly string[]):readonly string[]{
 return publishAt?readinessIssues:[];
}
/** Local editor preflight for the same temporal/state conditions the backend
 * validates. The backend still rechecks its authoritative clock and state. */
export function scheduleFieldErrors(publishAt:string,unpublishAt:string,status:Status,now:number):ScheduleFieldErrors{
 const p=publishAt?Date.parse(publishAt):null,u=unpublishAt?Date.parse(unpublishAt):null;
 const publish=p===null?'':!Number.isFinite(p)?'Chọn thời điểm xuất bản hợp lệ.':p<=now?'Thời điểm xuất bản phải nằm trong tương lai.':'';
 let unpublish=u===null?'':!Number.isFinite(u)?'Chọn thời điểm gỡ hợp lệ.':u<=now?'Thời điểm gỡ phải nằm trong tương lai.':'';
 if(!unpublish&&u!==null){
  if(p!==null&&!publish&&u<=p)unpublish=SCHEDULE_ORDER_ERROR;
  else if(p===null&&status!=='published')unpublish='Nội dung chưa xuất bản. Chọn thời điểm xuất bản hoặc bỏ giờ gỡ.';
 }
 return {publish,unpublish};
}
export type CategoryOption={key:string;label:string};
export const resolveCategory=(value:string,options:readonly CategoryOption[])=>options.find(c=>c.key===value)??options.find(c=>c.label===value);
/** Filter canonical picker labels without dropping an already selected value.
 * Stored category labels and related slugs remain supported alongside canonical keys/IDs. */
export function referenceMatches(query:string,label:string,secondary=''){
 return normalize(label+' '+secondary).includes(normalize(query));
}
export function categoryPickerOptions(options:readonly CategoryOption[],query:string,selected:string){
 return options.filter(c=>c.key===selected||c.label===selected||referenceMatches(query,c.label,c.key));
}
export function relatedPickerOptions(items:readonly PublicItem[],query:string,selected:string,currentId:string){
 return items.filter(r=>r.id!==currentId&&(r.id===selected||r.slug===selected||referenceMatches(query,r.title,r.slug)));
}
/** Check related blocks against the same published options used by the editor.
 * Preserve old slug references as well as canonical IDs. Missing projection is
 * not evidence that a particular reference was withdrawn. */
export function relatedReferenceIssues(doc:Doc,items:readonly PublicItem[],currentId:string,projectionKnown=true):string[]{
 return doc.blocks.flatMap((b,index)=>{
  if(b.kind!=='related'||!b.value.trim())return [];
  const field='Khối '+(index+1)+' (Nội dung liên quan): ';
  if(!projectionKnown)return [field+'chưa xác nhận được nội dung công khai. Đọc lại trạng thái công khai.'];
  const matches=(r:PublicItem)=>r.id===b.value||r.slug===b.value;
  if(items.some(r=>r.id!==currentId&&matches(r)))return [];
  if((currentId&&b.value===currentId)||items.some(r=>r.id===currentId&&matches(r)))
    return [field+'không thể trỏ về chính nội dung đang biên tập. Chọn nội dung khác hoặc bỏ khối.'];
  return [field+'nội dung tham chiếu không còn được xuất bản. Chọn nội dung khác hoặc bỏ khối.'];
 });
}
export type Mutation = 'publish'|'unpublish'|'archive';
export type PublicationIntent={id:string;revision:number;op:Mutation};
export type PublicationContext={id:string;revision:number;status:Status|undefined;locked:boolean;readinessIssues:number};
/** A confirmation belongs to one saved revision, and must still satisfy the
 * same lifecycle/readiness guards when acted on. The server rechecks state. */
export function canConfirmPublicationAction(intent:PublicationIntent,current:PublicationContext):boolean{
 if(!intent.id||intent.id!==current.id||intent.revision!==current.revision||current.locked||!current.status||current.status==='archived')return false;
 if(intent.op==='publish')return current.readinessIssues===0;
 if(intent.op==='unpublish')return current.status==='published';
 return intent.op==='archive';
}
export const taxonomy = ['Phòng khách','Phòng ngủ','Phòng bếp','Góc làm việc','Không gian nhỏ','Sắp xếp & lưu trữ','Làm việc tại nhà'] as const;
export const kinds:Record<Kind,string>={article:'Bài viết',guide:'Cẩm nang',landing:'Bộ chủ đề'};
export const statuses:Record<Status,string>={draft:'Bản nháp',published:'Đã xuất bản',unpublished:'Đã ngừng xuất bản',archived:'Đã lưu trữ'};
export const blockTypes:Record<BlockType,string>={heading:'Tiêu đề mục',paragraph:'Đoạn văn',callout:'Ghi chú',product:'Sản phẩm',products:'Nhóm sản phẩm',media:'Hình ảnh',category:'Danh mục',related:'Nội dung liên quan',business:'Giải pháp doanh nghiệp'};
/** Canonical server Option alt: null and absent are the same; empty authored text stays explicit. */
export function documentOf(i:Doc):Doc {return structuredClone({slug:i.slug,title:i.title,summary:i.summary,kind:i.kind,tags:[...i.tags],blocks:i.blocks.map(b=>{const block={...b};if(block.alt==null)delete block.alt;return block;}),seo_title:i.seo_title??'',seo_description:i.seo_description??''});}
export type DraftSaveIntent={path:string;id:string;revision:number;creating:boolean;document:Doc};
type DraftReadbackRow=Doc&{id:string;revision:number};
/** Reconcile against the exact submitted identity/document, never a later
 * edited slug or draft. An unchanged revision is not proof of a committed save. */
export function classifyDraftSaveReadback<T extends DraftReadbackRow>(intent:DraftSaveIntent,rows:readonly T[]):{kind:'matched'|'unchanged'|'conflict';row:T}|{kind:'missing'}{
 const row=intent.creating?rows.find(r=>r.slug===intent.document.slug):rows.find(r=>r.id===intent.id);
 if(!row)return {kind:'missing'};
 if(!intent.creating&&row.revision===intent.revision)return {kind:'unchanged',row};
 if((intent.creating||row.revision>intent.revision)&&JSON.stringify(documentOf(row))===JSON.stringify(documentOf(intent.document)))return {kind:'matched',row};
 return {kind:'conflict',row};
}
export function canSaveDraft(working:boolean,uncertain:boolean,conflict:boolean,archived:boolean,pending:boolean):boolean{
 return !working&&!uncertain&&!conflict&&!archived&&!pending;
}
export const blank=():Doc=>({slug:'',title:'',summary:'',kind:'article',tags:[],blocks:[{kind:'paragraph',value:''}],seo_title:'',seo_description:''});
export const uploadedMedia=(v:string)=>/^media:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(v);
// Match backend content.rs valid_media for local editorial assets. This is
// shape validation only; it does not probe resources or change media access.
function localEditorialAssetPath(value:string):boolean{
  return value.startsWith('/assets/')&&!value.includes('..')&&!value.includes('//')&&
    !/[^A-Za-z0-9/_\-.]/.test(value)&&['.png','.jpg','.jpeg','.webp','.avif'].some(ext=>value.endsWith(ext));
}
/** A draft image may be reviewed before its author supplies a meaningful alternative.
 * Preview labels the missing description explicitly; public projection stays strict. */
export function editorialMediaProjection(block:Block,preview=false):{value:string;alt:string}|undefined{
  if(block.kind!=='media'||!preview&&!block.alt?.trim())return;
  if(!uploadedMedia(block.value)&&!localEditorialAssetPath(block.value))return;
  return {value:block.value,alt:block.alt?.trim()?block.alt:'Ảnh bản nháp chưa có mô tả thay thế'};
}
const codePointLength=(value:string)=>Array.from(value).length;
/** Match backend Rust chars().count(), not UTF-16 code units. Optional SEO fields
 * may be empty; only out-of-range metadata is invalid. */
export function seoFieldErrors(d:Pick<Doc,'seo_title'|'seo_description'>){
  return {
    title:codePointLength(d.seo_title??'')>180?'Tiêu đề SEO tối đa 180 ký tự. Rút ngắn tiêu đề.':'',
    description:codePointLength(d.seo_description??'')>500?'Mô tả SEO tối đa 500 ký tự. Rút ngắn mô tả.':''
  };
}
type PublicationValidation='new-publication'|'queued-execution';
export function validDocument(d:Doc, complete:boolean, productIds?:readonly string[],allowedTags:readonly string[]=taxonomy):string[]{
  return documentIssues(d,complete,productIds,allowedTags,'new-publication');
}
function documentIssues(d:Doc,complete:boolean,productIds:readonly string[]|undefined,allowedTags:readonly string[],publication:PublicationValidation):string[]{
  const errors:string[]=[];
  if(!d.title.trim() || codePointLength(d.title)>180)errors.push('Tiêu đề phải có từ 1 đến 180 ký tự.');
  if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(d.slug)||d.slug.length>90)errors.push('Slug chỉ dùng chữ thường không dấu, số và dấu gạch ngang.');
  if(!Object.hasOwn(kinds,d.kind))errors.push('Chọn loại nội dung hợp lệ.');
  if(codePointLength(d.summary)>500 || (complete&&!d.summary.trim()))errors.push('Nhập phần giới thiệu, tối đa 500 ký tự.');
  const seo=seoFieldErrors(d);if(seo.title)errors.push(seo.title);if(seo.description)errors.push(seo.description);
  if(d.tags.length>10 || d.tags.some(t=>!allowedTags.includes(t))||new Set(d.tags).size!==d.tags.length)errors.push('Chủ đề không hợp lệ.');
  if(d.blocks.length>60||complete&&!d.blocks.length)errors.push('Nội dung cần từ 1 đến 60 khối.');
  for(const [index,b] of d.blocks.entries()){
    const invalidSingle=complete&&publication==='new-publication'&&b.kind==='product'&&(!b.value.trim()||b.value.includes(','));
    if(!Object.hasOwn(blockTypes,b.kind)||complete&&!b.value.trim()&&!invalidSingle)errors.push('Khối '+(index+1)+': kiểm tra nội dung.');
    if(invalidSingle)errors.push('Khối '+(index+1)+' (Sản phẩm): chọn đúng một sản phẩm hoặc dùng khối nhóm sản phẩm.');
    if(codePointLength(b.value)>5000)errors.push('Khối '+(index+1)+': nội dung tối đa 5000 ký tự. Rút ngắn nội dung.');
    if(b.alt!=null&&codePointLength(b.alt)>500)errors.push('Khối '+(index+1)+(b.kind==='media'?' (Hình ảnh)':'')+': mô tả thay thế tối đa 500 ký tự. Rút ngắn mô tả.');
    if(b.kind==='media'){
      const field='Khối '+(index+1)+' (Hình ảnh): ';
      if((b.value || complete) && !uploadedMedia(b.value) && !localEditorialAssetPath(b.value))
        errors.push(field+'chọn ảnh đã tải lên hoặc nhập đường dẫn tài nguyên ảnh hợp lệ.');
      if(complete && !b.alt?.trim())
        errors.push(field+'nhập mô tả thay thế cho ảnh.');
    }
    if(complete&&!invalidSingle&&(b.kind==='product'||b.kind==='products')&&productIds&&b.value.split(',').some(id=>!productIds.includes(id.trim()))){
      const field='Khối '+(index+1)+' ('+blockTypes[b.kind]+'): ';
      const repair=b.kind==='product'?'chọn sản phẩm còn khả dụng hoặc bỏ khối này.':'thay thế hoặc bỏ sản phẩm không còn khả dụng.';
      errors.push(field+'sản phẩm tham chiếu không còn khả dụng; '+repair);
    }
    if(complete&&b.kind==='category'&&(!b.value.trim()||b.value.length>100))errors.push('Danh mục không hợp lệ.');
  }
  return [...new Set(errors)];
}
// Mirrors the public query: explicit rank, most recent public change, stable ID.
type PublicOrderItem=Pick<RecordItem,'id'|'featured_rank'|'live_order_at'>;
export function comparePublicOrder(a:PublicOrderItem,b:PublicOrderItem):number{
 const rank=(a.featured_rank??Infinity)-(b.featured_rank??Infinity);
 if(rank)return rank;
 if(a.live_order_at!==b.live_order_at){
  if(!a.live_order_at)return 1;if(!b.live_order_at)return -1;
  const time=Date.parse(b.live_order_at)-Date.parse(a.live_order_at);
  if(time)return time;
  // PostgreSQL timestamps can have fractions finer than JS Date milliseconds.
  const fraction=(v:string)=>Number((v.match(/\.(\d+)(?:Z|[+-]\d\d:\d\d)$/)?.[1]??'').padEnd(9,'0').slice(0,9));
  const sub=fraction(b.live_order_at)-fraction(a.live_order_at);if(sub)return sub;
 }
 return a.id<b.id?-1:a.id>b.id?1:0;
}
export function restorePublicOrder(r:RecordItem):RecordItem{
 // Old localStorage rows predate this field. Capture the old timestamp once,
 // before any subsequent draft/schedule write can change updated_at.
 return r.live_order_at===undefined?{...r,live_order_at:r.status==='published'&&r.live?r.updated_at:null}:r;
}
export function publicItems(rs:RecordItem[]):PublicItem[]{
  return rs.map(restorePublicOrder).filter(r=>r.status==='published'&&r.live).sort(comparePublicOrder).map(r=>({...documentOf(r.live!),id:r.id,featured_rank:r.featured_rank}));
}
export function projectDoc(d:Doc,id:string,now:string):RecordItem{return {...documentOf(d),id,status:'draft',revision:1,updated_at:now,live_order_at:null,has_draft_changes:true,featured_rank:null,live:null,queued:null,publish_at:null,unpublish_at:null,schedule_timezone:null,schedule_error:null};}
export function assertUniqueSlug(rs:RecordItem[],d:Doc,exclude?:string){if(rs.some(r=>r.id!==exclude && (r.slug===d.slug||r.live?.slug===d.slug||r.queued?.slug===d.slug)))throw Error('Slug đã thuộc về nội dung khác.');}
export function saveDraft(current:RecordItem,d:Doc,now:string,allowedTags:readonly string[]=taxonomy):RecordItem{
  if(current.status==='archived')throw Error('Nội dung đã lưu trữ, không thể chỉnh sửa.');
  const errors=validDocument(d,false,undefined,allowedTags);if(errors.length)throw Error(errors.join(' '));
  return {...current,...documentOf(d),has_draft_changes:JSON.stringify(documentOf(d))!==JSON.stringify(current.live),updated_at:now,revision:current.revision+1};
}
export function mutate(r:RecordItem, action:Mutation,now:string,productIds:string[], source:Doc=r,allowedTags:readonly string[]=taxonomy):RecordItem{
  return transitionContent(r,action,now,productIds,source,allowedTags,'new-publication');
}
function transitionContent(r:RecordItem,action:Mutation,now:string,productIds:string[],source:Doc,allowedTags:readonly string[],publication:PublicationValidation):RecordItem{
  if(r.status==='archived')throw Error('Nội dung đã lưu trữ.');
  if(action==='unpublish'&&r.status!=='published')throw Error('Chỉ ngừng xuất bản nội dung đang hiển thị.');
  if(action==='publish'){const errors=documentIssues(source,true,productIds,allowedTags,publication);if(errors.length)throw Error(errors.join(' '));}
  const live=action==='publish'?documentOf(source):null;
  return {...r,live,status:action==='publish'?'published':action==='unpublish'?'unpublished':'archived',
    revision:r.revision+1,updated_at:now,live_order_at:live?now:null,has_draft_changes:!live||JSON.stringify(documentOf(r))!==JSON.stringify(live),featured_rank:live?r.featured_rank:null,
    publish_at:null,unpublish_at:null,schedule_timezone:null,queued:null,schedule_error:null};
}
export function setFeaturedRank(r:RecordItem,featured_rank:number|null,now:string):RecordItem{
 if(featured_rank!==null&&(r.status!=='published'||!Number.isInteger(featured_rank)||featured_rank<0||featured_rank>10000))throw Error('Chỉ xếp thứ tự nội dung đã xuất bản.');
 return {...r,revision:r.revision+1,featured_rank,updated_at:now,live_order_at:r.status==='published'?now:null};
}
export function schedule(r:RecordItem,publish_at:string|null,unpublish_at:string|null,now:string,productIds:string[],allowedTags:readonly string[]=taxonomy,schedule_timezone:string|null=null):RecordItem{
  if(r.status==='archived')throw Error('Nội dung đã lưu trữ.');
  for(const t of [publish_at,unpublish_at])if(t&&(!Number.isFinite(Date.parse(t))||Date.parse(t)<=Date.parse(now)))throw Error('Lịch phải nằm trong tương lai.');
  if(publish_at&&unpublish_at&&Date.parse(publish_at)>=Date.parse(unpublish_at))throw Error('Thời điểm gỡ phải sau thời điểm xuất bản.');
  if(unpublish_at&&!publish_at&&r.status!=='published')throw Error('Nội dung chưa xuất bản và chưa có lịch xuất bản.');
  if(publish_at){const errors=validDocument(r,true,productIds,allowedTags);if(errors.length)throw Error(errors.join(' '));}
  const zone=publish_at||unpublish_at?schedule_timezone:null;
  if(zone!==null&&!validScheduleTimezone(zone))throw Error('Múi giờ lên lịch không hợp lệ.');
  return {...r,publish_at,unpublish_at,schedule_timezone:zone,queued:publish_at?documentOf(r):null,schedule_error:null,updated_at:now,revision:r.revision+1};
}
export function applySchedules(rs:RecordItem[],now:string,productIds:string[],allowedTags:readonly string[]=taxonomy):RecordItem[]{
 return rs.map(original=>{let r=original;
  // An existing queued snapshot was validated when scheduled. Keep its
  // original cardinality semantics while retaining all reference checks.
  if(r.publish_at&&Date.parse(r.publish_at)<=Date.parse(now)){const later=r.unpublish_at,zone=r.schedule_timezone??null;try{r={...transitionContent(r,'publish',now,productIds,r.queued??r,allowedTags,r.queued?'queued-execution':'new-publication'),unpublish_at:later,schedule_timezone:later?zone:null};}
   catch(e){r={...r,publish_at:null,queued:null,unpublish_at:null,schedule_timezone:null,schedule_error:e instanceof Error?e.message:'Không thể xuất bản theo lịch.',revision:r.revision+1};}}
  if(r.unpublish_at&&Date.parse(r.unpublish_at)<=Date.parse(now)&&r.status==='published')r=mutate(r,'unpublish',now,productIds,r,allowedTags);
  return r;
 });
}
export function normalize(s:string){return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/gi,'d').trim().toLocaleLowerCase('vi');}
export function findPublic(rs:PublicItem[],q:string,tag:string,kind:string){const term=normalize(q);return rs.filter(r=>(!kind||r.kind===kind)&&(!tag||r.tags.includes(tag))&&(!term||normalize([r.title,r.summary,...r.tags].join(' ')).includes(term)));}
