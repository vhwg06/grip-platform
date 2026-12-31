import test from 'node:test';
import assert from 'node:assert/strict';
import {activePackChoices,packChoiceLabel,variantPackSummary,variantPackRetired,packReferenceId,captureVariantPackIntent,variantPackCurrent,variantPackAcknowledgement,variantPackPostAckReadCurrent,variantPackDeferredReadCurrent,packEditorBlocked} from '../src/features/admin/variantPackSelection.ts';
const scope={productId:'model-a',generation:1,sequence:3,revision:4,variantId:'variant-a',currentPackId:'old-pack'};
const now={productId:'model-a',generation:1,sequence:3,revision:4,alive:true,readFresh:true,loading:false,disabled:false};
const old={reference_id:'old-pack',name:'Hộp 6',selling_unit:'Hộp',base_unit:'Chiếc',quantity:6};
const row={variant_id:'variant-a',pack_details:old};
const ref=(id,kind,active)=>({id,kind,active,name:id,selling_unit:'Gói',base_unit:'Chiếc',quantity:4});
const refs=[ref('old-pack','pack',false),ref('new-pack','pack',true),ref('wood','material',true),ref('other-pack','pack',true)];
test('staff Pack summary retains exact selling-unit metadata and historical retirement',()=>{
 assert.equal(packReferenceId(old),'old-pack');
 assert.equal(variantPackSummary(old,'legacy'),'Hộp 6 · 6 Chiếc/Hộp');
 assert.equal(variantPackRetired(old,refs),true);
 assert.equal(variantPackRetired(old,[]),false);
 assert.equal(variantPackSummary(null,'Tên cũ'),'Tên cũ');
 assert.equal(variantPackSummary(null),'');
 assert.equal(variantPackSummary({...old,quantity:0}),'Hộp 6');
 assert.equal(packChoiceLabel(refs[1]),'new-pack · 4 Chiếc/Gói');
 assert.deepEqual(activePackChoices(refs).map(r=>r.id),['new-pack','other-pack']);
});
test('only explicit different active Pack identity can become a direct command',()=>{
 const intent=captureVariantPackIntent(scope,now,row,false,refs,'new-pack');
 assert.deepEqual(intent,{scope,payload:{revision:4,pack_id:'new-pack'}});
 for(const id of ['', 'old-pack','wood','missing']){
  assert.equal(captureVariantPackIntent(scope,now,row,false,refs,id),undefined);
 }
 assert.equal(captureVariantPackIntent(scope,now,row,false,[...refs,ref('old-pack','pack',true)],'old-pack'),undefined);
 assert.equal(captureVariantPackIntent(scope,now,row,false,[...refs,refs[1]],'new-pack'),undefined);
 const unassigned={...row,pack_details:null},freshScope={...scope,currentPackId:null};
 assert.deepEqual(captureVariantPackIntent(freshScope,now,unassigned,false,refs,'new-pack').payload,{revision:4,pack_id:'new-pack'});
});
test('Pack assignment blocked for identity dimension, wrong row/current Pack, stale visit/read/revision or disabled',()=>{
 for(const q of [{productId:'model-b'},{generation:3},{sequence:4},{revision:5},{alive:false},{readFresh:false},{loading:true},{disabled:true}]){
  assert.equal(variantPackCurrent(scope,{...now,...q},row,false),false);
  assert.equal(captureVariantPackIntent(scope,{...now,...q},row,false,refs,'new-pack'),undefined);
 }
 assert.equal(captureVariantPackIntent(scope,now,row,true,refs,'new-pack'),undefined);
 assert.equal(captureVariantPackIntent(scope,now,{...row,variant_id:'variant-b'},false,refs,'new-pack'),undefined);
 assert.equal(captureVariantPackIntent(scope,now,{...row,pack_details:null},false,refs,'new-pack'),undefined);
 assert.equal(captureVariantPackIntent(scope,now,undefined,false,refs,'new-pack'),undefined);
});
test('Pack command captures target and choice independent of future local edits',()=>{
 const draft={...scope},choices=structuredClone(refs);
 const captured=captureVariantPackIntent(draft,now,row,false,choices,'new-pack');
 draft.variantId='variant-b';draft.revision=6;choices[1].id='changed';
 assert.equal(captured.scope.variantId,'variant-a');
 assert.deepEqual(captured.payload,{revision:4,pack_id:'new-pack'});
});
test('Pack acknowledgement requires exact current row, Pack ID, next revision and server label',()=>{
 const intent=captureVariantPackIntent(scope,now,row,false,refs,'new-pack');
 const ack={revision:5,variant_id:'variant-a',pack_id:'new-pack',pack:'Tên mới'};
 assert.equal(variantPackAcknowledgement(intent,now,row,false,ack),'install');
 for(const reply of [undefined,null,{...ack,variant_id:'variant-b'},{...ack,pack_id:'other-pack'},{...ack,revision:4},{...ack,revision:6},{...ack,pack:''}]){
  assert.equal(variantPackAcknowledgement(intent,now,row,false,reply),'read-required');
 }
 for(const stale of [{generation:2},{sequence:4},{revision:5},{readFresh:false},{loading:true},{disabled:true}]){
  assert.equal(variantPackAcknowledgement(intent,{...now,...stale},row,false,ack),'ignore');
 }
 assert.equal(variantPackAcknowledgement(intent,now,row,true,ack),'ignore');
});
test('Pack post-ack callback requires exact scoped completed read, not an old or superseding visit',()=>{
 const fresh={...now,sequence:4,revision:5};
 assert.equal(variantPackPostAckReadCurrent(scope,fresh,4,5),true);
 assert.equal(variantPackPostAckReadCurrent(scope,{...fresh,revision:6},4,5),true);
 for(const stale of [{productId:'model-b'},{generation:2},{sequence:5},{revision:4},{readFresh:false},{loading:true},{disabled:true},{alive:false}]){
  assert.equal(variantPackPostAckReadCurrent(scope,{...fresh,...stale},4,5),false);
 }
});
test('new Pack operation cannot discard an existing editing buffer or pending manual read',()=>{
 assert.equal(packEditorBlocked(false,false,false,false,false,false,true),false);
 for(const inputs of [[true,false,false,false,false,false,true],[false,true,false,false,false,false,true],[false,false,true,false,false,false,true],[false,false,false,true,false,false,true],[false,false,false,false,true,false,true],[false,false,false,false,false,true,true],[false,false,false,false,false,false,false],[true,true,true,true,true,true,false]]){
  assert.equal(packEditorBlocked(...inputs),true);
 }
});
test('acknowledged Pack write defers its reload when another editing buffer opens during flight',()=>{
 const intent=captureVariantPackIntent(scope,now,row,false,refs,'new-pack');
 const ack={revision:5,variant_id:'variant-a',pack_id:'new-pack',pack:'Tên mới'};
 assert.equal(variantPackAcknowledgement(intent,now,row,false,ack,false),'install');
 assert.equal(variantPackAcknowledgement(intent,now,row,false,ack,true),'saved-read-deferred');
 assert.equal(variantPackAcknowledgement(intent,now,row,false,{...ack,revision:6},true),'read-required');
 assert.equal(variantPackAcknowledgement(intent,{...now,generation:3},row,false,ack,true),'ignore');
});
test('deferred Pack ACK reconciles only after explicit own fresh read in the same visit',()=>{
 const fresh={...now,sequence:7,revision:6};
 assert.equal(variantPackDeferredReadCurrent(scope,fresh,7,5),true);
 assert.equal(variantPackDeferredReadCurrent(scope,{...fresh,revision:5},7,5),true);
 for(const stale of [{productId:'model-b'},{generation:3},{sequence:8},{revision:4},{readFresh:false},{loading:true},{disabled:true},{alive:false}]){
  assert.equal(variantPackDeferredReadCurrent(scope,{...fresh,...stale},7,5),false);
 }
 assert.equal(variantPackDeferredReadCurrent(scope,now,scope.sequence,5),false);
});
