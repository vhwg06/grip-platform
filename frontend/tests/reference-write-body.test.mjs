import test from 'node:test';
import assert from 'node:assert/strict';
import {referenceWriteBody} from '../src/features/admin/referenceWriteBody.ts';

const numeric={id:'def-length',kind:'definition',code:'length',name:'Chiều dài',description:'Mô tả',position:2,active:true,parent_id:null,value_kind:'number',unit:'mm',unit_family:'length',target_kind:null,swatch:null,selling_unit:null,quantity:null,base_unit:null,ever_used:false,revision:4};

function assertOnlyGeneratedFieldOmitted(input){
 const saved=structuredClone(input);
 const payload=referenceWriteBody(input);
 const {unit_family:ignored,...expected}=input;
 assert.deepEqual(payload,expected);
 assert.equal(Object.hasOwn(payload,'unit_family'),false);
 assert.deepEqual(input,saved);
 return payload;
}

test('unused live numeric Definition can stage each nonnumber kind without stale generated metadata',()=>{
 for(const [kind,target] of [['text',null],['boolean',null],['enum',null],['master_reference','material']]){
  const staged={...numeric,value_kind:kind,unit:null,target_kind:target};
  const payload=assertOnlyGeneratedFieldOmitted(staged);
  assert.equal(payload.value_kind,kind);assert.equal(payload.unit,null);assert.equal(payload.target_kind,target);
  assert.equal(payload.id,numeric.id);assert.equal(payload.revision,4);assert.equal(payload.ever_used,false);
 }
});

test('unchanged numeric Definition preserves canonical unit, revision and used status',()=>{
 for(const unit of ['mm','cm']){
  const payload=assertOnlyGeneratedFieldOmitted({...numeric,unit,ever_used:true});
  assert.equal(payload.unit,unit);assert.equal(payload.ever_used,true);
 }
});

test('unused previously nonnumeric Definition staged as numeric keeps selected unit',()=>{
 const read={...numeric,value_kind:'text',unit:null,unit_family:null};
 const payload=assertOnlyGeneratedFieldOmitted({...read,value_kind:'number',unit:'cm'});
 assert.equal(payload.value_kind,'number');assert.equal(payload.unit,'cm');
});

test('ordinary nondefinition DTO and new Definition omit only generated field without dropping business metadata',()=>{
 const pack={...numeric,id:'pack',kind:'pack',code:'six',value_kind:null,unit:null,unit_family:null,selling_unit:'Gói',base_unit:'Chiếc',quantity:6};
 assert.equal(assertOnlyGeneratedFieldOmitted(pack).quantity,6);
 const {unit_family:ignored,...draft}={...numeric,id:'',revision:0,value_kind:'text',unit:null};
 assert.deepEqual(referenceWriteBody(draft),draft);
});
