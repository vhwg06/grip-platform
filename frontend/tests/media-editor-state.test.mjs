import test from 'node:test';
import assert from 'node:assert/strict';
import {mediaScopeCurrent,mediaSnapshotRevision,readMediaSnapshot,productGalleryAcknowledged,variantGalleryAcknowledged,moveMediaItem,toggleVariantAssignment,setMediaPrimary} from '../src/features/admin/mediaEditorState.ts';

// MODEL005, VARIANT012, BULK005; Figma product/variant editing
// 743:1257/744:1386, 744:1618/801:476. Pure editor helpers, not UI/API.
const media=[
 {id:'front',path:'/assets/same.png',alt:'Front',primary_image:true},
 {id:'detail',path:'/assets/same.png',alt:'Detail',primary_image:false}
];
const images=[{media_id:'detail',primary_image:true},{media_id:'front',primary_image:false}];
const gallery={revision:7,media};
const variant={revision:7,images};

test('product and variant gallery reads must share the same valid media revision',async()=>{
 const snapshot=await readMediaSnapshot(async()=>gallery,async()=>variant,()=>true);
 assert.equal(snapshot.gallery,gallery);assert.equal(snapshot.variant,variant);
 assert.equal(mediaSnapshotRevision(0,null,false),0);
 assert.equal(mediaSnapshotRevision(0,0,true),0);
 for(const invalid of [undefined,null,-1,1.5,'7',8]){
  assert.throws(()=>mediaSnapshotRevision(7,invalid,true),/đã thay đổi hoặc chưa tải đầy đủ/);
 }
 for(const invalid of [undefined,null,-1,1.5,'7']){
  assert.throws(()=>mediaSnapshotRevision(invalid,null,false));
 }
 await assert.rejects(()=>readMediaSnapshot(async()=>gallery,async()=>({...variant,revision:8}),()=>true),/đã thay đổi/);
 await assert.rejects(()=>readMediaSnapshot(async()=>gallery,async()=>({revision:7}),()=>true),/Chưa đọc được/);
 const productOnly=await readMediaSnapshot(async()=>({revision:0,media:[]}),null,()=>true);
 assert.deepEqual(productOnly,{gallery:{revision:0,media:[]},variant:null});
});
test('failed first or second gallery read cannot yield a partially complete editor snapshot',async()=>{
 let secondCalled=0;
 await assert.rejects(()=>readMediaSnapshot(async()=>{throw Error('gallery read failed')},async()=>{secondCalled++;return variant},()=>true),/gallery read failed/);
 assert.equal(secondCalled,0);
 await assert.rejects(()=>readMediaSnapshot(async()=>gallery,async()=>{secondCalled++;throw Error('variant read failed')},()=>true),/variant read failed/);
 assert.equal(secondCalled,1);
});
test('a latched scope prevents A to B to A or unmount from accepting stale media reads',async()=>{
 const captured={productId:'A',variantId:'v1',generation:3};
 assert.equal(mediaScopeCurrent(captured,'A','v1',3,true),true);
 assert.equal(mediaScopeCurrent(captured,'A','v2',3,true),false);
 assert.equal(mediaScopeCurrent(captured,'B','v1',4,true),false);
 assert.equal(mediaScopeCurrent(captured,'A','v1',5,true),false);
 assert.equal(mediaScopeCurrent(captured,'A','v1',3,false),false);
 let ignored=0;
 assert.equal(await readMediaSnapshot(async()=>{ignored++;return gallery},null,()=>false),null);assert.equal(ignored,0);
 let generation=3,secondCalled=0;
 let finishFirst;const first=new Promise(resolve=>finishFirst=resolve);
 const old=readMediaSnapshot(()=>first,async()=>{secondCalled++;return variant},()=>mediaScopeCurrent(captured,'A','v1',generation,true));
 generation=5;finishFirst(gallery);
 assert.equal(await old,null);assert.equal(secondCalled,0);
 let current=true,startSecond,finishSecond;
 const started=new Promise(resolve=>startSecond=resolve);
 const second=new Promise(resolve=>finishSecond=resolve);
 const pending=readMediaSnapshot(async()=>gallery,()=>{startSecond();return second},()=>current);
 await started;current=false;finishSecond(variant);
 assert.equal(await pending,null);
});
test('only the next revision and exact acknowledged media order and fields can report a successful save',()=>{
 assert.equal(productGalleryAcknowledged(7,media,{revision:8,media}),true);
 assert.equal(variantGalleryAcknowledged(7,images,{revision:8,images}),true);
 assert.equal(variantGalleryAcknowledged(0,[],{revision:1,images:[]}),true);
 for(const bad of [undefined,null,{media},{revision:7,media},{revision:9,media},{revision:8,media:[...media].reverse()},{revision:8,media:[media[0],{...media[1],alt:'Wrong'}]}]){
  assert.equal(productGalleryAcknowledged(7,media,bad),false);
 }
 for(const bad of [{revision:null,images},{revision:8,images:[...images].reverse()},{revision:8,images:[{...images[0],primary_image:false},images[1]]},{revision:8,images:[]}]){
  assert.equal(variantGalleryAcknowledged(7,images,bad),false);
 }
});
test('gallery reorder and primary selection preserve the exact stable media IDs even when the image URL is duplicated',()=>{
 const reordered=moveMediaItem(media,1,-1);
 assert.deepEqual(reordered.map(m=>m.id),['detail','front']);
 assert.equal(reordered[1].primary_image,true);
 assert.deepEqual(media.map(m=>m.id),['front','detail']);
 const primary=setMediaPrimary(reordered,'detail',m=>m.id);
 assert.deepEqual(primary.map(m=>[m.id,m.primary_image]),[['detail',true],['front',false]]);
 assert.equal(setMediaPrimary(primary,'missing',m=>m.id),primary);
 assert.equal(moveMediaItem(primary,0,-1),primary);
 assert.equal(moveMediaItem(primary,99,-1),primary);
});
test('variant assignment toggle is idempotent and removal of primary leaves explicit shared-image fallback',()=>{
 assert.equal(toggleVariantAssignment(images,'detail',true),images);
 const remaining=toggleVariantAssignment(images,'detail',false);
 assert.deepEqual(remaining,[{media_id:'front',primary_image:false}]);
 const added=toggleVariantAssignment(remaining,'another',true);
 assert.deepEqual(added,[{media_id:'front',primary_image:false},{media_id:'another',primary_image:false}]);
 const selected=setMediaPrimary(added,'another',i=>i.media_id);
 assert.deepEqual(selected,[{media_id:'front',primary_image:false},{media_id:'another',primary_image:true}]);
 assert.deepEqual(toggleVariantAssignment(selected,'another',false),remaining);
 assert.deepEqual(images,[{media_id:'detail',primary_image:true},{media_id:'front',primary_image:false}]);
});
