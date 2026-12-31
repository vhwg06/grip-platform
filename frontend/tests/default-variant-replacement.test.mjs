import test from 'node:test';
import assert from 'node:assert/strict';
import {needsDefaultReplacement,defaultReplacementOptions,defaultReplacementCurrent,captureDefaultReplacementIntent,defaultReplacementAcknowledgement,defaultReplacementPostReadCurrent,defaultReplacementParentRequest,defaultReplacementParentReadCurrent,defaultReplacementParentReadback,defaultReplacementParentConfirmed,defaultReplacementUncertaintyBlocks,defaultReplacementRecoveryRequest,defaultReplacementRecoveryConfirmed} from '../src/features/admin/defaultVariantReplacement.ts';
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
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,evidence,rows),true);
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,evidence,rows.filter(row=>row.variant_id!=='new')),false);
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,undefined,rows),false);
 assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,{productId:'model-a',defaultId:'new',modelRevision:12},rows),false);
 for(const changed of [{defaultId:'old'},{defaultId:'other'},{productId:'other'},{request:{...request,generation:3}},{request:{...request,sequence:4}},{request:{...request,schemaRevision:6}}]){
  assert.equal(defaultReplacementParentConfirmed(intent,fresh,3,5,{...evidence,...changed},rows),false);
 }
 assert.equal(defaultReplacementParentConfirmed(intent,{...fresh,generation:3},3,5,evidence,rows),false);
 assert.equal(defaultReplacementParentConfirmed(intent,now,3,5,evidence,rows),false);
 for(const stale of [{productId:'model-b'},{loadSequence:8},{refreshSequence:10},{alive:false},{live:false},{loading:true}]){
  assert.equal(defaultReplacementParentReadCurrent(parent,{...parentNow,...stale}),false);
  assert.equal(defaultReplacementParentReadback(request,parent,{...parentNow,...stale},actual),undefined);
 }
 assert.equal(defaultReplacementParentReadback(request,parent,parentNow,{...actual,id:'model-b'}),undefined);
 assert.equal(defaultReplacementParentReadback(request,parent,parentNow,undefined),undefined);
 assert.equal(defaultReplacementParentReadback(request,parent,parentNow,{...actual,defaultVariantId:null}).defaultId,null);
});
test('uncertain or acknowledged-but-unconfirmed default write requires both explicit child and authoritative parent readback',()=>{
 const unknown={scope,minimumRevision:4},known={scope,minimumRevision:5};
 assert.equal(defaultReplacementUncertaintyBlocks(unknown,now,'old'),true);
 assert.equal(defaultReplacementUncertaintyBlocks(unknown,now,'new'),false);
 assert.equal(defaultReplacementUncertaintyBlocks(unknown,{...now,generation:3},'old'),false);
 const fresh={...now,sequence:3,revision:4};
 assert.equal(defaultReplacementRecoveryRequest(unknown,now,2),undefined);
 assert.equal(defaultReplacementRecoveryRequest(unknown,{...fresh,readFresh:false},3),undefined);
 assert.equal(defaultReplacementRecoveryRequest(known,fresh,3),undefined);
 const request=defaultReplacementRecoveryRequest(unknown,fresh,3);
 assert.ok(request);
 assert.equal(defaultReplacementRecoveryConfirmed(unknown,fresh,3,undefined,rows),false);
 assert.equal(defaultReplacementUncertaintyBlocks(unknown,fresh,'old'),true); // child-only read does not clear
 const evidence={request,productId:'model-a',modelRevision:12,defaultId:'old'};
 assert.equal(defaultReplacementRecoveryConfirmed(unknown,fresh,3,evidence,rows),true);
 for(const wrong of [{defaultId:null},{defaultId:'missing'},{defaultId:'inactive'},{productId:'other'},{request:{...request,sequence:4}}]){
  assert.equal(defaultReplacementRecoveryConfirmed(unknown,fresh,3,{...evidence,...wrong},rows),false);
 }
 const afterAck={...fresh,revision:5},nextRequest=defaultReplacementRecoveryRequest(known,afterAck,3);
 assert.equal(defaultReplacementRecoveryConfirmed(known,afterAck,3,undefined,rows),false);
 assert.equal(defaultReplacementRecoveryConfirmed(known,afterAck,3,{...evidence,request:nextRequest,defaultId:'new'},rows),true);
 assert.equal(defaultReplacementRecoveryConfirmed(known,{...afterAck,generation:3},3,{...evidence,request:nextRequest,defaultId:'new'},rows),false);
});
