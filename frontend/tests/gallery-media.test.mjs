import test from 'node:test';
import assert from 'node:assert/strict';
import {galleryMediaState,galleryThumbnailLabel} from '../src/features/storefront/gallery-media.ts';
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
