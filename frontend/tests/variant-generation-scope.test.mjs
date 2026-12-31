import test from 'node:test';
import assert from 'node:assert/strict';
import {generationPreviewCurrent,generationVisitCurrent,captureNewGenerationRows} from '../src/features/admin/variantGenerationScope.ts';

// Catalog SRS §14 operator-selected generation, §23 fresh optimistic scope.
const scope={productId:'model-a',generation:2,sequence:7,revision:4};
const current={...scope,alive:true,readFresh:true,loading:false,disabled:false};
test('variant preview is bound to the exact model visit and current read revision',()=>{
 assert.equal(generationPreviewCurrent(scope,current,4),true);
 assert.equal(generationPreviewCurrent(scope,{...current,productId:'model-b'},4),false);
 assert.equal(generationPreviewCurrent(scope,{...current,generation:4},4),false); // A→B→A
 assert.equal(generationPreviewCurrent(scope,{...current,sequence:8},4),false);
 assert.equal(generationPreviewCurrent(scope,{...current,revision:5},4),false);
 assert.equal(generationPreviewCurrent(scope,current,5),false);
 assert.equal(generationPreviewCurrent(scope,{...current,readFresh:false},4),false);
 assert.equal(generationPreviewCurrent(scope,{...current,loading:true},4),false);
 assert.equal(generationPreviewCurrent(scope,{...current,disabled:true},4),false);
 assert.equal(generationPreviewCurrent(scope,{...current,alive:false},4),false);
});
test('generation acknowledgement remains attached to the submitted visit, even after an in-visit refresh',()=>{
 assert.equal(generationVisitCurrent(scope,{...current,sequence:9,revision:5}),true);
 assert.equal(generationVisitCurrent(scope,{...current,productId:'model-b'}),false);
 assert.equal(generationVisitCurrent(scope,{...current,generation:4}),false);
 assert.equal(generationVisitCurrent(scope,{...current,alive:false}),false);
});
test('capture only selected new rows in operator order with immutable nested values',()=>{
 const rows=[
  {canonical:'first',status:'new',selection:{length:{amount:20,unit:'mm'}}},
  {canonical:'second',status:'new',selection:{finish:'finish-a'}},
  {canonical:'known',status:'existing',selection:{}},
  {canonical:'retired',status:'excluded',selection:{}}
 ];
 const captured=captureNewGenerationRows(rows,['second','first']);
 assert.deepEqual(captured,[{canonical:'second',selection:{finish:'finish-a'}},{canonical:'first',selection:{length:{amount:20,unit:'mm'}}}]);
 rows[0].selection.length.amount=30;
 assert.equal(captured[1].selection.length.amount,20);
 for(const selected of [[],['missing'],['known'],['retired'],['first','first'],['second','known']])assert.equal(captureNewGenerationRows(rows,selected),undefined);
 assert.equal(captureNewGenerationRows([...rows,rows[0]],['first']),undefined);
});
test('the zero-dimension manual-first combination remains selectable as a single row',()=>{
 const rows=[{canonical:'',status:'new',selection:{}}];
 assert.deepEqual(captureNewGenerationRows(rows,['']),[{canonical:'',selection:{}}]);
 assert.equal(captureNewGenerationRows(rows,['__none']),undefined);
});
