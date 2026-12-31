import test from 'node:test';
import assert from 'node:assert/strict';
import {blank,validDocument,documentOf,classifyDraftSaveReadback,projectDoc,resolveCategory} from '../src/features/content/domain.ts';
import {formatScheduledTime} from '../src/features/content/schedule-time.ts';

// CNT-ADM-EDT-002/006, CNT-BLK-004, CNT-A11Y-001.
// Figma editor 864:6118/6119, validation state 864:6125. Actual pure
// validation only; DOM text inputs and rendered reference remain untested.
const draft={...blank(),slug:'synthetic-editor',title:'Bài viết',summary:'Giới thiệu',blocks:[{kind:'paragraph',value:'Nội dung'}]};
test('editor accepts the backend character limit for astral title, intro and body without counting surrogate halves',()=>{
 const exact={...draft,title:'😀'.repeat(180),summary:'😀'.repeat(500),blocks:[{kind:'paragraph',value:'😀'.repeat(5000)}]};
 assert.deepEqual(validDocument(exact,true),[]);
 assert.match(validDocument({...exact,title:exact.title+'a'},false)[0],/180 ký tự/);
 assert.match(validDocument({...exact,summary:exact.summary+'a'},false)[0],/500 ký tự/);
 const tooLong={...exact,blocks:[{...exact.blocks[0],value:exact.blocks[0].value+'x'}]};
 assert.deepEqual(validDocument(tooLong,false),['Khối 1: nội dung tối đa 5000 ký tự. Rút ngắn nội dung.']);
 assert.deepEqual(validDocument({...draft,summary:''},false),[]);
 assert.match(validDocument({...draft,summary:''},true)[0],/giới thiệu/);
});
test('media alt length has numbered field feedback even on private save, while missing alt remains a publish-only blocker',()=>{
 const first={kind:'media',value:'/assets/content/photo.webp',alt:'😀'.repeat(500)};
 const second={kind:'media',value:'/assets/content/other.webp',alt:'Ảnh'};
 const exact={...draft,blocks:[first,second]};
 assert.deepEqual(validDocument(exact,true),[]);
 const tooLong={...exact,blocks:[first,{...second,alt:'😀'.repeat(501)}]};
 const expected='Khối 2 (Hình ảnh): mô tả thay thế tối đa 500 ký tự. Rút ngắn mô tả.';
 assert.deepEqual(validDocument(tooLong,false),[expected]);
 assert.deepEqual(validDocument(tooLong,true),[expected]);
 const missing={...exact,blocks:[{...first,alt:''},second]};
 assert.deepEqual(validDocument(missing,false),[]);
 assert.match(validDocument(missing,true)[0],/Khối 1 .*mô tả thay thế/);
});

test('live-shape null alt is valid on nonmedia and private draft, but cannot publish informative media',()=>{
 const paragraph={...draft,blocks:[{kind:'paragraph',value:'Text',alt:null}]};
 assert.deepEqual(validDocument(paragraph,false),[]);assert.deepEqual(validDocument(paragraph,true),[]);
 const media={...draft,blocks:[{kind:'media',value:'/assets/content/photo.webp',alt:null}]};
 assert.deepEqual(validDocument(media,false),[]);
 assert.deepEqual(validDocument(media,true),['Khối 1 (Hình ảnh): nhập mô tả thay thế cho ảnh.']);
});

// CNT-ADM-EDT-003/004/006, draft-save failure 882:8452/8468 and
// published + draft changes 864:6124. Readback is classification, not a
// claim that a network request committed.
test('uncertain save readback compares the frozen block order, alt and SEO, not later editor changes',()=>{
 const working={...draft,seo_title:'SEO ban đầu',seo_description:'Mô tả',tags:['Phòng khách'],blocks:[{kind:'heading',value:'Mở đầu'},{kind:'media',value:'/assets/content/photo.webp',alt:'Ảnh ban đầu'}]};
 const submitted=documentOf(working);
 const intent={path:'/admin/content/own',id:'own',revision:7,creating:false,document:submitted};
 working.blocks[1].alt='Đã sửa tiếp';working.tags.push('Phòng ngủ');working.seo_title='SEO khác';working.blocks.reverse();
 assert.equal(submitted.blocks[0].kind,'heading');
 assert.equal(submitted.blocks[1].alt,'Ảnh ban đầu');
 assert.deepEqual(submitted.tags,['Phòng khách']);
 const observed={...projectDoc(submitted,'own','2026-02-01T00:00:00Z'),revision:8};
 assert.equal(classifyDraftSaveReadback(intent,[observed]).kind,'matched');
 assert.equal(classifyDraftSaveReadback(intent,[{...observed,blocks:[...observed.blocks].reverse()}]).kind,'conflict');
 assert.equal(classifyDraftSaveReadback(intent,[{...observed,blocks:[observed.blocks[0],{...observed.blocks[1],alt:'Khác'}]}]).kind,'conflict');
 assert.equal(classifyDraftSaveReadback(intent,[{...observed,seo_title:'Khác'}]).kind,'conflict');
 assert.equal(classifyDraftSaveReadback(intent,[{...observed,revision:6}]).kind,'conflict');
 assert.equal(classifyDraftSaveReadback(intent,[{...observed,revision:7}]).kind,'unchanged');
 assert.equal(classifyDraftSaveReadback(intent,[{...observed,id:'other'}]).kind,'missing');
});
test('canonical category resolution prioritizes stable keys over a colliding display label',()=>{
 const categories=[{key:'bench',label:'Ghế băng'},{key:'other',label:'bench'}];
 assert.equal(resolveCategory('bench',categories),categories[0]);
 assert.equal(resolveCategory('Ghế băng',categories),categories[0]);
 assert.equal(resolveCategory('other',categories),categories[1]);
 assert.equal(resolveCategory('missing',categories),undefined);
});

// CNT-PUB-004/006: schedule pending 864:6718. Two different instants
// can share a fallback-DST wall time, but their displayed offsets must differ.
test('stored timezone presentation distinguishes repeated local wall time at daylight-saving fallback',()=>{
 const first=formatScheduledTime('2026-11-01T08:30:00Z','America/Los_Angeles');
 const second=formatScheduledTime('2026-11-01T09:30:00Z','America/Los_Angeles');
 assert.match(first,/^01\/11\/2026 01:30 .*GMT-0?7(?::00)?.*America\/Los_Angeles$/);
 assert.match(second,/^01\/11\/2026 01:30 .*GMT-0?8(?::00)?.*America\/Los_Angeles$/);
 assert.notEqual(first,second);
});
