import test from 'node:test';
import assert from 'node:assert/strict';
import {moderateReviewOnce} from '../src/features/admin/review-moderation-flow.ts';

const intent={id:'review-a',state:'pending',action:'reject',reason:'spam'};
const statusOf=e=>e?.httpStatus;

test('only valid explicit moderation intent dispatches and requires exact response state and review identity',async()=>{
 const sent=[];
 const send=async command=>{sent.push(command);return {id:command.id,state:'rejected'}};
 assert.deepEqual(await moderateReviewOnce(intent,send,statusOf),{kind:'confirmed'});
 assert.deepEqual(sent,[{id:'review-a',action:'reject',reason:'spam'}]);
 assert.equal((await moderateReviewOnce({...intent,state:'published'},send,statusOf)).kind,'validation');
 assert.equal((await moderateReviewOnce({...intent,reason:''},send,statusOf)).kind,'validation');
 assert.equal((await moderateReviewOnce({...intent,id:''},send,statusOf)).kind,'validation');
 assert.equal(sent.length,1);
 assert.equal((await moderateReviewOnce(intent,async()=>({id:'other',state:'rejected'}),statusOf)).kind,'uncertain');
 assert.equal((await moderateReviewOnce(intent,async()=>({id:intent.id,state:'published'}),statusOf)).kind,'uncertain');
 assert.equal((await moderateReviewOnce(intent,async()=>undefined,statusOf)).kind,'uncertain');
});

test('approve omits reason and hide preserves supplied reason',async()=>{
 const sent=[];
 const send=async command=>{sent.push(command);return {id:command.id,state:command.action==='approve'?'published':'hidden'}};
 assert.equal((await moderateReviewOnce({...intent,action:'approve'},send,statusOf)).kind,'confirmed');
 assert.equal((await moderateReviewOnce({...intent,action:'hide',state:'published'},send,statusOf)).kind,'confirmed');
 assert.deepEqual(sent,[{id:'review-a',action:'approve',reason:null},{id:'review-a',action:'hide',reason:'spam'}]);
});

test('known validation preserves error; stale or uncertain outcome never repeats a write',async()=>{
 for(const [httpStatus,kind] of [[400,'validation'],[422,'validation'],[409,'stale'],[500,'uncertain'],[503,'uncertain'],[undefined,'uncertain']]){
  let count=0;
  const result=await moderateReviewOnce(intent,async()=>{count++;throw Object.assign(new Error('rejected request'),{httpStatus})},statusOf);
  assert.equal(result.kind,kind);
  assert.equal(count,1);
  if(kind==='validation')assert.equal(result.message,'rejected request');
 }
 let writes=0;
 const malformed=await moderateReviewOnce(intent,async()=>{writes++;throw new SyntaxError('malformed response')},statusOf);
 assert.equal(malformed.kind,'uncertain');
 assert.equal(writes,1);
});
