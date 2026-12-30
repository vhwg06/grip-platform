import test from 'node:test';
import assert from 'node:assert/strict';
import {beginDimensionOrder,moveOrderedDimension,moveOrderedValue,removeOrderedValue,canSaveDimensionOrder,dimensionOrderPayload} from '../src/features/admin/dimensionOrder.ts';
const original=()=>[
 {definition_id:'colour',role:'finish',label:'Màu',values:[{key:'r:red',label:'Đỏ',value:'red',active:true},{key:'r:blue',label:'Xanh',value:'blue',active:false}]},
 {definition_id:'size',role:'size',label:'Kích thước',values:[{key:'n:200000000',label:'20 cm',value:{amount:20,unit:'cm'},active:true},{key:'n:300000000',label:'300 mm',value:{amount:300,unit:'mm'},active:true}]}
];
test('dimension ordering stages stable group and option keys without changing original typed values',()=>{
 const rows=original(),before=structuredClone(rows);
 let draft=beginDimensionOrder('model',7,rows);
 assert.equal(canSaveDimensionOrder(draft,'model',7,rows),false);
 draft=moveOrderedDimension(draft,'size',-1);
 draft=moveOrderedValue(draft,'colour','r:red',1);
 draft=moveOrderedValue(draft,'size','n:300000000',-1);
 assert.deepEqual(dimensionOrderPayload(draft),[
  {definition_id:'size',role:'size',values:[{amount:300,unit:'mm'},{amount:20,unit:'cm'}]},
  {definition_id:'colour',role:'finish',values:['blue','red']}
 ]);
 assert.deepEqual(rows,before);
 assert.equal(draft.dimensions[1].values[0].active,false);
 assert.equal(canSaveDimensionOrder(draft,'model',7,rows),true);
 assert.equal(canSaveDimensionOrder(draft,'other-model',7,rows),false);
 assert.equal(canSaveDimensionOrder(draft,'model',8,rows),false);
 assert.deepEqual(dimensionOrderPayload(moveOrderedDimension(draft,'size',-1)),dimensionOrderPayload(draft));
 assert.deepEqual(dimensionOrderPayload(moveOrderedValue(draft,'colour','missing',1)),dimensionOrderPayload(draft));
});

test('allowed-value removal stages only an existing choice and cannot remove the last value or change group identity',()=>{
 const rows=original();
 let draft=beginDimensionOrder('model',7,rows);
 draft=removeOrderedValue(draft,'size','n:300000000');
 assert.deepEqual(dimensionOrderPayload(draft)[1],{definition_id:'size',role:'size',values:[{amount:20,unit:'cm'}]});
 assert.equal(canSaveDimensionOrder(draft,'model',7,rows),true);
 assert.deepEqual(dimensionOrderPayload(removeOrderedValue(draft,'size','n:200000000')),dimensionOrderPayload(draft));
 assert.deepEqual(rows,original());
 const missing={...draft,dimensions:draft.dimensions.slice(0,1)};
 assert.equal(canSaveDimensionOrder(missing,'model',7,rows),false);
 const unexpected={...draft,dimensions:[{...draft.dimensions[0],values:[{key:'new',label:'New',value:'new',active:true}]},draft.dimensions[1]]};
 assert.equal(canSaveDimensionOrder(unexpected,'model',7,rows),false);
 const roleChanged={...draft,dimensions:[{...draft.dimensions[0],role:'pack'},draft.dimensions[1]]};
 assert.equal(canSaveDimensionOrder(roleChanged,'model',7,rows),false);
});
