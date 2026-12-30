import assert from 'node:assert/strict';
import test from 'node:test';
import {resolveProposalDestination} from '../src/features/accountbiz/proposal-destination.ts';

const id='product-a';
const active=()=>true;

test('resolve only the clicked canonical product ID with public detail readiness',async()=>{
 let calls=0;
 const r=await resolveProposalDestination(id,async(ids,withDetail)=>{
  calls++;assert.deepEqual(ids,[id]);assert.equal(withDetail,true);
  return [{id,slug:'oak chair'}];
 },active);
 assert.equal(calls,1);assert.deepEqual(r,{status:'available',href:'#/products/oak%20chair'});
});

test('missing public projection or wrong historical ID never invents a PDP',async()=>{
 for(const rows of [[],[{id:'other',slug:id}],[{id,slug:''}],[{id,slug:'  '}],[{id,slug:'one'},{id,slug:'two'}]])
  assert.deepEqual(await resolveProposalDestination(id,async()=>rows,active),{status:'unavailable'});
});

test('a missing reference or stale view starts no reads',async()=>{
 const read=async()=>assert.fail('unexpected read');
 assert.deepEqual(await resolveProposalDestination('',read,active),{status:'unavailable'});
 assert.deepEqual(await resolveProposalDestination(id,read,()=>false),{status:'stale'});
});

test('late public product response cannot navigate from a different request',async()=>{
 let current=true,resolve;
 const pending=resolveProposalDestination(id,()=>new Promise(r=>{resolve=r}),()=>current);
 current=false;resolve([{id,slug:'chair'}]);
 assert.deepEqual(await pending,{status:'stale'});
});

test('public read errors are retryable failures, not unavailable products',async()=>{
 const e=new Error('temporary read error');
 await assert.rejects(resolveProposalDestination(id,async()=>{throw e},active),e);
});

test('late read failure does not replace a different view with error',async()=>{
 let current=true,reject;
 const pending=resolveProposalDestination(id,()=>new Promise((_,r)=>{reject=r}),()=>current);
 current=false;reject(new Error('late'));
 assert.deepEqual(await pending,{status:'stale'});
});
