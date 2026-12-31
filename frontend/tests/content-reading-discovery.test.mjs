import test from 'node:test';
import assert from 'node:assert/strict';
import {readingHero,readingGroups,readingProductReferences,readingRelatedReferences,readingCategoryDestination} from '../src/features/content/reading-presentation.ts';
import {firstEditorialImage,discoveryGroups,teaserForTag} from '../src/features/content/discovery-presentation.ts';
import {blank,documentOf,classifyDraftSaveReadback,projectDoc} from '../src/features/content/domain.ts';

const block=(kind,value,alt)=>alt===undefined?{kind,value}:{kind,value,alt};
const photo=(name,alt='Ảnh')=>block('media','/assets/content/'+name+'.webp',alt);

// CNT-PUB-ART-001/002, CNT-MED-001: Article 864:3904/3929, preview
// 864:6713/6714. Actual pure presentation, not browser/visual evidence.
test('reading hero consumes only an authored leading image and preceding paragraphs without changing story order',()=>{
 const intro=block('paragraph','Intro'),second=block('paragraph','Second'),image=photo('hero','Hero alt'),after=block('heading','Body'),later=photo('later');
 const blocks=[intro,second,image,after,later];
 const hero=readingHero(blocks);
 assert.deepEqual(hero.image,{value:image.value,alt:'Hero alt'});
 assert.deepEqual(hero.paragraphs,[intro,second]);
 assert.deepEqual(hero.rest,[after,later]);
 assert.equal(hero.paragraphs[0],intro);assert.equal(hero.rest[1],later);
 assert.deepEqual(blocks,[intro,second,image,after,later]);
 const nonleading=[after,image];
 assert.deepEqual(readingHero(nonleading),{image:undefined,paragraphs:[],rest:nonleading});
});
test('private preview can inspect a valid image with missing alt but public hero cannot fabricate a description',()=>{
 const leading=block('paragraph','Intro'),incomplete=photo('draft',null),after=block('paragraph','After');
 const source=[leading,incomplete,after];
 assert.deepEqual(readingHero(source),{image:undefined,paragraphs:[],rest:source});
 const preview=readingHero(source,true);
 assert.deepEqual(preview.image,{value:incomplete.value,alt:'Ảnh bản nháp chưa có mô tả thay thế'});
 assert.deepEqual(preview.paragraphs,[leading]);assert.deepEqual(preview.rest,[after]);
 const invalid=[block('media','https://example.invalid/photo.webp','Alt'),after];
 assert.deepEqual(readingHero(invalid,true),{image:undefined,paragraphs:[],rest:invalid});
});

// CNT-BLK-003, CNT-PUB-LND-001/002, Article product refs 864:3949/3986,
// Landing 864:4098/4144. Ensure every authored block stays in sequence.
test('mixed editorial groups keep actual contiguous prose/media, commerce actions and related order',()=>{
 const heading=block('heading','Heading'),text=block('paragraph','Text'),image=photo('one'),image2=photo('two'),otherHeading=block('heading','Other'),callout=block('callout','Note');
 const product=block('product','p-one'),set=block('products','p-two,p-three'),category=block('category','bench'),business=block('business','Consultation');
 const related=block('related','article-one'),related2=block('related','article-two'),ending=block('paragraph','End'),action=block('category','all'),invalid=block('media','/assets/content/no-alt.webp',null);
 const blocks=[heading,text,image,image2,otherHeading,callout,product,set,category,business,related,related2,ending,action,invalid];
 const groups=readingGroups(blocks,'landing');
 assert.deepEqual(groups.map(g=>g.kind),['paired','paired','commerce','related','prose','actions','media']);
 assert.deepEqual(groups[0],{kind:'paired',blocks:[heading,text,image],mediaFirst:false});
 assert.deepEqual(groups[1],{kind:'paired',blocks:[image2,otherHeading,callout],mediaFirst:true});
 assert.deepEqual(groups[2],{kind:'commerce',blocks:[product,set],actions:[category,business]});
 assert.deepEqual(groups[3],{kind:'related',blocks:[related,related2]});
 const flattened=groups.flatMap(g=>g.kind==='media'?[g.block]:g.kind==='commerce'?[...g.blocks,...g.actions]:g.kind==='steps'?g.steps.flatMap(s=>[s.heading,...s.body]):g.blocks);
 assert.equal(flattened.length,blocks.length);
 flattened.forEach((b,i)=>assert.equal(b,blocks[i]));
 assert.equal(groups[6].block,invalid); // public media renderer decides eligibility, not block deletion
});

// CNT-PUB-GDE-001 / CNT-A11Y-002, Guide 864:4047/4073.
test('Guide steps require an actual sequence of headings and preserve authored numbers and subsequent section order',()=>{
 const h1=block('heading','1. Chuẩn bị'),p1=block('paragraph','First'),h2=block('heading','Chọn'),c2=block('callout','Note');
 const separator=block('category','all'),h3=block('heading','Tiếp tục'),p3=block('paragraph','Third'),h4=block('heading','Hoàn tất');
 const groups=readingGroups([h1,p1,h2,c2,separator,h3,p3,h4],'guide');
 assert.deepEqual(groups.map(g=>g.kind),['steps','actions','steps']);
 assert.deepEqual(groups[0].steps,[{heading:h1,body:[p1],number:'1',title:'Chuẩn bị'},{heading:h2,body:[c2],number:'2',title:'Chọn'}]);
 assert.deepEqual(groups[2].steps,[{heading:h3,body:[p3],number:'3',title:'Tiếp tục'},{heading:h4,body:[],number:'4',title:'Hoàn tất'}]);
 assert.deepEqual(readingGroups([h1,p1],'guide'),[{kind:'prose',blocks:[h1,p1]}]);
});

// CNT-CAT-003/004 and CNT-REL-003, degraded product refs 864:4012/4032.
// Only projection inputs are current; no live API or product action tested.
test('current product and related projection retains exact identities and degrades missing references without substitution',()=>{
 const productA={id:'a',price:123000,name:'Current A'},productB={id:'b',price:456000,name:'Current B'};
 const refs=readingProductReferences([block('product',' a '),block('products','missing,b,a')],[productA,productB]);
 assert.deepEqual(refs.map(r=>r.id),['a','missing','b']);
 assert.equal(refs[0].product,productA);assert.equal(refs[1].product,undefined);assert.equal(refs[2].product,productB);
 const entry=(id,slug)=>({...blank(),id,slug,title:slug,featured_rank:null});
 const self=entry('self-id','self'),article=entry('article-id','article'),other=entry('other-id','other');
 const related=readingRelatedReferences([block('related','article-id'),block('related','withdrawn'),block('related','self'),block('related','article'),block('related','other')],[self,article,other],'self');
 assert.deepEqual(related,[article,other]);assert.equal(related[0],article);
});

// CNT-DIS-001/002, CNT-TAX-002/003, Hub/taxonomy 864:3790/3830/3868/3887.
test('discovery groups use stable room/need order, deduplicate and preserve unknown controlled labels',()=>{
 const input=['Phong cách','Làm việc tại nhà','Sắp xếp & lưu trữ','Phòng ngủ','Phòng khách','Phong cách','Không gian nhỏ'];
 assert.deepEqual(discoveryGroups(input),{
  rooms:['Phòng khách','Phòng ngủ','Làm việc tại nhà'],
  needs:['Không gian nhỏ','Sắp xếp & lưu trữ','Làm việc tại nhà','Phong cách']
 });
 assert.deepEqual(discoveryGroups([]),{rooms:[],needs:[]});
});
test('taxonomy teaser prefers an eligible article image, excludes current slug and falls back only to current supplied items',()=>{
 const item=(id,kind,blocks,tags=['Phòng khách'])=>({...blank(),id,slug:id,title:id,kind,blocks,tags,featured_rank:null});
 const guide=item('guide','guide',[photo('guide')]);
 const landing=item('landing','landing',[photo('landing')]);
 const invalid=item('no-alt','article',[photo('missing',null)]);
 const article=item('article','article',[block('media','https://example.invalid/photo.webp','Alt'),photo('valid','Current alt')]);
 assert.deepEqual(firstEditorialImage(article),{value:'/assets/content/valid.webp',alt:'Current alt'});
 assert.equal(firstEditorialImage(invalid),undefined);
 const items=[guide,landing,invalid,article];
 assert.equal(teaserForTag(items,'Phòng khách'),article);
 assert.equal(teaserForTag(items,'Phòng khách','article'),landing);
 assert.equal(teaserForTag([guide,invalid],'Phòng khách'),invalid);
 assert.equal(teaserForTag([guide],'Phòng khách'),guide);
 assert.equal(teaserForTag(items,'Other'),undefined);
});

// CNT-ADM-EDT-003/006: readback 882:8452/8468. Backend serde Option
// maps JSON null and missing alt to None and omits it in canonical output;
// empty authored string remains distinguishable, as does revision.
test('draft readback treats null and omitted alt as the same canonical absent value, never empty text or unchanged revision',()=>{
 const editable={...blank(),slug:'story',title:'Story',summary:'Intro',blocks:[{kind:'paragraph',value:'Body',alt:null}]};
 const submitted=documentOf(editable);
 assert.equal(Object.hasOwn(submitted.blocks[0],'alt'),false);
 assert.equal(editable.blocks[0].alt,null);
 const intent={path:'/admin/content/own',id:'own',revision:7,creating:false,document:submitted};
 const omitted={...projectDoc(submitted,'own','2026-02-01T00:00:00Z'),revision:8};
 const explicitNull={...omitted,blocks:[{...omitted.blocks[0],alt:null}]};
 assert.equal(classifyDraftSaveReadback(intent,[omitted]).kind,'matched');
 assert.equal(classifyDraftSaveReadback(intent,[explicitNull]).kind,'matched');
 assert.equal(classifyDraftSaveReadback(intent,[{...omitted,blocks:[{...omitted.blocks[0],alt:''}]}]).kind,'conflict');
 assert.equal(classifyDraftSaveReadback(intent,[{...explicitNull,revision:7}]).kind,'unchanged');
 assert.equal(classifyDraftSaveReadback(intent,[{...explicitNull,id:'other'}]).kind,'missing');
 const create={...intent,path:'/admin/content/new',id:'new',revision:0,creating:true};
 assert.equal(classifyDraftSaveReadback(create,[explicitNull]).kind,'matched');
 assert.equal(classifyDraftSaveReadback(create,[{...explicitNull,slug:'other'}]).kind,'missing');
});

// CNT-CAT-001/004: the authored Catalog destination stays explicit, even for all products.
test('all-products Content CTA selects all instead of inheriting the bare Catalog bench default',()=>{
 for(const categories of [[],[{key:'bench',label:'Ghế băng'},{key:'sofa',label:'Ghế sofa'}]]){
  const destination=readingCategoryDestination('all',categories);
  assert.deepEqual(destination,{label:'Khám phá danh mục sản phẩm',href:'#/catalog?category=all',business:false});
  const url=new URL(destination.href.slice(1),'https://grip.invalid');
  assert.equal(url.pathname,'/catalog');
  assert.equal(url.searchParams.get('category'),'all');
 }
});
test('Content category CTA keeps canonical key/label references and omits unknown categories',()=>{
 const categories=[{key:'bench',label:'Ghế băng'},{key:'sofa',label:'Ghế sofa'},{key:'Ghế đọc & thư giãn',label:'Ghế đọc & thư giãn'}];
 for(const [value,key,label] of [['bench','bench','ghế băng'],['Ghế băng','bench','ghế băng'],['sofa','sofa','ghế sofa'],['Ghế sofa','sofa','ghế sofa'],['Ghế đọc & thư giãn','Ghế đọc & thư giãn','Ghế đọc & thư giãn']]){
  const destination=readingCategoryDestination(value,categories);
  assert.deepEqual(destination,{label:'Khám phá '+label,href:'#/catalog?category='+encodeURIComponent(key),business:false});
  assert.equal(new URL(destination.href.slice(1),'https://grip.invalid').searchParams.get('category'),key);
 }
 for(const value of ['','withdrawn','Sofa','Ghế băng '])assert.equal(readingCategoryDestination(value,categories),undefined);
 assert.equal(readingCategoryDestination('bench',[]),undefined);
});
