import test from 'node:test';
import assert from 'node:assert/strict';
import {overallLengthPayload} from '../src/features/admin/overallLength.ts';
import {beginDimensionOrder,moveOrderedDimension,moveOrderedValue,canSaveDimensionOrder,dimensionOrderPayload} from '../src/features/admin/dimensionOrder.ts';
import {technicalValueChanges} from '../src/features/admin/technicalValueChanges.ts';
import {sellingEditChange} from '../src/features/admin/sellingChange.ts';
import {labelGenerationResults} from '../src/features/admin/variantGenerationResults.ts';

// MODEL004 and Figma 761:2233 / 803:612 (measurement/warranty).
// Pure payload boundary only, not a rendered editor or DB canonicalization.
test('Overall length enforces the typed decimal precision without changing canonical numeric or explicit-clear behavior',()=>{
 assert.deepEqual(overallLengthPayload('1.234567','cm',false,true),{value:1.234567,unit:'cm'});
 assert.deepEqual(overallLengthPayload('12.345670','mm',false,true),{value:12.34567,unit:'mm'});
 assert.deepEqual(overallLengthPayload('1e2','mm',false,false),{value:100,unit:'mm'});
 assert.throws(()=>overallLengthPayload('0.1234567','mm',false,true),/6 chữ số thập phân/);
 assert.throws(()=>overallLengthPayload('1e-7','mm',false,true),/6 chữ số thập phân/);
 assert.equal(overallLengthPayload('0.1234567','mm',true,true),null);
});

// VARIANT001/004, add variant group 768:2868 / 818:1131 and Draft workspace.
// Returning to original order is not a mutation; duplicated stable keys
// cannot pass the actual staged save guard.
test('dimension order that returns to original is not saved and duplicate identities cannot be staged',()=>{
 const rows=[
  {definition_id:'a',role:'finish',label:'Màu',values:[{key:'red',label:'Đỏ',active:true,value:'red-id'},{key:'blue',label:'Xanh',active:true,value:'blue-id'}]},
  {definition_id:'b',role:'size',label:'Kích thước',values:[{key:'size',label:'20 cm',active:true,value:{amount:20,unit:'cm'}}]}
 ];
 let draft=beginDimensionOrder('model',4,rows);
 draft=moveOrderedDimension(draft,'b',-1);draft=moveOrderedValue(draft,'a','red',1);
 assert.equal(canSaveDimensionOrder(draft,'model',4,rows),true);
 draft=moveOrderedValue(draft,'a','red',-1);draft=moveOrderedDimension(draft,'b',1);
 assert.equal(canSaveDimensionOrder(draft,'model',4,rows),false);
 assert.deepEqual(dimensionOrderPayload(draft),[{definition_id:'a',role:'finish',values:['red-id','blue-id']},{definition_id:'b',role:'size',values:[{amount:20,unit:'cm'}]}]);
 const duplicateGroup={...draft,dimensions:[draft.dimensions[0],draft.dimensions[0]]};
 assert.equal(canSaveDimensionOrder(duplicateGroup,'model',4,rows),false);
 const duplicateValue={...draft,dimensions:[{...draft.dimensions[0],values:[draft.dimensions[0].values[0],draft.dimensions[0].values[0]]},draft.dimensions[1]]};
 assert.equal(canSaveDimensionOrder(duplicateValue,'model',4,rows),false);
});

// VARIANT007 and technical attribute 789:9 / 801:547. The actual payload
// builder must not leak unassigned/stale form fields into a technical write.
test('technical payload carries only declared changed definitions and retains historical unedited values',()=>{
 const definitions=[{definition_id:'finish',kind:'master_reference',active:true},{definition_id:'old',kind:'text',active:false},{definition_id:'length',kind:'number',active:true}];
 const change=technicalValueChanges(definitions,{finish:'stable-ref-id',length:'25',unassigned:'wrong-scope',inventory:'not-technical'},{length:'cm'},[],['old','length']);
 assert.deepEqual(change,{finish:'stable-ref-id',length:{amount:25,unit:'cm'}});
 assert.equal(Object.hasOwn(change,'old'),false);assert.equal(Object.hasOwn(change,'unassigned'),false);
});

// VARIANT009/010 and default selector 744:1724 / 801:526; actual semantic
// edit helper can set active/default while leaving stock/price untouched.
test('explicit activation and default selection form one semantic change with no unrelated inventory or price',()=>{
 const snapshot={productId:'model',variantId:'replacement',revision:10,price_vnd:250000,stock:0,active:false,makeDefault:false};
 const values={price_vnd:snapshot.price_vnd,stock:snapshot.stock,active:true,makeDefault:true};
 assert.deepEqual(sellingEditChange(snapshot,values),{active:true,default_variant_id:'replacement'});
 assert.deepEqual(sellingEditChange(snapshot,{...values,price_vnd:300000}),{price_vnd:300000,active:true,default_variant_id:'replacement'});
});

// GENERATION partial result 761:2338 / 819:1211: keep authoritative order
// and avoid attaching an unrelated selected label for malformed indexes.
test('generation outcomes with noninteger or negative positions never get another combination label',()=>{
 const results=[{index:-1,status:'failed',error:'bad index'},{index:0.5,status:'failed',error:'bad index'},{index:1,status:'created',variant_id:'variant-b'},{index:0,status:'existing',variant_id:'variant-a'}];
 const labels=['First','Second'];
 const mapped=labelGenerationResults(results,labels);
 assert.deepEqual(mapped,[results[0],results[1],{...results[2],combinationLabel:'Second'},{...results[3],combinationLabel:'First'}]);
 assert.equal(results[2].combinationLabel,undefined);
});
