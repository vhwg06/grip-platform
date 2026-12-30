import test from 'node:test';
import assert from 'node:assert/strict';
import {labelGenerationResults} from '../src/features/admin/variantGenerationResults.ts';

test('generation preserves exact combination identity for each indexed authoritative outcome',()=>{
 const results=[
  {index:2,status:'failed',error:'INVALID_VARIANT_OPTION'},
  {index:0,status:'created',variant_id:'created-id'},
  {index:1,status:'existing',variant_id:'existing-id'},
  {index:7,status:'failed',error:'unmapped'}
 ];
 const labels=['Đỏ · 200 mm','Xanh · 200 mm','Vàng · 300 mm'];
 assert.deepEqual(labelGenerationResults(results,labels),[
  {...results[0],combinationLabel:labels[2]},
  {...results[1],combinationLabel:labels[0]},
  {...results[2],combinationLabel:labels[1]},
  {...results[3]}
 ]);
 assert.equal(results[0].combinationLabel,undefined);
});

test('manual creation retains actual acknowledged ID and standard combination',()=>{
 const reply={index:0,status:'created',variant_id:'actual-variant'};
 assert.deepEqual(labelGenerationResults([reply],['Tiêu chuẩn']),[{...reply,combinationLabel:'Tiêu chuẩn'}]);
});
