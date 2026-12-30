import test from 'node:test';
import assert from 'node:assert/strict';
import {savedOfferTargets,savedOfferForSelection,fetchSavedOfferBatches,nextSavedOfferExpiry,unexpiredSavedOffers} from '../src/features/accountbiz/saved-offers.ts';
const products=[{id:'multi',price:100,defaultVariantId:'a',variants:[{id:'a',price_vnd:100},{id:'b',price_vnd:200}]},{id:'single',price:300,defaultVariantId:'one',variants:[{id:'one',price_vnd:300}]}];
const ref=(product_id,variant_id)=>({product_id,variant_id});
const offer=(base,effective)=>({base,effective,name:'Automatic'});

test('Saved offer targets are deduplicated exact current variants, never stale or unresolved model-only choices',()=>{
 assert.deepEqual(savedOfferTargets([ref('multi','b'),ref('multi','b'),ref('multi','stale'),ref('multi',''),ref('single',''),ref('single','one'),ref('missing','a')],products),[ref('multi','b'),ref('single','one')]);
});
test('Only matching exact saved offer and canonical base price can be displayed',()=>{
 const offers=new Map([['multi|a',offer(100,90)],['multi|b',offer(200,150)],['single|one',offer(300,250)]]);
 assert.deepEqual(savedOfferForSelection(ref('multi','b'),products[0],offers),offer(200,150));
 assert.equal(savedOfferForSelection(ref('multi',''),products[0],offers),undefined);
 assert.equal(savedOfferForSelection(ref('multi','stale'),products[0],offers),undefined);
 assert.deepEqual(savedOfferForSelection(ref('single',''),products[1],offers),offer(300,250));
 assert.equal(savedOfferForSelection(ref('multi','b'),products[0],new Map([['multi|b',offer(210,150)]])),undefined);
 assert.equal(savedOfferForSelection(ref('multi','b'),products[0],new Map([['multi|b',offer(200,-1)]])),undefined);
 assert.equal(savedOfferForSelection(ref('multi','b'),products[0],new Map([['multi|b',{...offer(200,150),validUntil:'2025-01-01T00:00:00Z'}]]),Date.parse('2025-01-01T00:00:00Z')),undefined);
});
test('Saved offer batches stay within public limit and failed or unsolicited results never become offers',async()=>{
 const targets=Array.from({length:205},(_,i)=>ref('p'+i,'v')),sizes=[],controller=new AbortController();
 const result=await fetchSavedOfferBatches(targets,async(batch,signal)=>{assert.equal(signal,controller.signal);sizes.push(batch.length);if(sizes.length===2)throw Error('optional failure');return new Map([...batch.map(i=>[i.product_id+'|'+i.variant_id,offer(100,90)]),['unexpected|v',offer(10,5)]])},controller.signal);
 assert.deepEqual(sizes,[100,100,5]);assert.equal(result.size,105);assert.equal(result.has('p100|v'),false);assert.equal(result.has('unexpected|v'),false);
});
test('Aborted offer reads never publish partial results or request later batches',async()=>{
 const controller=new AbortController(),calls=[];const targets=Array.from({length:101},(_,i)=>ref('p'+i,'v'));
 const result=await fetchSavedOfferBatches(targets,async(batch)=>{calls.push(batch.length);controller.abort();return new Map([['p0|v',offer(100,90)]])},controller.signal);
 assert.deepEqual(calls,[100]);assert.equal(result.size,0);
});

test('Only authoritative expiry timestamps drive optional offer removal',()=>{
 const now=Date.parse('2025-01-01T00:00:00Z'),offers=new Map([['open',offer(100,90)],['soon',{...offer(100,80),validUntil:'2025-01-01T00:00:01Z'}],['late',{...offer(100,70),validUntil:'2025-01-01T00:00:02Z'}],['invalid',{...offer(100,60),validUntil:'invalid'}]]);
 assert.equal(nextSavedOfferExpiry(offers,now),now+1000);
 assert.deepEqual([...unexpiredSavedOffers(offers,now+1000).keys()],['open','late']);
 assert.equal(nextSavedOfferExpiry(offers,now+2000),undefined);
});
