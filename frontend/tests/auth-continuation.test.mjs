import test from 'node:test';
import assert from 'node:assert/strict';
import {runAuthContinuations,continuationNoticeMatches,createContinuationGuard} from '../src/features/accountbiz/auth-continuation.ts';

test('failed post-auth continuations are reported independently without replay or skipping later actions',async()=>{
 const calls=[];const back='/catalog?category=bench';
 const failed=await runAuthContinuations(back,[
  {kind:'saved-list',run:async path=>{calls.push(['saved-list',path]);throw Error('not confirmed')}},
  {kind:'cart-save',run:async path=>{calls.push(['cart-save',path]);}},
  {kind:'product-save',run:async path=>{calls.push(['product-save',path]);throw Error('not confirmed')}}
 ],()=>true);
 assert.deepEqual(calls,[['saved-list',back],['cart-save',back],['product-save',back]]);
 assert.deepEqual(failed,['saved-list','product-save']);
});
test('post-auth continuation stops when actor or route is no longer current',async()=>{
 let current=true;const calls=[];
 const failed=await runAuthContinuations('/cart',[
  {kind:'saved-list',run:async()=>{calls.push('saved-list');current=false}},
  {kind:'product-save',run:async()=>{calls.push('product-save')}}
 ],()=>current);
 assert.deepEqual(calls,['saved-list']);assert.deepEqual(failed,[]);
});
test('post-auth notice matches only the intended route and authenticated account',()=>{
 const notice={path:'/products/model',ownerId:'a',failed:['product-save']};
 assert.equal(continuationNoticeMatches(notice,'/products/model','a'),true);
 assert.equal(continuationNoticeMatches(notice,'/catalog','a'),false);
 assert.equal(continuationNoticeMatches(notice,'/products/model','b'),false);
 assert.equal(continuationNoticeMatches(notice,'/products/model',undefined),false);
});

test('the same latched guard reaches callback boundaries and invalidation cannot be undone',async()=>{
 let current=true;const guard=createContinuationGuard(()=>current),calls=[];
 const failed=await runAuthContinuations('/cart',[
  {kind:'saved-list',run:async(_back,check)=>{calls.push(['start',check()]);await Promise.resolve();guard.invalidate();current=true;if(check())calls.push('write')}},
  {kind:'product-save',run:async()=>{calls.push('next')}}
 ],guard.check);
 assert.deepEqual(calls,[['start',true]]);assert.deepEqual(failed,[]);assert.equal(guard.check(),false);
 const other=createContinuationGuard(()=>current);assert.equal(other.check(),true);current=false;assert.equal(other.check(),false);current=true;assert.equal(other.check(),false);
});
