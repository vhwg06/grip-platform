import test from 'node:test';
import assert from 'node:assert/strict';
import {needsDefaultReplacement,defaultReplacementOptions,defaultReplacementCurrent,captureDefaultReplacementIntent,defaultReplacementAcknowledgement,defaultReplacementPostReadCurrent,defaultReplacementParentRequest,defaultReplacementParentReadCurrent,defaultReplacementParentReadback,defaultReplacementParentConfirmed,defaultReplacementUncertaintyBlocks,defaultReplacementUncertaintyClearedOnRead} from '../src/features/admin/defaultVariantReplacement.ts';
const scope={productId:'model-a',generation:1,sequence:2,revision:4,variantId:'old',defaultId:'old'};
const now={productId:'model-a',generation:1,sequence:2,revision:4,alive:true,readFresh:true,loading:false,disabled:false};
const snapshot={productId:'model-a',variantId:'old',revision:4,price_vnd:100000,stock:7,active:true,makeDefault:true};
const values={price_vnd:100000,stock:7,active:true,makeDefault:true};
const rows=[
 {variant_id:'old',active:true,price_vnd:100000,sale_ready:true,stock:7},
 {variant_id:'new',active:true,price_vnd:120000,sale_ready:true,stock:0},
 {variant_id:'ready-other',active:true,price_vnd:80000,sale_ready:true,stock:3},
 {variant_id:'unknown',active:true,price_vnd:90000,stock:5},
 {variant_id:'inactive',active:false,price_vnd:200000,sale_ready:false},
 {variant_id:'zero',active:true,price_vnd:0,sale_ready:false}
];
const capture=(v,selected='new')=>captureDefaultReplacementIntent(scope,now,'old',snapshot,v,rows,selected);
test('only initial default deselect, inactivation or zero price needs explicit replacement',()=>{
 assert.equal(needsDefaultReplacement(snapshot,values),false);
 assert.equal(needsDefaultReplacement(snapshot,{...values,stock:0}),false);
 assert.equal(needsDefaultReplacement(snapshot,{...values,price_vnd:1}),false);
 for(const v of [{...values,makeDefault:false},{...values,active:false},{...values,price_vnd:0}])assert.equal(needsDefaultReplacement(snapshot,v),true);
 assert.equal(needsDefaultReplacement({...snapshot,makeDefault:false},{...values,active:false}),false);
});
test('explicit chosen same model ready row becomes the single semantic replacement payload; no unchanged stock',()=>{
 assert.deepEqual(defaultReplacementOptions(rows,'old').map(row=>row.variant_id),['new','ready-other']);
 const intent=capture({...values,price_vnd:0,active:false});
 assert.deepEqual(intent.payload,{revision:4,price_vnd:0,active:false,default_variant_id:'new'});
 assert.equal(Object.hasOwn(intent.payload,'stock'),false);
 assert.deepEqual(capture({...values,active:false,stock:0},'ready-other').payload,{revision:4,stock:0,active:false,default_variant_id:'ready-other'});
 assert.deepEqual(capture({...values,makeDefault:false}).payload,{revision:4,default_variant_id:'new'});
 assert.equal(capture(values),undefined);
 assert.equal(capture({...values,active:false,price_vnd:undefined}),undefined);
 assert.equal(capture({...values,active:false,price_vnd:-1}),undefined);
});
test('no implicit fallback for missing/self/foreign/unknown/nonready or ambiguous replacement',()=>{
 for(const id of ['','old','foreign','unknown','inactive','zero'])assert.equal(capture({...values,active:false},id),undefined);
 assert.equal(captureDefaultReplacementIntent(scope,now,'old',snapshot,{...values,active:false},[...rows,rows[1]],'new'),undefined);
 assert.equal(captureDefaultReplacementIntent(scope,now,'new',snapshot,{...values,active:false},rows,'new'),undefined);
});
test('atomic replacement scope is current exact default/model/read/revision, not A-B-A nor readonly',()=>{
 for(const stale of [{productId:'model-b'},{generation:3},{sequence:3},{revision:5},{readFresh:false},{loading:true},{disabled:true},{alive:false}]){
  assert.equal(defaultReplacementCurrent(scope,{...now,...stale},'old',snapshot,rows),false);
  assert.equal(captureDefaultReplacementIntent(scope,{...now,...stale},'old',snapshot,{...values,active:false},rows,'new'),undefined);
 }
 assert.equal(defaultReplacementCurrent(scope,now,'old',{...snapshot,makeDefault:false},rows),false);
 assert.equal(defaultReplacementCurrent(scope,now,'old',snapshot,rows.filter(r=>r.variant_id!=='old')),false);
});
test('ACK is exact next target and actual edited sale fields; stock only when explicitly changed, never default attestation',()=>{
 const intent=capture({...values,active:false,price_vnd:0,stock:0});
 const ack={revision:5,variant_id:'old',price_vnd:0,active:false,stock:0};
 assert.equal(defaultReplacementAcknowledgement(intent,now,'old',snapshot,rows,ack),'install');
 for(const changed of [{revision:4},{revision:6},{variant_id:'new'},{price_vnd:100000},{active:true},{stock:7},{stock:undefined}]){
  assert.equal(defaultReplacementAcknowledgement(intent,now,'old',snapshot,rows,{...ack,...changed}),'read-required');
 }
 assert.equal(defaultReplacementAcknowledgement(intent,{...now,generation:3},'old',snapshot,rows,ack),'ignore');
 const noStock=capture({...values,active:false});
 assert.equal(defaultReplacementAcknowledgement(noStock,now,'old',snapshot,rows,{revision:5,variant_id:'old',active:false,price_vnd:100000}),'install');
 assert.equal(Object.hasOwn(ack,'default_variant_id'),false);
});
test('only the exact subsequent current read can reconcile a replacement; superseding read or visit ignored',()=>{
 const fresh={...now,sequence:3,revision:5};
 assert.equal(defaultReplacementPostReadCurrent(scope,fresh,3,5),true);
 for(const stale of [{productId:'other'},{generation:3},{sequence:4},{revision:4},{readFresh:false},{loading:true},{disabled:true},{alive:false}]){
  assert.equal(defaultReplacementPostReadCurrent(scope,{...fresh,...stale},3,5),false);
 }
});
test('ACK alone never confirms default; exact returned parent readback evidence must match',()=>{
 const intent=capture({...values,active:false});
 const fresh={...now,sequence:3,revision:5};
 const request=defaultReplacementParentRequest(scope,fresh,3,5);
 const parent={productId:'model-a',loadSequence:6,refreshSequence:9};
 const parentNow={...parent,alive:true,live:true,loading:false};
 const actual={id:'model-a',revision:12,defaultVariantId:'new'};
 const evidence=defaultReplacementParentReadback(request,parent,parentNow,actual);
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,evidence),true);
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,undefined),false);
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,{productId:'model-a',defaultId:'new',modelRevision:12}),false);
 for(const changed of [{defaultId:'old'},{defaultId:'other'},{productId:'other'},{request:{...request,generation:3}},{request:{...request,sequence:4}},{request:{...request,schemaRevision:6}}]){
  assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,{...evidence,...changed}),false);
 }
 assert.equal(defaultReplacementParentConfirmed(intent,{...fresh,generation:3},3,5,evidence),false);
 assert.equal(defaultReplacementParentConfirmed(intent,now,3,5,evidence),false);
 for(const stale of [{productId:'model-b'},{loadSequence:8},{refreshSequence:10},{alive:false},{live:false},{loading:true}]){
  assert.equal(defaultReplacementParentReadCurrent(parent,{...parentNow,...stale}),false);
  assert.equal(defaultReplacementParentReadback(request,parent,{...parentNow,...stale},actual),undefined);
 }
 assert.equal(defaultReplacementParentReadback(request,parent,parentNow,{...actual,id:'model-b'}),undefined);
 assert.equal(defaultReplacementParentReadback(request,parent,parentNow,undefined),undefined);
 assert.equal(defaultReplacementParentReadback(request,parent,parentNow,{...actual,defaultVariantId:null}).defaultId,null);
});
test('cancelling and reopening the same uncertain replacement row cannot renew write authority without a coherent read',()=>{
 assert.equal(defaultReplacementUncertaintyBlocks(scope,now,'old'),true);
 assert.equal(defaultReplacementUncertaintyBlocks(scope,now,'new'),false);
 assert.equal(defaultReplacementUncertaintyBlocks(scope,{...now,generation:3},'old'),false);
 assert.equal(defaultReplacementUncertaintyClearedOnRead(scope,now),false);
 assert.equal(defaultReplacementUncertaintyClearedOnRead(scope,{...now,sequence:3,readFresh:false}),false);
 assert.equal(defaultReplacementUncertaintyClearedOnRead(scope,{...now,sequence:3,loading:true}),false);
 assert.equal(defaultReplacementUncertaintyClearedOnRead(scope,{...now,sequence:3,revision:3}),false);
 assert.equal(defaultReplacementUncertaintyClearedOnRead(scope,{...now,sequence:3,revision:4}),true);
 assert.equal(defaultReplacementUncertaintyClearedOnRead(scope,{...now,sequence:3,revision:5}),true);
});
