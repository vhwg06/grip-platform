import assert from 'node:assert/strict';
import test from 'node:test';
import {readAftersalesCaseIndex,readAftersalesCaseSource} from './aftersales-case-context.ts';

const ret={id:'return-a',order_id:'order-a',line_id:'line-a',status:'received'};
const support={id:'case-b',order_id:'order-b',line_id:'line-b',status:'received'};

test('existing case index is independent of unavailable full Order history',async()=>{
 let calls=[];
 const api={returns:async()=>{calls.push('returns');return [ret]},cases:async()=>{calls.push('cases');return [support]},list:async()=>assert.fail('unrelated history read')};
 assert.deepEqual(await readAftersalesCaseIndex(api),{returns:[ret],support:[support]});
 assert.deepEqual(calls,['returns','cases']);
});

test('failed case read does not become a misleading empty case index',async()=>{
 const error=new Error('case read unavailable');
 await assert.rejects(readAftersalesCaseIndex({returns:async()=>[ret],cases:async()=>{throw error}}),error);
});

test('case source reads exactly its returned Order reference',async()=>{
 const order={id:'order-b',items:[{line_id:'line-b',name:'Historical item'}]};
 let reads=[];
 assert.equal(await readAftersalesCaseSource(support.order_id,async id=>{reads.push(id);return order}),order);
 assert.deepEqual(reads,['order-b']);
});

test('missing or mismatched source never substitutes another Order',async()=>{
 await assert.rejects(readAftersalesCaseSource('',async()=>assert.fail('missing source lookup')));
 await assert.rejects(readAftersalesCaseSource('order-b',async()=>({id:'order-a'})),/đơn hàng nguồn/);
});

test('source read failure is separate from the already loaded existing case index',async()=>{
 const idx=await readAftersalesCaseIndex({returns:async()=>[ret],cases:async()=>[support]});
 const error=new Error('order unavailable');
 await assert.rejects(readAftersalesCaseSource(idx.support[0].order_id,async()=>{throw error}),error);
 assert.equal(idx.support[0].id,'case-b');assert.equal(idx.support[0].status,'received');
});
