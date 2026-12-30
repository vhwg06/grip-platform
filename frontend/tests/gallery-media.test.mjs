import test from 'node:test';
import assert from 'node:assert/strict';
import {catalogGalleryProjection,galleryMediaState,galleryThumbnailLabel} from '../src/features/storefront/gallery-media.ts';
const gallery=[{id:'front',path:'/same',alt:'Mặt trước'},{id:'side',path:'/same',alt:'Góc nghiêng'},{id:'detail',path:'/detail',alt:' '}];

test('active gallery thumbnail is an exact media identity, not just a duplicate URL',()=>{
 assert.deepEqual(galleryMediaState('Ghế',gallery,'side','/same'),{path:'/same',activeId:'side',alt:'Góc nghiêng'});
 assert.deepEqual(galleryMediaState('Ghế',gallery,'','/same'),{path:'/same',activeId:'front',alt:'Mặt trước'});
 assert.deepEqual(galleryMediaState('Ghế',gallery,'missing','/variant'),{path:'/variant',activeId:undefined,alt:'Ghế'});
 assert.deepEqual(galleryMediaState('Ghế',gallery,'detail','/same'),{path:'/detail',activeId:'detail',alt:'Ghế · Ảnh 3'});
});
test('thumbnail controls retain distinct accessible names without fabricated image descriptions',()=>{
 assert.equal(galleryThumbnailLabel('Ghế',gallery[0],0),'Xem ảnh 1: Mặt trước');
 assert.equal(galleryThumbnailLabel('Ghế',gallery[2],2),'Xem ảnh 3: Ghế');
 assert.notEqual(galleryThumbnailLabel('Ghế',gallery[0],0),galleryThumbnailLabel('Ghế',gallery[0],1));
});

test('Variant primary selects its own ordered assignments and exact primary identity',()=>{
 const model=[{id:'model-primary',path:'/model',alt:'Mẫu',primary_image:true},{id:'model-side',path:'/model-side',alt:'Góc',primary_image:false}];
 const own=[{id:'side',path:'/shared',alt:'Chi tiết',primary_image:false},{id:'primary',path:'/shared',alt:'Chính',primary_image:true},{id:'back',path:'/back',alt:'Sau',primary_image:false}];
 const projection=catalogGalleryProjection(model,'/model',{image:'/shared',gallery:own});
 assert.deepEqual(projection.items.map(g=>g.id),['side','primary','back']);
 assert.equal(projection.source,'variant');
 assert.deepEqual(galleryMediaState('Ghế',projection.items,'',projection.fallbackPath,projection.primaryId),{path:'/shared',activeId:'primary',alt:'Chính'});
 assert.equal(galleryMediaState('Ghế',projection.items,'side',projection.fallbackPath,projection.primaryId).activeId,'side');
 assert.deepEqual(galleryMediaState('Ghế',projection.items,'back',projection.fallbackPath,projection.primaryId),{path:'/back',activeId:'back',alt:'Sau'});
 assert.deepEqual(model.map(g=>g.id),['model-primary','model-side']);
});
test('Variant without a primary inherits the ProductModel gallery and unsafe paths never become gallery sources',()=>{
 const model=[{id:'m-side',path:'/model',alt:'Phụ',primary_image:false},{id:'m-primary',path:'/model',alt:'Chính model',primary_image:true}];
 for(const gallery of [null,[],[{id:'v-side',path:'/v-side',alt:'Phụ',primary_image:false}],[{id:'v-primary',path:'//outside.invalid/x',alt:'Sai',primary_image:true}]]){
  const projection=catalogGalleryProjection(model,'/model',{image:'/unexpected',gallery});
  assert.deepEqual(projection.items,model);
  assert.equal(projection.source,'model');
  assert.deepEqual(galleryMediaState('Ghế',projection.items,'old-variant',projection.fallbackPath,projection.primaryId),{path:'/model',activeId:'m-primary',alt:'Chính model'});
 }
 const legacy=catalogGalleryProjection(model,'/model',{image:'/old-image'});
 assert.equal(legacy.fallbackPath,'/old-image');
 assert.deepEqual(legacy.items,model);
 assert.equal(catalogGalleryProjection(model,'/model',{image:'https://outside.invalid/x'}).fallbackPath,'/model');
 const filtered=catalogGalleryProjection(model,'/model',{gallery:[{id:'ok',path:'/variant',alt:'Chính',primary_image:true},{id:'invalid',path:'/assets/../unsafe',alt:'Sai',primary_image:false}]});
 assert.deepEqual(filtered.items.map(g=>g.id),['ok']);
});
