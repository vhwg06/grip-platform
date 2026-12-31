import assert from 'node:assert/strict';
import test from 'node:test';
import {savedPdpHref,parseSavedPdpHint,initialSavedPdpSelection,productDetailRequestKey} from '../src/features/storefront/saved-pdp-selection.ts';
import {listingRequestState} from '../src/features/storefront/listing-request-state.ts';

const defaultVariant={id:'v-default',finish:'Natural',size:'100',pack:'Pack 1'};
const savedVariant={id:'v-saved',finish:'Dark',size:'120',pack:'Pack 4',available:false};
const product={id:'model',slug:'model-slug',defaultVariantId:defaultVariant.id,variants:[defaultVariant,savedVariant]};
const groups=['finish','size','pack'].map(key=>({key,legacy:key,options:[]}));
const hint={kind:'exact',productId:'model',variantId:'v-saved'};
const expected={kind:'selected',quantity:1,variantId:'v-saved',chosen:{finish:'Dark',size:'120',pack:'Pack 4'},restoredFromAuth:false};

test('Saved detail href carries only exact public model and Variant and retains plain model-only route',()=>{
 const href=savedPdpHref(product.id,product.slug,savedVariant.id);
 assert.equal(href,'#/products/model-slug?savedProduct=model&savedVariant=v-saved');
 assert.deepEqual(parseSavedPdpHint(new URL(href.slice(1),'https://grip.invalid').searchParams),hint);
 assert.equal(savedPdpHref(product.id,product.slug,''),'#/products/model-slug');
 assert.deepEqual(parseSavedPdpHint(new URLSearchParams('other=hint')),{kind:'none'});
 for(const query of ['savedProduct=model','savedVariant=v-saved','savedProduct=model&savedVariant=','savedProduct=model&savedProduct=other&savedVariant=v-saved']){
  assert.deepEqual(parseSavedPdpHint(new URLSearchParams(query)),{kind:'invalid'});
 }
});
test('exact saved nondefault configuration is restored even when current stock is unavailable; model-only uses existing default',()=>{
 assert.deepEqual(initialSavedPdpSelection(product,groups,hint),expected);
 assert.deepEqual(initialSavedPdpSelection(product,groups,{kind:'none'}),{kind:'default'});
});
test('removed Variant, wrong model, invalid hint or incomplete configuration never substitutes current default',()=>{
 for(const [p,h] of [[{...product,variants:[defaultVariant]},hint],[{...product,id:'other'},hint],[product,{kind:'invalid'}],[{...product,variants:[defaultVariant,{...savedVariant,size:''}]},hint]]){
  assert.deepEqual(initialSavedPdpSelection(p,groups,h),{kind:'unavailable',quantity:1});
 }
});
test('authenticated Save restoration has precedence and keeps exact quantity/ack; missing restored selection does not fall back to link',()=>{
 assert.deepEqual(initialSavedPdpSelection(product,groups,hint,{variantId:'v-default',quantity:3}),{kind:'selected',quantity:3,variantId:'v-default',chosen:{finish:'Natural',size:'100',pack:'Pack 1'},restoredFromAuth:true});
 assert.deepEqual(initialSavedPdpSelection(product,groups,{kind:'invalid'},{variantId:'v-saved',quantity:2}),{...expected,quantity:2,restoredFromAuth:true});
 assert.deepEqual(initialSavedPdpSelection(product,groups,hint,{variantId:'missing',quantity:4}),{kind:'unavailable',quantity:4});
});

test('typed saved Variant restores every current canonical dimension, including equivalent supported length units',()=>{
 const typedGroups=[{key:'finish-id',options:[{key:'dark',value:'dark'}]},{key:'size-id',options:[{key:'120cm',value:{amount:120,unit:'cm'}}]}];
 const typedVariant={id:'v-saved',typed_selection:{'finish-id':'dark','size-id':{amount:1200,unit:'mm'}}};
 const typedProduct={...product,variants:[typedVariant]};
 assert.deepEqual(initialSavedPdpSelection(typedProduct,typedGroups,hint),{kind:'selected',quantity:1,variantId:'v-saved',chosen:{'finish-id':'dark','size-id':'120cm'},restoredFromAuth:false});
 assert.deepEqual(initialSavedPdpSelection({...typedProduct,variants:[{...typedVariant,typed_selection:{'finish-id':'dark'}}]},typedGroups,hint),{kind:'unavailable',quantity:1});
});

test('PDP mount waits for current slug/retry outcome; old products and failures cannot mount the new hint',()=>{
 const loaded=productDetailRequestKey('model-a',0),next=productDetailRequestKey('model-b',0),retry=productDetailRequestKey('model-a',1);
 assert.equal(listingRequestState(loaded,loaded,''),'ready');
 assert.equal(listingRequestState(next,loaded,''),'pending');
 assert.equal(listingRequestState(retry,loaded,''),'pending');
 assert.equal(listingRequestState(next,'',loaded),'pending');
 assert.equal(listingRequestState(next,'',next),'failed');
 assert.equal(listingRequestState(next,next,''),'ready');
 // Leaving PDP clears outcomes, even a later visit to the original slug must await its read.
 assert.equal(listingRequestState(loaded,'',''),'pending');
 // Query-only hint changes keep the same slug/retry and use the current resolved model.
 assert.equal(productDetailRequestKey('model-a',0),loaded);
});
