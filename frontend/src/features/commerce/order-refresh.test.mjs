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

const groupView=(...states)=>({groups:states.map((status,i)=>({id:'group-'+i,status,slot:'2027-01-10',reschedule_slots:[]})),history:[]});
const refresh=(current,groups)=>refreshOrderDetail({detail:async()=>current,fulfillment:async()=>groups},'order');

test('cancelled or delivered status cannot be published with contradictory active groups',async()=>{
 await assert.rejects(refresh({...order,status:'cancelled'},groupView('cancelled','preparing')),/vừa thay đổi/);
 await assert.rejects(refresh({...order,status:'delivered'},groupView('completed','ready')),/vừa thay đổi/);
 await assert.rejects(refresh({...order,status:'delivered'},groupView('completed','in_transit')),/vừa thay đổi/);
});

test('split order remains active until all groups complete or cancel; canonical terminal projection then valid',async()=>{
 const mixed=groupView('completed','preparing');
 assert.deepEqual((await refresh(order,mixed)).fulfillment,mixed);
 const terminal=groupView('completed','cancelled');
 await assert.rejects(refresh(order,terminal),/vừa thay đổi/);
 const delivered={...order,status:'delivered'};
 assert.deepEqual(await refresh(delivered,terminal),{order:delivered,fulfillment:terminal});
 const cancelled={...order,status:'cancelled'};
 const allCancelled=groupView('cancelled','cancelled');
 assert.deepEqual(await refresh(cancelled,allCancelled),{order:cancelled,fulfillment:allCancelled});
});

test('legacy order without fulfillment groups remains a canonical read, not fabricated group status',async()=>{
 const empty=groupView();const result=await refresh({...order,status:'delivered'},empty);
 assert.equal(result.order.status,'delivered');assert.deepEqual(result.fulfillment,{groups:[],history:[]});
});
