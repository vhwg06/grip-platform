import test from 'node:test';
import assert from 'node:assert/strict';
import { applySchedules, assertUniqueSlug, blank, canConfirmPublicationAction, canSaveDraft, categoryPickerOptions, classifyDraftSaveReadback, comparePublicOrder, editorialMediaProjection, findPublic, matchesScheduleFilter, mediaUploadTargetMatches, referenceMatches, relatedPickerOptions, relatedReferenceIssues, mutate, projectDoc, publicItems, restorePublicOrder, saveDraft, schedule, setFeaturedRank, scheduleFieldErrors, schedulePublicationBlockers, seoFieldErrors, validDocument } from '../src/features/content/domain.ts';
const d={...blank(),title:'Bài viết',slug:'bai-viet',summary:'Giới thiệu',tags:['Phòng khách'],blocks:[{kind:'paragraph',value:'Nội dung'}]};
const now='2026-02-01T00:00:00Z', later='2026-02-02T00:00:00Z', after='2026-02-03T00:00:00Z';
const row=()=>projectDoc(d,'one',now);
test('private draft, preview and published revisions are isolated',()=>{let r=row();assert.deepEqual(publicItems([r]),[]);r=mutate(r,'publish',now,[]);r=saveDraft(r,{...d,title:'Thay đổi'},later);assert.equal(publicItems([r])[0].title,'Bài viết');assert.ok(r.has_draft_changes);r=mutate(r,'publish',later,[]);assert.equal(publicItems([r])[0].title,'Thay đổi');});
test('reject unready content, invalid alt, invalid references, uncontrolled taxonomy',()=>{assert.ok(validDocument({...d,blocks:[]},true).length);assert.ok(validDocument({...d,blocks:[{kind:'media',value:'/assets/a.png'}]},true).length);assert.ok(validDocument({...d,blocks:[{kind:'product',value:'unavailable'}]},true,[]).length);assert.ok(validDocument({...d,tags:['any']},true).length);});
test('slug uniqueness spans draft and public versions',()=>{let r=mutate(row(),'publish',now,[]);r=saveDraft(r,{...d,slug:'new-slug'},later);assert.throws(()=>assertUniqueSlug([r],d));assert.throws(()=>assertUniqueSlug([r],{...d,slug:'new-slug'}));});
test('future publication captures revision and date order, cancellation stays nonpublic',()=>{let r=schedule(row(),later,after,now,[]);assert.throws(()=>schedule(r,after,later,now,[]));assert.equal(publicItems([r]).length,0);const off=schedule(r,null,null,now,[]);assert.equal(off.status,'draft');r=saveDraft(r,{...d,title:'Sau khi lên lịch'},now);const [due]=applySchedules([r],later,[]);assert.equal(due.live.title,'Bài viết');assert.equal(due.has_draft_changes,true);assert.equal(publicItems(applySchedules([due],after,[])).length,0);});
test('invalidated scheduled references retain old live version and observable failure',()=>{const old=mutate(row(),'publish',now,[]);const next=saveDraft(old,{...d,blocks:[{kind:'product',value:'moc'}]},now);const queued=schedule(next,later,null,now,['moc']);assert.equal(matchesScheduleFilter(queued,'pending'),true);assert.equal(matchesScheduleFilter(queued,'failed'),false);const [due]=applySchedules([queued],later,[]);assert.ok(due.schedule_error);assert.equal(matchesScheduleFilter(due,'failed'),true);assert.equal(matchesScheduleFilter(due,'pending'),false);assert.equal(matchesScheduleFilter(due,'none'),false);assert.equal(due.status,'published');assert.equal(due.live_order_at,old.live_order_at);assert.equal(due.live.blocks[0].kind,'paragraph');});
test('published eligibility excludes archived even if previously featured; returns stable sorted search',()=>{const r={...mutate(row(),'publish',now,[]),featured_rank:1};assert.equal(findPublic(publicItems([r]),'bai','Phòng khách','article').length,1);const archive=mutate(r,'archive',later,[]);assert.equal(archive.featured_rank,null);assert.equal(publicItems([archive]).length,0);assert.throws(()=>saveDraft(archive,d,after));});

test('media readiness points to each affected block and reports source and alternative separately', () => {
  const path = '/assets/chair.png';
  const doc = {...d, blocks: [
    {kind:'paragraph',value:'Mở đầu'},
    {kind:'media',value:path,alt:'  '},
    {kind:'media',value:'broken',alt:''}
  ]};
  const alt2='Khối 2 (Hình ảnh): nhập mô tả thay thế cho ảnh.';
  const alt3='Khối 3 (Hình ảnh): nhập mô tả thay thế cho ảnh.';
  const src3='Khối 3 (Hình ảnh): chọn ảnh đã tải lên hoặc nhập đường dẫn tài nguyên ảnh hợp lệ.';
  assert.deepEqual(validDocument(doc,true),[alt2,src3,alt3]);
  assert.deepEqual(validDocument(doc,false),[src3]);
  doc.blocks[1].alt='Ghế gỗ cạnh cửa sổ';
  assert.deepEqual(validDocument(doc,true),[src3,alt3]);
  doc.blocks[2].value=path;
  assert.deepEqual(validDocument(doc,false),[]);
  assert.deepEqual(validDocument(doc,true),[alt3]);
  doc.blocks[2].alt='Ghế nhìn từ bên hông';
  assert.deepEqual(validDocument(doc,true),[]);
});

test('private draft preview retains valid incomplete media without relaxing public eligibility', () => {
  const asset={kind:'media',value:'/assets/chair.webp'};
  const upload={kind:'media',value:'media:12ab34cd-1234-5678-9abc-123456789abc',alt:'  '};
  for (const block of [asset,upload]) {
    assert.equal(editorialMediaProjection(block),undefined);
    assert.deepEqual(editorialMediaProjection(block,true),{value:block.value,alt:'Ảnh bản nháp chưa có mô tả thay thế'});
    assert.ok(validDocument({...d,blocks:[block]},true).length);
    assert.deepEqual(validDocument({...d,blocks:[block]},false),[]);
    const complete={...block,alt:'Ghế gỗ cạnh cửa sổ'};
    assert.deepEqual(editorialMediaProjection(complete,true),editorialMediaProjection(complete));
  }
  assert.equal(editorialMediaProjection({kind:'media',value:'bad-path'},true),undefined);
  assert.equal(editorialMediaProjection({kind:'paragraph',value:'/assets/chair.webp'},true),undefined);
});

test('local editorial asset grammar stays consistent across draft validation and preview/public projection',()=>{
 const alt='Ảnh minh họa phòng khách';
 for(const value of ['/assets/chair-01.jpg','/assets/content/room.v2.webp','/assets/content/hero.png','/assets/guide_image.jpeg','/assets/room.avif']){
  const block={kind:'media',value,alt};
  const doc={...d,blocks:[block]};
  assert.deepEqual(validDocument(doc,false),[],value);
  assert.deepEqual(validDocument(doc,true),[],value);
  assert.deepEqual(editorialMediaProjection(block,true),{value,alt});
  assert.deepEqual(editorialMediaProjection(block),{value,alt});
 }
 const message='Khối 1 (Hình ảnh): chọn ảnh đã tải lên hoặc nhập đường dẫn tài nguyên ảnh hợp lệ.';
 for(const value of ['/assets/content//room.webp','/assets/content/room..v2.webp','/assets/content/room.bmp','/assets/content/room.WEBP','/assets/content/room photo.webp','https://example.invalid/room.webp']){
  const block={kind:'media',value,alt};
  const doc={...d,blocks:[block]};
  assert.deepEqual(validDocument(doc,false),[message],value);
  assert.deepEqual(validDocument(doc,true),[message],value);
  assert.equal(editorialMediaProjection(block,true),undefined,value);
  assert.equal(editorialMediaProjection(block),undefined,value);
 }
 const empty={kind:'media',value:'',alt:''};
 assert.deepEqual(validDocument({...d,blocks:[empty]},false),[]);
 assert.ok(validDocument({...d,blocks:[empty]},true).length);
 assert.equal(editorialMediaProjection(empty,true),undefined);
 assert.equal(editorialMediaProjection(empty),undefined);
});

test('canonical content reference pickers search Vietnamese labels and preserve selected legacy or canonical references',()=>{
  const categories=[{key:'bench',label:'Ghế băng'},{key:'sofa',label:'Ghế sofa'},{key:'storage',label:'Tủ lưu trữ'}];
  assert.ok(referenceMatches('  ghe bang ',categories[0].label));
  assert.deepEqual(categoryPickerOptions(categories,'ghe bang',''),[categories[0]]);
  assert.deepEqual(categoryPickerOptions(categories,'ghe bang','sofa'),[categories[0],categories[1]]);
  assert.deepEqual(categoryPickerOptions(categories,'no match','Tủ lưu trữ'),[categories[2]]);
  assert.deepEqual(categoryPickerOptions(categories,'no match','missing'),[]);
  assert.deepEqual(categoryPickerOptions([],'','all'),[]);
  const items=[
    {...d,id:'self',slug:'bai-dang-sua',title:'Ghế băng hiện tại'},
    {...d,id:'other',slug:'chon-ghe-bang',title:'Chọn ghế băng'},
    {...d,id:'other2',slug:'luu-tru',title:'Sắp xếp & lưu trữ'}
  ];
  assert.deepEqual(relatedPickerOptions(items,'ghe bang','', 'self'),[items[1]]);
  assert.deepEqual(relatedPickerOptions(items,'ghe bang','luu-tru','self'),[items[1],items[2]]);
  assert.deepEqual(relatedPickerOptions(items,'no match','other2','self'),[items[2]]);
  assert.deepEqual(relatedPickerOptions(items,'no match','self','self'),[]);
  assert.deepEqual(relatedPickerOptions(items,'no match','missing','self'),[]);
  assert.deepEqual(relatedPickerOptions([items[0]],'','self','self'),[]);
});

test('inventory schedule filter distinguishes pending actions, failures and no schedule',()=>{
  const noSchedule=row();
  const publish=schedule(row(),later,null,now,[]);
  const unpublish=schedule(mutate(row(),'publish',now,[]),null,later,now,[]);
  const both=schedule(row(),later,after,now,[]);
  const failed={...row(),schedule_error:'Không thể xuất bản theo lịch'};
  const rows=[noSchedule,publish,unpublish,both,failed];
  assert.deepEqual(rows.filter(x=>matchesScheduleFilter(x,'')),rows);
  assert.deepEqual(rows.filter(x=>matchesScheduleFilter(x,'pending')),[publish,unpublish,both]);
  assert.deepEqual(rows.filter(x=>matchesScheduleFilter(x,'failed')),[failed]);
  assert.deepEqual(rows.filter(x=>matchesScheduleFilter(x,'none')),[noSchedule]);
  assert.equal(failed.status,'draft');
  assert.equal(unpublish.status,'published');
});

test('product reference readiness identifies each unavailable product or group block and preserves incomplete drafts',()=>{
  const docs={...d,blocks:[
    {kind:'paragraph',value:'Mở đầu'},
    {kind:'product',value:'unavailable-a'},
    {kind:'products',value:'available,unavailable-b'},
    {kind:'product',value:'unavailable-c'}
  ]};
  const products=['available','other'];
  const single2='Khối 2 (Sản phẩm): sản phẩm tham chiếu không còn khả dụng; chọn sản phẩm còn khả dụng hoặc bỏ khối này.';
  const group3='Khối 3 (Nhóm sản phẩm): sản phẩm tham chiếu không còn khả dụng; thay thế hoặc bỏ sản phẩm không còn khả dụng.';
  const single4='Khối 4 (Sản phẩm): sản phẩm tham chiếu không còn khả dụng; chọn sản phẩm còn khả dụng hoặc bỏ khối này.';
  assert.deepEqual(validDocument(docs,false,products),[]);
  assert.deepEqual(validDocument(docs,true,products),[single2,group3,single4]);
  docs.blocks[1].value='available';
  assert.deepEqual(validDocument(docs,true,products),[group3,single4]);
  docs.blocks[2].value='available,other';
  assert.deepEqual(validDocument(docs,true,products),[single4]);
  docs.blocks[3].value='other';
  assert.deepEqual(validDocument(docs,true,products),[]);
});

test('single-product blocks require exactly one reference for publish or schedule but incomplete drafts remain editable',()=>{
 const products=['moc','noma'];
 const message='Khối 2 (Sản phẩm): chọn đúng một sản phẩm hoặc dùng khối nhóm sản phẩm.';
 for(const value of ['moc','  moc  ']){
  const doc={...d,blocks:[{kind:'paragraph',value:'Mở đầu'},{kind:'product',value}]};
  assert.deepEqual(validDocument(doc,false,products),[]);
  assert.deepEqual(validDocument(doc,true,products),[]);
  const r=saveDraft(row(),doc,now);
  assert.equal(mutate(r,'publish',now,products).live.blocks[1].value,value);
  assert.equal(schedule(r,later,null,now,products).queued.blocks[1].value,value);
 }
 for(const value of ['','   ','moc,noma','moc,moc','moc,',' ,moc']){
  const doc={...d,blocks:[{kind:'paragraph',value:'Mở đầu'},{kind:'product',value}]};
  assert.deepEqual(validDocument(doc,false,products),[]);
  assert.deepEqual(validDocument(doc,true,products),[message]);
  assert.deepEqual(validDocument(doc,true),[message]);
  const r=saveDraft(row(),doc,now);
  assert.equal(r.blocks[1].value,value);
  assert.throws(()=>mutate(r,'publish',now,products),/chọn đúng một sản phẩm/);
  assert.throws(()=>schedule(r,later,null,now,products),/chọn đúng một sản phẩm/);
 }
 const group={...d,blocks:[{kind:'products',value:'moc, noma, moc'}]};
 assert.deepEqual(validDocument(group,true,products),[]);
 assert.equal(mutate(projectDoc(group,'plural',now),'publish',now,products).live.blocks[0].value,group.blocks[0].value);
 assert.match(validDocument({...d,blocks:[{kind:'product',value:'withdrawn'}]},true,products)[0],/không còn khả dụng/);
});

test('existing queued single-product snapshots keep prior semantics and current reference checks',()=>{
 const products=['moc','noma'];
 const legacy={...d,blocks:[{kind:'product',value:'moc,noma'}]};
 const old=mutate(row(),'publish',now,[]);
 const draft=saveDraft(old,legacy,now);
 const queued={...draft,publish_at:later,queued:legacy};
 assert.throws(()=>schedule(draft,later,null,now,products),/chọn đúng một sản phẩm/);
 const [due]=applySchedules([queued],later,products);
 assert.deepEqual(due.live.blocks,legacy.blocks);
 assert.equal(due.status,'published');
 assert.equal(due.queued,null);
 assert.equal(due.schedule_error,null);
 const [removed]=applySchedules([queued],later,['moc']);
 assert.match(removed.schedule_error,/không còn khả dụng/);
 assert.deepEqual(removed.live.blocks,old.live.blocks);
 assert.equal(removed.status,'published');
 assert.deepEqual(publicItems([due])[0].blocks,legacy.blocks);
 const [missingSnapshot]=applySchedules([{...queued,queued:null}],later,products);
 assert.match(missingSnapshot.schedule_error,/chọn đúng một sản phẩm/);
 assert.deepEqual(missingSnapshot.live.blocks,old.live.blocks);
});

test('optional SEO metadata validates field-specific Unicode code point limits matching backend',()=>{
  const title='Tiêu đề SEO tối đa 180 ký tự. Rút ngắn tiêu đề.';
  const description='Mô tả SEO tối đa 500 ký tự. Rút ngắn mô tả.';
  assert.deepEqual(seoFieldErrors({}),{title:'',description:''});
  const atLimit={...d,seo_title:'😀'.repeat(180),seo_description:'a'.repeat(500)};
  assert.deepEqual(seoFieldErrors(atLimit),{title:'',description:''});
  assert.deepEqual(validDocument(atLimit,false),[]);
  assert.deepEqual(validDocument(atLimit,true),[]);
  const invalid={...atLimit,seo_title:atLimit.seo_title+'b',seo_description:atLimit.seo_description+'😀'};
  assert.deepEqual(seoFieldErrors(invalid),{title,description});
  assert.deepEqual(validDocument(invalid,false),[title,description]);
  assert.deepEqual(validDocument(invalid,true),[title,description]);
  invalid.seo_title='';
  assert.deepEqual(validDocument(invalid,false),[description]);
  invalid.seo_description='';
  assert.deepEqual(validDocument(invalid,true),[]);
});

test('related readiness preserves published IDs and slugs, identifies stale/self references and distinguishes unavailable projection',()=>{
  const self={...d,id:'self',slug:'self-live',featured_rank:null};
  const published={...d,id:'other',slug:'other-live',featured_rank:null};
  const draft={...d,slug:'self-draft',blocks:[
    {kind:'related',value:'other'},
    {kind:'related',value:'other-live'},
    {kind:'related',value:'withdrawn'},
    {kind:'related',value:'self'},
    {kind:'related',value:'self-live'},
    {kind:'related',value:''}
  ]};
  const items=[self,published];
  assert.deepEqual(relatedReferenceIssues(draft,items,'self'),[
    'Khối 3 (Nội dung liên quan): nội dung tham chiếu không còn được xuất bản. Chọn nội dung khác hoặc bỏ khối.',
    'Khối 4 (Nội dung liên quan): không thể trỏ về chính nội dung đang biên tập. Chọn nội dung khác hoặc bỏ khối.',
    'Khối 5 (Nội dung liên quan): không thể trỏ về chính nội dung đang biên tập. Chọn nội dung khác hoặc bỏ khối.'
  ]);
  assert.deepEqual(validDocument(draft,false),[]);
  assert.deepEqual(relatedReferenceIssues(draft,[],'self',false),[1,2,3,4,5].map(i=>'Khối '+i+' (Nội dung liên quan): chưa xác nhận được nội dung công khai. Đọc lại trạng thái công khai.'));
  draft.blocks[2].value='other';
  draft.blocks[3].value='other-live';
  draft.blocks[4].value='other';
  assert.deepEqual(relatedReferenceIssues(draft,items,'self'),[]);
});

test('schedule field preflight distinguishes invalid, nonfuture, reversed and ineligible times while preserving valid actions',()=>{
 const instant=Date.parse(now),past='2026-01-31T23:59:59Z';
 const clear={publish:'',unpublish:''};
 assert.deepEqual(scheduleFieldErrors('','', 'draft',instant),clear);
 assert.deepEqual(scheduleFieldErrors(later,'','draft',instant),clear);
 assert.deepEqual(scheduleFieldErrors(later,after,'draft',instant),clear);
 assert.deepEqual(scheduleFieldErrors('',later,'published',instant),clear);
 assert.deepEqual(scheduleFieldErrors('bad','invalid','draft',instant),{
  publish:'Chọn thời điểm xuất bản hợp lệ.',unpublish:'Chọn thời điểm gỡ hợp lệ.'
 });
 assert.deepEqual(scheduleFieldErrors(now,past,'published',instant),{
  publish:'Thời điểm xuất bản phải nằm trong tương lai.',unpublish:'Thời điểm gỡ phải nằm trong tương lai.'
 });
 assert.deepEqual(scheduleFieldErrors(after,later,'draft',instant),{publish:'',unpublish:'Thời điểm gỡ phải sau thời điểm xuất bản.'});
 assert.deepEqual(scheduleFieldErrors(later,later,'published',instant),{publish:'',unpublish:'Thời điểm gỡ phải sau thời điểm xuất bản.'});
 assert.deepEqual(scheduleFieldErrors('',later,'draft',instant),{publish:'',unpublish:'Nội dung chưa xuất bản. Chọn thời điểm xuất bản hoặc bỏ giờ gỡ.'});
 assert.deepEqual(scheduleFieldErrors('',later,'unpublished',instant),{publish:'',unpublish:'Nội dung chưa xuất bản. Chọn thời điểm xuất bản hoặc bỏ giờ gỡ.'});
});

test('publication confirmation is pinned to the saved record revision and rechecks action-specific guards',()=>{
 const current={id:'one',revision:2,status:'draft',locked:false,readinessIssues:0};
 const intent={id:'one',revision:2,op:'publish'};
 assert.equal(canConfirmPublicationAction(intent,current),true);
 assert.equal(canConfirmPublicationAction(intent,{...current,id:'other'}),false);
 assert.equal(canConfirmPublicationAction(intent,{...current,revision:3}),false);
 assert.equal(canConfirmPublicationAction(intent,{...current,locked:true}),false);
 assert.equal(canConfirmPublicationAction(intent,{...current,readinessIssues:1}),false);
 assert.equal(canConfirmPublicationAction(intent,{...current,status:'archived'}),false);
 assert.equal(canConfirmPublicationAction(intent,{...current,status:undefined}),false);
 assert.equal(canConfirmPublicationAction(intent,{...current,status:'published'}),true);
 assert.equal(canConfirmPublicationAction({...intent,op:'unpublish'},current),false);
 assert.equal(canConfirmPublicationAction({...intent,op:'unpublish'},{...current,status:'published',readinessIssues:1}),true);
 assert.equal(canConfirmPublicationAction({...intent,op:'archive'},{...current,status:'unpublished',readinessIssues:1}),true);
 assert.equal(canConfirmPublicationAction({...intent,op:'archive'},{...current,status:'archived'}),false);
});

test('draft save recovery checks submitted identity and document, not a later edited slug',()=>{
 const submitted={...d,slug:'submitted-slug',title:'Nội dung đã gửi'};
 const create={path:'/admin/content/new',id:'new',revision:0,creating:true,document:submitted};
 const matching=projectDoc(submitted,'created',now);
 const laterEdit=projectDoc({...submitted,slug:'other-slug'},'other',now);
 assert.deepEqual(classifyDraftSaveReadback(create,[laterEdit]),{kind:'missing'});
 assert.deepEqual(classifyDraftSaveReadback(create,[laterEdit,matching]),{kind:'matched',row:matching});
 const conflict=projectDoc({...submitted,title:'Khác'},'conflict',now);
 assert.deepEqual(classifyDraftSaveReadback(create,[conflict]),{kind:'conflict',row:conflict});
 const edit={...create,creating:false,id:'created',revision:1};
 const old=projectDoc({...submitted,title:'Bản cũ'},'created',now);
 assert.deepEqual(classifyDraftSaveReadback(edit,[old]),{kind:'unchanged',row:old});
 assert.deepEqual(classifyDraftSaveReadback(edit,[{...matching,revision:2}]),{kind:'matched',row:{...matching,revision:2}});
 assert.deepEqual(classifyDraftSaveReadback(edit,[{...old,revision:2}]),{kind:'conflict',row:{...old,revision:2}});
 assert.deepEqual(classifyDraftSaveReadback(edit,[]),{kind:'missing'});
 assert.equal(canSaveDraft(false,false,false,false,false),true);
 assert.equal(canSaveDraft(false,true,false,false,false),false);
 assert.equal(canSaveDraft(false,false,false,false,true),false);
 assert.equal(canSaveDraft(true,false,false,false,false),false);
 assert.equal(canSaveDraft(false,false,true,false,false),false);
 assert.equal(canSaveDraft(false,false,false,true,false),false);
});

test('schedule publish consumes the same current saved readiness while unpublish-only remains independent',()=>{
 const incomplete={...d,blocks:[{kind:'media',value:'/assets/chair.png',alt:''},{kind:'related',value:'withdrawn'}]};
 const issues=[...validDocument(incomplete,true),...relatedReferenceIssues(incomplete,[],'one')];
 assert.equal(issues.length,2);
 assert.deepEqual(schedulePublicationBlockers(later,issues),issues);
 assert.deepEqual(schedulePublicationBlockers('',issues),[]);
 assert.deepEqual(schedulePublicationBlockers(null,issues),[]);
 const ready={...incomplete,blocks:[{kind:'media',value:'/assets/chair.png',alt:'Ghế gỗ'}]};
 const readyIssues=[...validDocument(ready,true),...relatedReferenceIssues(ready,[],'one')];
 assert.deepEqual(readyIssues,[]);
 assert.deepEqual(schedulePublicationBlockers(later,readyIssues),[]);
});

test('media upload acknowledgement belongs to exact editor generation and original media block',()=>{
 const block={kind:'media',value:'/assets/a.png',alt:'Ảnh A'};
 const paragraph={kind:'paragraph',value:'Mở đầu'};
 const blocks=[paragraph,block];
 const target={path:'/admin/content/one',documentId:'one',epoch:3,index:1,block};
 assert.equal(mediaUploadTargetMatches(target,target.path,'one',3,blocks),true);
 assert.equal(mediaUploadTargetMatches(target,'/admin/content/two','one',3,blocks),false);
 assert.equal(mediaUploadTargetMatches(target,target.path,'two',3,blocks),false);
 assert.equal(mediaUploadTargetMatches(target,target.path,'one',4,blocks),false);
 assert.equal(mediaUploadTargetMatches(target,target.path,'one',3,[paragraph,{...block}]),false);
 assert.equal(mediaUploadTargetMatches(target,target.path,'one',3,[paragraph]),false);
 assert.equal(mediaUploadTargetMatches(target,target.path,'one',3,[block,paragraph]),false);
 block.kind='paragraph';
 assert.equal(mediaUploadTargetMatches(target,target.path,'one',3,blocks),false);
});

test('draft and schedule changes cannot reorder published content until a public action succeeds',()=>{
 const future='2026-02-04T00:00:00Z';
 const a=mutate(projectDoc({...d,slug:'a'},'a',now),'publish',later,[]);
 const original=mutate(projectDoc({...d,slug:'b'},'b',now),'publish',now,[]);
 const b=saveDraft(original,{...d,slug:'b',title:'Bản nháp'},after);
 const ids=rows=>publicItems(rows).map(r=>r.id);
 assert.equal(b.updated_at,after);
 assert.equal(b.live_order_at,now);
 assert.deepEqual(ids([b,a]),['a','b']);
 assert.equal(publicItems([b,a])[1].title,d.title);
 const queued=schedule(b,future,null,after,[]);
 assert.equal(queued.live_order_at,now);
 assert.deepEqual(ids([queued,a]),['a','b']);
 const cancelled=schedule(queued,null,null,after,[]);
 assert.equal(cancelled.live_order_at,now);
 assert.deepEqual(ids([cancelled,a]),['a','b']);
 const [live]=applySchedules([queued],future,[]);
 assert.equal(live.live_order_at,future);
 assert.equal(publicItems([live])[0].title,'Bản nháp');
 assert.deepEqual(ids([a,live]),['b','a']);
 const featuredA=setFeaturedRank(a,0,after);
 assert.deepEqual(ids([live,featuredA]),['a','b']);
 const featuredB=setFeaturedRank(b,0,future);
 assert.deepEqual(ids([featuredA,featuredB]),['b','a']);
 const retired=mutate(featuredB,'unpublish',future,[]);
 assert.equal(retired.live_order_at,null);
 assert.deepEqual(ids([retired,featuredA]),['a']);
});

test('legacy local published order is captured once and timestamp ties keep stable identity',()=>{
 const current=mutate(row(),'publish',now,[]);
 const {live_order_at,...legacy}=current;
 const restored=restorePublicOrder(legacy);
 assert.equal(restored.live_order_at,now);
 assert.equal(restorePublicOrder(restored),restored);
 assert.equal(saveDraft(restored,{...d,title:'Chỉnh sửa'},after).live_order_at,now);
 const ordered=[{id:'b',featured_rank:1,live_order_at:'2026-02-01T00:00:00.123456Z'},
  {id:'a',featured_rank:1,live_order_at:'2026-02-01T00:00:00.123457Z'},
  {id:'c',featured_rank:1,live_order_at:'2026-02-01T00:00:00.123457Z'}].sort(comparePublicOrder);
 assert.deepEqual(ordered.map(r=>r.id),['a','c','b']);
});
