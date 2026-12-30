import assert from 'node:assert/strict';
import test from 'node:test';
import {intakeScopeKey,initialIntakeDraft,intakeDraftFingerprint,buildIntakePayload,matchesCreatedIntake} from '../src/features/accountbiz/business-intake-scope.ts';

const product={source:'product',product:'fixture-product',variant:'fixture-variant',qty:'3',slug:'fixture-product'};
const plain={source:'',product:null,variant:null,qty:null,slug:null};

test('same actor/business/source remains same intake through purpose and type steps',()=>{
 const a={...product,step:'purpose',type:'planning'};
 const b={...product,step:'intake',type:'order'};
 assert.equal(intakeScopeKey('actor-a','business-a',a),intakeScopeKey('actor-a','business-a',b));
});

test('different actor, business or source selection constitutes independent intake scope',()=>{
 const key=intakeScopeKey('actor-a','business-a',product);
 assert.notEqual(intakeScopeKey('actor-b','business-a',product),key);
 assert.notEqual(intakeScopeKey('actor-a','business-b',product),key);
 for(const changed of [{variant:'different'},{qty:'4'},{product:'other'},{slug:'different'},{source:'guide'}]){
  assert.notEqual(intakeScopeKey('actor-a','business-a',{...product,...changed}),key);
 }
 assert.notEqual(intakeScopeKey('actor-a','business-a',plain),key);
});

test('fresh intake uses only its own source seed and default contact, no prior submitted fields',()=>{
 const fresh=initialIntakeDraft(product,'fixture@example.test');
 assert.deepEqual(fresh,{title:'',requirements:'',budget:'',contact:'fixture@example.test',
  usage:'fixture-product · fixture-variant',qty:'3'});
 assert.deepEqual(initialIntakeDraft(plain,'fixture@example.test'),{
  title:'',requirements:'',budget:'',contact:'fixture@example.test',usage:'',qty:''
 });
 assert.equal(initialIntakeDraft({...product,product:'x'.repeat(300),qty:'1'.repeat(140)},'').usage.length,200);
 assert.equal(initialIntakeDraft({...product,qty:'1'.repeat(140)},'').qty.length,120);
});

test('editable draft fingerprint detects changes before applying a creation outcome',()=>{
 const draft=initialIntakeDraft(product,'fixture@example.test'),key=intakeDraftFingerprint(draft);
 assert.equal(intakeDraftFingerprint({...draft}),key);
 for(const change of [{title:'New'},{requirements:'Details'},{budget:'Budget'},{contact:'Other'},{usage:'Changed'},{qty:'8'}]){
  assert.notEqual(intakeDraftFingerprint({...draft,...change}),key);
 }
});

test('payload retains existing type mapping, trimmed core fields and source context',()=>{
 const draft={title:' Fixture ',requirements:' Details ',budget:' Budget ',contact:' fixture@example.test ',
  usage:'Space',qty:'2'};
 assert.deepEqual(buildIntakePayload('business-a','order',draft,'guide','fixture-guide'),{
  business_id:'business-a',request_type:'order_assistance',summary:'Fixture',
  requirements:'Details\nKhông gian / sản phẩm: Space\nQuy mô: 2\nNgữ cảnh: guide\nHướng dẫn: fixture-guide',
  budget_note:'Budget',preferred_contact:'fixture@example.test'
 });
 assert.equal(buildIntakePayload('business-a','planning',draft,'').request_type,'planning_help');
});

test('creation confirmation must match acting account, business, request type and actual id',()=>{
 const payload={business_id:'business-a',request_type:'planning_help'};
 const result={id:'fixture-request',owner_id:'actor-a',business_id:'business-a',request_type:'planning_help'};
 assert.equal(matchesCreatedIntake('actor-a',payload,result),true);
 for(const changed of [{id:''},{owner_id:'actor-b'},{business_id:'business-b'},{request_type:'order_assistance'}]){
  assert.equal(matchesCreatedIntake('actor-a',payload,{...result,...changed}),false);
 }
 assert.equal(matchesCreatedIntake('actor-a',payload,null),false);
});
