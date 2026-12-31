import test from 'node:test';
import assert from 'node:assert/strict';
import {fixedSameVisit,fixedReadCurrent,fixedWriteCurrent,fixedIntent,fixedAckCurrent,fixedPostAckReadCurrent} from '../src/features/admin/fixedValueScope.ts';
const scope={id:'A',visit:1,read:2,revision:7};
const now={...scope,alive:true,readOnly:false};
test('fixed read binds exact model visit, sequence and parent revision',()=>{
 assert.equal(fixedReadCurrent(scope,now),true);
 for(const stale of [{id:'B'},{visit:3},{read:3},{revision:8},{alive:false}]){
  assert.equal(fixedReadCurrent(scope,{...now,...stale}),false);
 }
 assert.equal(fixedSameVisit(scope,{...now,visit:3}),false); // A -> B -> A
 assert.equal(fixedReadCurrent(scope,{...now,readOnly:true}),true);
 assert.equal(fixedWriteCurrent(scope,{...now,readOnly:true}),false);
});
test('fixed submission copies target, typed value and exact revision',()=>{
 const input={...scope},length={amount:20,unit:'cm'};
 const intent=fixedIntent(input,'definition-a',length);
 input.id='B';input.revision=8;length.amount=40;
 assert.deepEqual(intent,{scope,definitionId:'definition-a',value:{amount:20,unit:'cm'}});
 assert.equal(fixedIntent(scope,'flag',false).value,false);
 assert.equal(fixedIntent(scope,'text','finish').value,'finish');
});
test('only current expected fixed acknowledgement can update the editor',()=>{
 const intent=fixedIntent(scope,'definition-a','value'),ack={definition_id:'definition-a',revision:8};
 assert.equal(fixedAckCurrent(intent,now,ack),true);
 for(const stale of [{id:'B'},{visit:3},{read:3},{revision:8},{readOnly:true},{alive:false}]){
  assert.equal(fixedAckCurrent(intent,{...now,...stale},ack),false);
 }
 for(const wrong of [{...ack,revision:7},{...ack,revision:9},{...ack,definition_id:'other'},undefined,null]){
  assert.equal(fixedAckCurrent(intent,now,wrong),false);
 }
});
test('post-ack reload stays on original visit after parent revision advances exactly once',()=>{
 const intent=fixedIntent(scope,'definition-a','value'),refreshed={...now,revision:8};
 assert.equal(fixedPostAckReadCurrent(intent,refreshed),true);
 for(const stale of [{id:'B'},{visit:3},{read:3},{revision:7},{revision:9},{readOnly:true},{alive:false}]){
  assert.equal(fixedPostAckReadCurrent(intent,{...refreshed,...stale}),false);
 }
});
