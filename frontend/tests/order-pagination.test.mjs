import test from 'node:test';
import assert from 'node:assert/strict';
import {createOrderHistoryPager,emptyOrderHistory,mergeOrderPage,orderPagePath,RECENT_ORDER_SIZE,ORDER_PAGE_SIZE} from '../src/features/commerce/order-pagination.ts';
const row=id=>({id});
const page=(ids,next_cursor)=>({orders:ids.map(row),next_cursor});
const deferred=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
test('bounded paths preserve opaque cursor as data',()=>{
 assert.equal(orderPagePath(RECENT_ORDER_SIZE),'/orders/page?limit=2');
 const opaque='opaque+/_=&?';
 const next=new URL(orderPagePath(ORDER_PAGE_SIZE,opaque),'https://example.invalid');
 assert.equal(next.searchParams.get('limit'),'10');
 assert.equal(next.searchParams.get('cursor'),opaque);
});
test('incremental append keeps order and deduplicates overlap, no fabricated total',()=>{
 const a=mergeOrderPage([],page(['10','9','8'],'next'),null,3);
 assert.deepEqual(a,{orders:[row('10'),row('9'),row('8')],nextCursor:'next'});
 const b=mergeOrderPage(a.orders,page(['8','7','6'],null),'next',3);
 assert.deepEqual(b.orders.map(x=>x.id),['10','9','8','7','6']);
 assert.equal(b.nextCursor,null);
 assert.throws(()=>mergeOrderPage(a.orders,page(['7'],'next'),'next',3));
 assert.throws(()=>mergeOrderPage(a.orders,page([],'next2'),'next',3));
 assert.throws(()=>mergeOrderPage([],page(['a','b','c','d'],null),null,3));
});
test('more failure preserves last successful rows and exact retry cursor, one inflight call',async()=>{
 let state=emptyOrderHistory();const calls=[],wait=deferred();let attempts=0;
 const pager=createOrderHistoryPager(x=>state=x,3);
 await pager.start(cursor=>{calls.push(cursor);if(cursor===null)return Promise.resolve(page(['a','b','c'],'c1'));attempts++;if(attempts===1)return wait.promise;return Promise.resolve(page(['c','d','e'],null))});
 assert.deepEqual(calls,[null]);assert.equal(state.nextCursor,'c1');
 const failed=pager.more();void pager.more();assert.equal(state.morePending,true);assert.deepEqual(calls,[null,'c1']);
 wait.reject(Error('dummy unavailable'));await failed;
 assert.deepEqual(state.orders.map(x=>x.id),['a','b','c']);assert.equal(state.nextCursor,'c1');assert.equal(state.moreError,'dummy unavailable');assert.equal(state.morePending,false);
 await pager.more();assert.deepEqual(calls,[null,'c1','c1']);assert.deepEqual(state.orders.map(x=>x.id),['a','b','c','d','e']);assert.equal(state.moreError,'');assert.equal(state.nextCursor,null);
 await pager.more();assert.equal(calls.length,3);
});
test('initial rejection can retry first page, route/scope change discards stale completion',async()=>{
 let state=emptyOrderHistory();const pager=createOrderHistoryPager(x=>state=x,2);
 await pager.start(async()=>{throw Error('dummy initial failure')});
 assert.equal(state.initialError,'dummy initial failure');assert.equal(state.initialPending,false);assert.deepEqual(state.orders,[]);
 const old=deferred(),inflight=pager.start(()=>old.promise);assert.equal(state.initialPending,true);
 await pager.start(async()=>page(['current'],'next'));old.resolve(page(['old'],null));await inflight;
 assert.deepEqual(state.orders,[row('current')]);assert.equal(state.nextCursor,'next');
 const more=deferred();
 await pager.start(cursor=>cursor===null?Promise.resolve(page(['new'],'n')):more.promise);
 const request=pager.more();pager.clear();more.resolve(page(['stale'],null));await request;
 assert.deepEqual(state,emptyOrderHistory());
});
