import assert from 'node:assert/strict';
import test from 'node:test';
import {readingCatalogDemand,requiresCategoryProjection,readingCatalogVisitKey,currentReadingProjection} from '../src/features/content/reading-catalog-state.ts';
const block=(kind,value)=>({kind,value});

test('public hub and editorial-only or independent business/all-products CTA need no Catalog projection',()=>{
 for(const blocks of [[],[block('heading','Story'),block('paragraph','Text'),block('related','article'),block('media','/assets/photo.webp')],[block('category','all'),block('business','Contact')],[block('product',' '),block('category','')]])assert.deepEqual(readingCatalogDemand(blocks),{productIds:[],categories:false});
});
test('authored exact product IDs and specific categories have independent demands',()=>{
 assert.deepEqual(readingCatalogDemand([block('product','one'),block('products','two, one, three'),block('related','other')]),{productIds:['one','two','three'],categories:false});
 assert.deepEqual(readingCatalogDemand([block('category','bench')]),{productIds:[],categories:true});
 assert.deepEqual(readingCatalogDemand([block('category','all'),block('product','one'),block('category','Ghế sofa')]),{productIds:['one'],categories:true});
 assert.equal(requiresCategoryProjection(block('category','all')),false);
 assert.equal(requiresCategoryProjection(block('category','bench')),true);
 assert.equal(requiresCategoryProjection(block('business','Contact')),false);
});
test('no requested projection is ready-empty; requested projection is not authoritative until exact current visit succeeds',()=>{
 const rows=[{id:'one'}],snapshot={key:'visit-a/0',status:'ready',rows};
 assert.deepEqual(currentReadingProjection('',snapshot),{status:'ready',rows:[]});
 assert.deepEqual(currentReadingProjection('visit-b/0',snapshot),{status:'pending',rows:[]});
 assert.deepEqual(currentReadingProjection('visit-a/1',snapshot),{status:'pending',rows:[]});
 assert.deepEqual(currentReadingProjection('visit-a/0',undefined),{status:'pending',rows:[]});
 assert.deepEqual(currentReadingProjection('visit-a/0',{...snapshot,status:'pending'}),{status:'pending',rows:[]});
 assert.deepEqual(currentReadingProjection('visit-a/0',{...snapshot,status:'failed'}),{status:'failed',rows:[]});
 assert.deepEqual(currentReadingProjection('visit-a/0',snapshot),{status:'ready',rows});
 assert.deepEqual(currentReadingProjection('visit-a/0',{...snapshot,rows:[]}),{status:'ready',rows:[]});
});

test('revisiting the same route and document cannot reuse a previous editorial visit projection',()=>{
 const oldVisit=readingCatalogVisitKey('/content/story','story',1,'story-id');
 const nextVisit=readingCatalogVisitKey('/content/story','story',3,'story-id');
 assert.notEqual(oldVisit,nextVisit);
 assert.notEqual(oldVisit,readingCatalogVisitKey('/content/other','story',1,'story-id'));
 assert.notEqual(oldVisit,readingCatalogVisitKey('/content/story','story',1,'different-id'));
 assert.deepEqual(currentReadingProjection(nextVisit,{key:oldVisit,status:'ready',rows:[{id:'old'}]}),{status:'pending',rows:[]});
});
