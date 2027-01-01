import test from 'node:test';
import assert from 'node:assert/strict';
import {referenceVisitCurrent,referenceScopeCurrent,referenceCanSave,captureReferenceSave,referenceAcknowledged,categorySaveAcknowledged,categorySaveReadback,referenceFailureNeedsRead,ReferenceInputError,retainUncertainNewReference} from '../src/features/admin/referenceEditorState.ts';

import {ApiError} from '../src/features/admin/adminApi.ts';
const createdId='11111111-1111-4111-8111-111111111111',knownId='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const record={id:'a',kind:'definition',code:'length',name:'Chiều dài',description:'Mô tả',position:2,active:true,parent_id:null,value_kind:'number',unit:'mm',unit_family:'length',target_kind:null,swatch:null,selling_unit:null,quantity:null,base_unit:null,ever_used:false,revision:4};
const scope={key:'a',visit:1,read:7},current={...scope,alive:true};
const read={scope,target:{id:'a',kind:'definition',revision:4},knownIds:['a','b']};
const can=(now=current,v=record,r=read,busy=false,uncertain=false)=>referenceCanSave(r,now,v,busy,uncertain);
const capture=()=>captureReferenceSave(read,current,record,false,false);

test('old record cannot render or save for a different route, and A-B-A is a different visit',()=>{
 assert.equal(referenceVisitCurrent(scope,current),true);
 for(const now of [{...current,key:'b'},{...current,visit:3},{...current,alive:false}]){
  assert.equal(referenceVisitCurrent(scope,now),false);assert.equal(referenceScopeCurrent(scope,now),false);assert.equal(can(now),false);
 }
 assert.equal(can({...current,key:'b'}, {...record,id:'b'}),false);
 // Same-visit prior projection can retain fields after a failed reread, but
 // the earlier successful read can no longer authorize a save.
 const later={...current,read:8};assert.equal(referenceVisitCurrent(scope,later),true);
 assert.equal(referenceScopeCurrent(scope,later),false);assert.equal(can(later),false);assert.equal(can(current,record,null),false);
});

test('existing edit requires exact current read target, kind and optimistic revision',()=>{
 assert.equal(can(),true);
 for(const v of [{...record,id:'b'},{...record,kind:'pack'},{...record,revision:5},{...record,revision:'4'}])assert.equal(can(current,v),false);
 assert.equal(can(current,record,read,true),false);assert.equal(can(current,record,read,false,true),false);
 assert.equal(can({...current,key:''},record,{...read,scope:{...scope,key:''}}),false);
});

test('save captures independent target, revision and submitted working values',()=>{
 const working={...record,name:'Tên đã nhập',position:8};
 const mutableRead=structuredClone(read),intent=captureReferenceSave(mutableRead,current,working,false,false);
 working.name='Tên khác';working.revision++;mutableRead.scope.visit=2;
 assert.equal(intent.record.name,'Tên đã nhập');assert.equal(intent.record.revision,4);
 assert.deepEqual(intent.scope,{key:'a',visit:1,read:7});assert.equal(intent.record.position,8);
 assert.equal(captureReferenceSave(read,{...current,read:8},working,false,false),null);
});

test('edit acknowledgement must return exact identity, kind and next integer revision',()=>{
 const intent=capture();
 assert.equal(referenceAcknowledged(intent,{...record,revision:5}),true);
 for(const reply of [null,{}, {...record,revision:4},{...record,revision:6},{...record,revision:'5'},{...record,id:'b',revision:5},{...record,kind:'pack',revision:5},{...record,name:'',revision:5}])assert.equal(referenceAcknowledged(intent,reply),false);
});

test('new form requires own successful list read, no prior record or reused acknowledged id',()=>{
 const newScope={key:'new',visit:2,read:8},now={...newScope,alive:true};
 const newRead={scope:newScope,target:null,knownIds:['a','b',knownId]};
 const draft={...record,id:'',revision:0,kind:'material',value_kind:null,unit:null,unit_family:null};
 assert.equal(referenceCanSave(newRead,now,draft,false,false),true);
 assert.equal(referenceCanSave(newRead,now,record,false,false),false);
 assert.equal(referenceCanSave(null,now,draft,false,false),false);
 const intent=captureReferenceSave(newRead,now,draft,false,false);
 newRead.knownIds.push(createdId);
 assert.equal(referenceAcknowledged(intent,{...draft,id:createdId,revision:1}),true);
 for(const reply of [{...draft,id:knownId,revision:1},{...draft,id:'a',revision:1},{...draft,id:'new',revision:1},{...draft,id:'',revision:1},{...draft,id:'11111111-1111-1111-8111-111111111111',revision:1},{...draft,id:'11111111-1111-4111-7111-111111111111',revision:1},{...draft,id:createdId+'\n',revision:1},{...draft,id:createdId,revision:2},{...draft,id:createdId,kind:'pack',revision:1}])assert.equal(referenceAcknowledged(intent,reply),false);
});

test('typed local and exact precommit API rejections allow correction; unknown outcomes require deliberate recovery',()=>{
 assert.equal(referenceFailureNeedsRead(new ReferenceInputError('Nhập tên và mã hợp lệ.')),false);
 for(const code of ['INVALID_REFERENCE_METADATA','INVALID_VALUE_KIND','INVALID_LENGTH_UNIT','MASTER_KIND_MISMATCH','INVALID_REFERENCE_PARENT','INVALID_PACK_SELLING_UNIT','INVALID_SWATCH','CATEGORY_HIERARCHY_CYCLE'])assert.equal(referenceFailureNeedsRead(new ApiError(422,code)),false);
 assert.equal(referenceFailureNeedsRead(new ApiError(409,'Bản ghi đã tồn tại.')),false);
 for(const e of [new Error('Nhập tên và mã hợp lệ.'),new TypeError('fetch failed'),new SyntaxError('bad response'),{status:422,message:'INVALID_VALUE_KIND'},new ApiError(409,'STALE_REFERENCE'),new ApiError(409,'ATTRIBUTE_OPTION_IN_USE'),new ApiError(422,'unknown'),new ApiError(500,'INVALID_LENGTH_UNIT'),new ApiError(422,'Bản ghi đã tồn tại.'),new ApiError(409,'INVALID_VALUE_KIND'),null])assert.equal(referenceFailureNeedsRead(e),true);
 assert.equal(retainUncertainNewReference('new',true),true);assert.equal(retainUncertainNewReference('new',false),false);assert.equal(retainUncertainNewReference('a',true),false);
 const now={key:'new',visit:2,read:9,alive:true};
 const r={scope:now,target:null,knownIds:['a','b']},draft={...record,id:'',revision:0};
 assert.equal(referenceCanSave(r,now,draft,false,true),false);
 const later={...current,read:9},fresh={...read,scope:later,target:{id:'a',kind:'definition',revision:5}};
 assert.equal(referenceCanSave(fresh,later,record,false,false),false);
 assert.equal(referenceCanSave(fresh,later,{...record,revision:5},false,false),true);
});

test('category save requires exact metadata acknowledgement and independent authoritative reread',()=>{
 const category={...record,kind:'category',code:' category ',name:' Nội thất ',description:' Mô tả ',position:1,active:false,parent_id:'parent',value_kind:null,unit:null,unit_family:null};
 const r={...read,target:{id:'a',kind:'category',revision:4}};
 const intent=captureReferenceSave(r,current,category,false,false);
 const ack={...category,code:'category',name:'Nội thất',description:'Mô tả',revision:5};
 assert.equal(categorySaveAcknowledged(intent,ack),true);
 assert.equal(categorySaveReadback(intent,ack,{...ack,ever_used:true}),true);
 for(const change of [{id:'b'},{kind:'definition'},{revision:6},{revision:4},{active:true},{parent_id:null},{code:'new'},{name:'Other'},{description:'Other'},{position:2},{value_kind:'text'},{unit:'mm'},{target_kind:'pack'},{quantity:2},{ever_used:undefined}]){
  assert.equal(categorySaveAcknowledged(intent,{...ack,...change}),false);
  assert.equal(categorySaveReadback(intent,ack,{...ack,...change}),false);
  assert.equal(categorySaveReadback(intent,{...ack,...change},ack),false);
 }
 assert.equal(categorySaveReadback(intent,ack,null),false);
 assert.equal(categorySaveReadback(intent,ack,undefined),false);
});
