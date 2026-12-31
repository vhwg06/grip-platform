import test from 'node:test';
import assert from 'node:assert/strict';
import {currentSingleVariant,directAddProjectionChanged,canRetryPendingAdd,createCardProjectionInvalidation,purchaseProjectionStatus,addIntentKey,pendingIntentMatches,localCartPreviewAllowed,publicContentReadingRoute,localCartPreviewForOwner,contentCartPreviewMatches,detachedSuccessAllowed} from '../src/features/storefront/purchase-confirmation.ts';

const pack={reference_id:'pack-a',name:'Bộ 4',selling_unit:'bộ',base_unit:'chiếc',quantity:4};
const variant={id:'v1',sku:'SKU-1',label:'Đỏ · 200 mm · Bộ 4',finish:'Đỏ',size:'200 mm',pack:'Bộ 4',price_vnd:120000,pack_details:pack};
const product={id:'model',defaultVariantId:'v1',variants:[variant]};
const identity={productId:'model',variantId:'v1',price:120000};
const expected={variantId:'v1',price:120000,pack:'Bộ 4',packDetails:pack,snapshot:variant};

test('direct Add requires the exact current single ready configuration, not an arbitrary default',()=>{
 assert.equal(currentSingleVariant(product,identity),variant);
 for(const model of [undefined,{...product,id:'other'},{...product,defaultVariantId:'other'},{...product,variants:[]},{...product,variants:[variant,{...variant,id:'v2'}]},{...product,variants:[{...variant,price_vnd:100000}]}]){
  assert.equal(currentSingleVariant(model,identity),undefined);
 }
 assert.equal(currentSingleVariant(product,{...identity,variantId:'other'}),undefined);
});

test('resolver confirmation separates unavailable identity from changed exact selling snapshot',()=>{
 assert.equal(purchaseProjectionStatus(variant,expected),'current');
 assert.equal(purchaseProjectionStatus(null,expected),'unavailable');
 assert.equal(purchaseProjectionStatus({...variant,id:'other'},expected),'unavailable');
 for(const change of [{price_vnd:100000},{pack:'Bộ 6'},{sku:'SKU-2'},{label:'Khác'},{finish:'Xanh'},{size:'300 mm'}]){
  assert.equal(purchaseProjectionStatus({...variant,...change},expected),'changed');
 }
 assert.equal(purchaseProjectionStatus({...variant,sku:'SKU-2'},{...expected,snapshot:undefined}),'current','optional source snapshot retains existing direct semantics');
});

test('Pack drift requires explicit reload including reference, name, unit, composition and amount',()=>{
 for(const change of [{reference_id:'another'},{name:'Hộp mới'},{selling_unit:'hộp'},{base_unit:'cặp'},{quantity:6}]){
  assert.equal(purchaseProjectionStatus({...variant,pack_details:{...pack,...change}},expected),'changed');
 }
 assert.equal(purchaseProjectionStatus({...variant,pack_details:null},expected),'changed');
 assert.equal(purchaseProjectionStatus({...variant,pack:'',pack_details:null},{...expected,pack:undefined,packDetails:undefined}),'current');
 assert.equal(purchaseProjectionStatus({...variant,pack_details:{...pack}},expected),'current');
});

test('pending ownership is exact ProductModel and Variant, failed intent does not block as pending',()=>{
 const entries=[{id:addIntentKey('model','v1'),phase:'pending'},{id:addIntentKey('model','v2'),phase:'failed'},{id:addIntentKey('other','v1'),phase:'failed'}];
 assert.equal(pendingIntentMatches(entries,'model','v1'),true);
 assert.equal(pendingIntentMatches(entries,'model','v2'),false);
 assert.equal(pendingIntentMatches(entries,'other','v1'),false);
 assert.equal(pendingIntentMatches(entries,'model',undefined),false);
 assert.equal(pendingIntentMatches([],'model','v1'),false);
 assert.notEqual(addIntentKey('a','b-c'),addIntentKey('a-b','c'));
});

test('local success preview is limited to storefront; detached success excludes owned commerce/admin routes',()=>{
 for(const route of ['', '/', '/catalog?category=bench','/collections','/search?q=Noma','/products/model']){
  assert.equal(localCartPreviewAllowed(route),true);
  assert.equal(detachedSuccessAllowed('#'+route),true);
 }
 for(const route of ['/cart','/cart?x=1','/checkout','/checkout/review','/admin','/admin/products']){
  assert.equal(localCartPreviewAllowed(route),false);
  assert.equal(detachedSuccessAllowed('#'+route),false);
 }
 assert.equal(localCartPreviewAllowed('/account'),false);
 assert.equal(detachedSuccessAllowed('#/account'),true);
 assert.equal(localCartPreviewAllowed('/catalogue'),false);
});

test('only a confirmed current exact-model direct-add mismatch requires new shopper review',()=>{
 assert.equal(directAddProjectionChanged(product,identity),false);
 for(const changed of [{...product,variants:[{...variant,price_vnd:100000}]},{...product,defaultVariantId:'v2',variants:[{...variant,id:'v2'}]},{...product,variants:[variant,{...variant,id:'v2'}]}]){
  assert.equal(directAddProjectionChanged(changed,identity),true);
 }
 for(const unknown of [undefined,{...product,id:'other'},{...product,variants:[]},{...product,defaultVariantId:'missing'}]){
  assert.equal(directAddProjectionChanged(unknown,identity),false);
 }
});
test('invalidated failed intent never exposes retry; ordinary failed intent still can retry',()=>{
 assert.equal(canRetryPendingAdd({phase:'failed',requiresReload:true}),false);
 assert.equal(canRetryPendingAdd({phase:'failed',requiresReload:false}),true);
 assert.equal(canRetryPendingAdd({phase:'failed'}),true);
 for(const row of [undefined,{phase:'pending'},{phase:'success'}])assert.equal(canRetryPendingAdd(row),false);
});
test('card requires review for same invalidated projection but accepts a genuinely new snapshot',()=>{
 const invalidation=createCardProjectionInvalidation();
 assert.equal(invalidation.requiresReload(product),false);
 invalidation.invalidate(product);
 assert.equal(invalidation.requiresReload(product),true);
 const remounted=product;
 assert.equal(invalidation.requiresReload(remounted),true);
 assert.equal(invalidation.requiresReload({...product}),false);
 assert.equal(invalidation.requiresReload({...product,variants:[{...variant,price_vnd:100000}]}),false);
 assert.equal(invalidation.requiresReload(product),true);
});

test('only canonical public Content reading routes can host the existing committed-add preview',()=>{
 for(const route of ['/content/story','/content/guide-buying?from=home','/content/landing-2026']){
  assert.equal(publicContentReadingRoute(route),true);
  assert.equal(localCartPreviewAllowed(route),true);
 }
 for(const route of ['/content','/content?tag=room','/ideas','/guides','/admin/content/article/preview','/content/story/other','/content/story/','/content/Story']){
  assert.equal(publicContentReadingRoute(route),false);
  assert.equal(localCartPreviewAllowed(route),false);
 }
});
test('local preview is owned by exact originating route, not a later visited route or missing owner',()=>{
 assert.equal(localCartPreviewForOwner('/content/story','/content/story'),true);
 assert.equal(localCartPreviewForOwner('/content/story?from=home','/content/story?from=home'),true);
 assert.equal(localCartPreviewForOwner('/content/story?from=home','/content/story'),false);
 assert.equal(localCartPreviewForOwner('/content/story','/content/other'),false);
 assert.equal(localCartPreviewForOwner('/catalog','/content/story'),false);
 assert.equal(localCartPreviewForOwner('/content/story','/cart'),false);
 assert.equal(localCartPreviewForOwner('/admin/content/article/preview','/admin/content/article/preview'),false);
 assert.equal(localCartPreviewForOwner('/content','/content'),false);
 assert.equal(localCartPreviewForOwner(undefined,'/content/story'),false);
 assert.equal(localCartPreviewForOwner('',''),true);
});

test('Content preview waits for its exact ready visit, preventing a previous same-route preview from mounting',()=>{
 assert.equal(contentCartPreviewMatches('/content/story','visit-a','visit-a','/content/story'),true);
 assert.equal(contentCartPreviewMatches('/content/story','visit-b','visit-a','/content/story'),false);
 assert.equal(contentCartPreviewMatches('/content/story','','visit-a','/content/story'),false);
 assert.equal(contentCartPreviewMatches('/content/story','visit-b','visit-b','/content/other'),false);
 assert.equal(contentCartPreviewMatches('/content','hub','hub','/content'),false);
 assert.equal(contentCartPreviewMatches('/admin/content/story/preview','admin','admin','/admin/content/story/preview'),false);
});
