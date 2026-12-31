import test from 'node:test';
import assert from 'node:assert/strict';
import {captureManualVariantIntent,manualVariantCurrent,manualVariantAcknowledgement,manualPostAckReadCurrent,manualCreateRejectionCanEdit} from '../src/features/admin/manualVariantSelection.ts';
const scope={productId:'model-a',generation:1,sequence:3,revision:4};
const now={...scope,alive:true,readFresh:true,loading:false,disabled:false};
const dims=[
 {definition_id:'finish',active:true,values:[{key:'e:oak',label:'Gỗ sồi',active:true,value:'reference-a'},{key:'e:old',label:'Cũ',active:false,value:'reference-old'}]},
 {definition_id:'size',active:true,values:[{key:'n:0',label:'0 mm',active:true,value:{amount:0,unit:'mm'}},{key:'n:20',label:'2 cm',active:true,value:{amount:2,unit:'cm'}}]},
 {definition_id:'flag',active:true,values:[{key:'b:false',label:'Không',active:true,value:false},{key:'b:true',label:'Có',active:true,value:true}]}
];
const picked={finish:'e:oak',size:'n:0',flag:'b:false'};
test('direct manual create captures one complete typed selection in schema order without preview',()=>{
 const intent=captureManualVariantIntent(scope,now,dims,picked,' SKU-1 ',' Tên ');
 assert.deepEqual(intent,{scope,payload:{revision:4,selection:{finish:'reference-a',size:{amount:0,unit:'mm'},flag:false},sku:'SKU-1',label:'Tên'},combinationLabel:'Gỗ sồi · 0 mm · Không'});
 assert.deepEqual(Object.keys(intent.payload.selection),['finish','size','flag']);
 assert.equal(Object.hasOwn(intent.payload,'canonical'),false);
});
test('zero schema dimensions permit exactly one standard selection; blank SKU does not',()=>{
 const intent=captureManualVariantIntent(scope,now,[],{},'SKU-A','');
 assert.deepEqual(intent.payload,{revision:4,selection:{},sku:'SKU-A',label:null});
 assert.equal(intent.combinationLabel,'Tiêu chuẩn');
 assert.equal(captureManualVariantIntent(scope,now,[],{extra:'x'},'SKU-A',''),undefined);
 assert.equal(captureManualVariantIntent(scope,now,[],{},'  ','name'),undefined);
});
test('incomplete, foreign, retired, duplicate and inactive dimension choices cannot be submitted',()=>{
 for(const invalid of [{finish:'e:oak',size:'n:0'},{...picked,foreign:'e:oak'},{...picked,finish:'e:old'},{...picked,size:'e:oak'},{...picked,flag:''}]){
  assert.equal(captureManualVariantIntent(scope,now,dims,invalid,'SKU',''),undefined);
 }
 assert.equal(captureManualVariantIntent(scope,now,[{...dims[0],active:false},...dims.slice(1)],picked,'SKU',''),undefined);
 assert.equal(captureManualVariantIntent(scope,now,[{...dims[0],values:[...dims[0].values,dims[0].values[0]]},...dims.slice(1)],picked,'SKU',''),undefined);
});
test('manual submission is independent of later local selection and schema edits',()=>{
 const copiedDims=structuredClone(dims),copiedPicked={...picked},copiedScope={...scope};
 const intent=captureManualVariantIntent(copiedScope,now,copiedDims,copiedPicked,'SKU','');
 copiedDims[1].values[0].value.amount=9;copiedPicked.flag='b:true';copiedScope.revision=5;
 assert.deepEqual(intent.payload.selection.size,{amount:0,unit:'mm'});
 assert.equal(intent.payload.selection.flag,false);
 assert.equal(intent.scope.revision,4);
});
test('manual request and acknowledgement require exact active visit/read/revision; no old response install',()=>{
 const reply={status:'created',variant_id:'variant-a',revision:5};
 assert.equal(manualVariantCurrent(scope,now),true);
 assert.equal(manualVariantAcknowledgement(scope,now,reply),'install');
 for(const state of [{productId:'model-b'},{generation:3},{sequence:4},{revision:5},{alive:false},{readFresh:false},{loading:true},{disabled:true}]){
  const stale={...now,...state};
  assert.equal(captureManualVariantIntent(scope,stale,dims,picked,'SKU',''),undefined);
  assert.equal(manualVariantAcknowledgement(scope,stale,reply),'ignore');
 }
 assert.equal(manualVariantCurrent({...scope,revision:0},{...now,revision:0}),false);
 for(const bad of [undefined,null,{...reply,variant_id:''},{...reply,status:'existing'},{...reply,revision:4},{...reply,revision:6}]){
  assert.equal(manualVariantAcknowledgement(scope,now,bad),'read-required');
 }
});
test('post-create refresh callback only follows its own fresh successful read',()=>{
 const refreshed={...now,sequence:4,revision:5};
 assert.equal(manualPostAckReadCurrent(scope,refreshed,4,5),true);
 assert.equal(manualPostAckReadCurrent(scope,{...refreshed,revision:6},4,5),true);
 for(const stale of [{productId:'model-b'},{generation:3},{sequence:5},{revision:4},{loading:true},{readFresh:false},{disabled:true},{alive:false}]){
  assert.equal(manualPostAckReadCurrent(scope,{...refreshed,...stale},4,5),false);
 }
});
test('manual retry eligibility only accepts exact deterministic pre-commit domain rejection',()=>{
 for(const code of ['DUPLICATE_VARIANT_COMBINATION','SKU_ALREADY_EXISTS'])assert.equal(manualCreateRejectionCanEdit(409,code),true);
 for(const code of ['INVALID_SKU','INVALID_DIMENSION_VALUE','MASTER_INACTIVE','VARIANT_COMBINATION_LIMIT_EXCEEDED'])assert.equal(manualCreateRejectionCanEdit(422,code),true);
 for(const [status,code] of [[409,'STALE_PRODUCT_MODEL'],[409,'PRODUCT_MODEL_NOT_ACTIVE'],[422,'ATTRIBUTE_OPTION_INACTIVE'],[429,'INVALID_SKU'],[500,'SKU_ALREADY_EXISTS'],[409,'SKU_ALREADY_EXISTS extra'],[422,'invalid_sku'],[undefined,undefined],[undefined,'INVALID_SKU'],[422,undefined]]){
  assert.equal(manualCreateRejectionCanEdit(status,code),false);
 }
});
