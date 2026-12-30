import assert from 'node:assert/strict';
import test from 'node:test';
import {addressWriteThenRefresh} from '../src/features/accountbiz/address-write-refresh.ts';

test('unacknowledged address write preserves its error without claiming success or refreshing',async()=>{
 const trace=[],failure=Error('transport outcome unknown');
 const result=await addressWriteThenRefresh(async()=>{trace.push('write');throw failure},
  async()=>{trace.push('refresh');return []},()=>trace.push('written'));
 assert.deepEqual(trace,['write']);
 assert.deepEqual(result,{status:'write-unconfirmed',error:failure});
});

test('acknowledged write precedes publication of canonical address list',async()=>{
 const trace=[],canonical=[{id:'fixture-address',primary:true}];
 const result=await addressWriteThenRefresh(async()=>{trace.push('write');return {id:'fixture-address'}},
  async()=>{trace.push('refresh');return canonical},()=>trace.push('written'));
 assert.deepEqual(trace,['write','written','refresh']);
 assert.deepEqual(result,{status:'written',data:canonical});
});

test('post-write refresh failure is not mistaken for failed creation and never retries write',async()=>{
 const trace=[],failure=Error('read unavailable');
 const result=await addressWriteThenRefresh(async()=>{trace.push('create');return {id:'fixture-address'}},
  async()=>{trace.push('refresh');throw failure},()=>trace.push('written'));
 assert.deepEqual(trace,['create','written','refresh']);
 assert.deepEqual(result,{status:'written-refresh-failed',error:failure});
 // A later explicit read retry need not invoke the original write.
 const retry=async()=>{trace.push('read retry');return [{id:'fixture-address'}]};
 assert.deepEqual(await retry(),[{id:'fixture-address'}]);
 assert.deepEqual(trace,['create','written','refresh','read retry']);
});

test('delete acknowledgement with no response body is a successful write',async()=>{
 const trace=[];
 const result=await addressWriteThenRefresh(async()=>{trace.push('delete')},
  async()=>[],()=>trace.push('written'));
 assert.deepEqual(trace,['delete','written']);
 assert.deepEqual(result,{status:'written',data:[]});
});

test('while canonical refresh is pending, write acknowledgement is already known',async()=>{
 let resolve,signalRefresh;
 const pending=new Promise(ok=>{resolve=ok});
 const reachedRefresh=new Promise(ok=>{signalRefresh=ok});
 const trace=[];
 const result=addressWriteThenRefresh(async()=>{trace.push('write')},
  async()=>{trace.push('refresh');signalRefresh();return pending},()=>trace.push('written'));
 await reachedRefresh;
 assert.deepEqual(trace,['write','written','refresh']);
 resolve([{id:'canonical-default',primary:true}]);
 assert.deepEqual(await result,{status:'written',data:[{id:'canonical-default',primary:true}]});
});
