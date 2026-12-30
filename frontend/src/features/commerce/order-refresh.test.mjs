import test from 'node:test';
import assert from 'node:assert/strict';
import {refreshOrderDetail} from './order-refresh.ts';
const order={id:'order',status:'confirmed',can_cancel:false,can_return:false};
const fulfillment={groups:[{status:'in_transit',slot:'2026-12-28',reschedule_slots:[]}],history:[]};
test('refresh waits for both authoritative projections; no optimistic mutation',async()=>{
 let done=false;let finish;
 const wait=new Promise(resolve=>finish=resolve);
 const result=refreshOrderDetail({detail:()=>wait,fulfillment:async()=>fulfillment},'order').then(r=>{done=true;return r;});
 await Promise.resolve();assert.equal(done,false);
 finish(order);assert.deepEqual(await result,{order,fulfillment});
});
test('one failed or mismatched projection never yields a partial refresh',async()=>{
 await assert.rejects(refreshOrderDetail({detail:async()=>{throw Error('offline')},fulfillment:async()=>fulfillment},'order'),/offline/);
 await assert.rejects(refreshOrderDetail({detail:async()=>order,fulfillment:async()=>{throw Error('offline')}},'order'),/offline/);
 await assert.rejects(refreshOrderDetail({detail:async()=>({...order,id:'different'}),fulfillment:async()=>fulfillment},'order'),/đúng đơn hàng/);
});

test('mixed concurrent snapshots cannot reveal a stale cancellation action',async()=>{
 await assert.rejects(refreshOrderDetail({detail:async()=>({...order,status:'pending',can_cancel:true}),fulfillment:async()=>fulfillment},'order'),/vừa thay đổi/);
});
