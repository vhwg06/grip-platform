import assert from 'node:assert/strict';
import test from 'node:test';
import {reconcileDeliverySelection} from './delivery-selection.ts';

const original={
 zone:'HCM',option_id:'delivery-local',method:'delivery',slot:'slot-a',
 assembly_lines:[{product_id:'sample',variant_id:'base',quantity:1}],
 assembly_unit_fee_vnd:100000,assembly_consent_key:'accepted-original',alternate_collector:''
};
const option={
 id:'delivery-local',zone:'HCM',method:'delivery',label:'Delivery',fee_vnd:1000,
 assembly_vnd:100000,venue:null,assembly_eligible_variants:[],slots:['slot-a','slot-b']
};

test('unchanged available choice is preserved without invalidating consent',()=>{
 const result=reconcileDeliverySelection(original,[option]);
 assert.equal(result.reason,null);
 assert.strictEqual(result.selection,original);
});

test('removed/unavailable service is cleared, never silently replaced',()=>{
 for(const choices of [[],[{...option,slots:[]}],[{...option,id:'different'}],
   [{...option,zone:'HN'}],[{...option,method:'pickup'}]]){
  const result=reconcileDeliverySelection(original,choices);
  assert.equal(result.reason,'service');
  assert.deepEqual(result.selection,{...original,option_id:'',method:'',slot:'',
   assembly_lines:[],assembly_unit_fee_vnd:null,assembly_consent_key:null,alternate_collector:''});
  assert.equal(original.option_id,'delivery-local');
  assert.equal(original.assembly_consent_key,'accepted-original');
 }
});

test('removed date requires explicit replacement while preserving available service',()=>{
 const result=reconcileDeliverySelection(original,[{...option,slots:['slot-b']}]);
 assert.equal(result.reason,'slot');
 assert.deepEqual(result.selection,{...original,slot:'',assembly_consent_key:null});
 assert.equal(result.selection.option_id,original.option_id);
 assert.equal(original.slot,'slot-a');
});

test('blank selection remains blank when options resolve',()=>{
 const blank={...original,option_id:'',method:'',slot:'',assembly_lines:[],
  assembly_unit_fee_vnd:null,assembly_consent_key:null};
 const result=reconcileDeliverySelection(blank,[option]);
 assert.equal(result.reason,null);
 assert.strictEqual(result.selection,blank);
});

test('disappearing pickup invalidates stale alternate collector with service',()=>{
 const pickup={...original,method:'pickup',alternate_collector:'Sample Collector'};
 const result=reconcileDeliverySelection(pickup,[]);
 assert.equal(result.reason,'service');
 assert.equal(result.selection.alternate_collector,'');
});
