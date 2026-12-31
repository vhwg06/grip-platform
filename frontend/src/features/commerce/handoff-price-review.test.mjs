import assert from 'node:assert/strict';
import test from 'node:test';
import {handoffUnitPriceChanges} from './handoff-price-review.ts';

const old=(product_id,variant_id,quoted_unit_price_vnd,quantity=1)=>({product_id,variant_id,quoted_unit_price_vnd,quantity});
const current=(product_id,variant_id,unit_price_vnd,quantity=1)=>({product_id,variant_id,unit_price_vnd,quantity,name:product_id,variant_label:variant_id});
const a=Object.freeze(old('a','v',100)),b=Object.freeze(old('b','v',200));
const aNow=Object.freeze(current('a','v',120)),bNow=Object.freeze(current('b','v',180));
const snap=(quoted=[a,b],lines=[aNow,bNow])=>({handoff:{revalidation_required:true,lines:quoted,quoted_total_vnd:300},lines,total_vnd:300});
const key=(p,v)=>JSON.stringify([p,v]);

test('offsetting per-selection price changes remain visible even when quoted/current totals coincide',()=>{
 const snapshot=Object.freeze(snap(Object.freeze([a,b]),Object.freeze([bNow,aNow])));
 assert.deepEqual(handoffUnitPriceChanges(snapshot,true),[
  {key:key('b','v'),name:'b',variantLabel:'v',quotedUnitVnd:200,currentUnitVnd:180},
  {key:key('a','v'),name:'a',variantLabel:'v',quotedUnitVnd:100,currentUnitVnd:120}
 ]);
 assert.equal(snapshot.handoff.quoted_total_vnd,snapshot.total_vnd);
 assert.equal(a.quoted_unit_price_vnd,100);
});

test('exact unchanged selection price is omitted and genuine zero prices remain valid',()=>{
 const changes=handoffUnitPriceChanges(snap([old('a','v',0,2),b],[current('a','v',20,2),current('b','v',200)]),true);
 assert.deepEqual(changes,[{key:key('a','v'),name:'a',variantLabel:'v',quotedUnitVnd:0,currentUnitVnd:20}]);
 assert.deepEqual(handoffUnitPriceChanges(snap([a],[current('a','v',0)]),true),[
  {key:key('a','v'),name:'a',variantLabel:'v',quotedUnitVnd:100,currentUnitVnd:0}
 ]);
 assert.deepEqual(handoffUnitPriceChanges(snap([a,b],[current('a','v',100),current('b','v',200)]),true),[]);
});

test('same product distinct exact variants match independently, never by first product',()=>{
 const quoted=[old('a','v1',100),old('a','v2',200)];
 const lines=[current('a','v2',215),current('a','v1',100)];
 assert.deepEqual(handoffUnitPriceChanges(snap(quoted,lines),true),[
  {key:key('a','v2'),name:'a',variantLabel:'v2',quotedUnitVnd:200,currentUnitVnd:215}
 ]);
});

test('duplicate, missing, extra, wrong identity or quantity yields no inferred comparisons',()=>{
 for(const snapshot of [
  snap([a,a]),snap([a,b],[aNow,aNow]),snap([a],[aNow,bNow]),
  snap([a,b],[aNow]),snap([a,b],[aNow,current('b','wrong',180)]),
  snap([a,b],[aNow,current('b','v',180,2)]),snap([old('a','v',100,2),b],[aNow,bNow]),
  snap([a,b],[aNow,current('b','v',180,0)]),snap([old('a','v',100,true),b]),
  snap([old('', 'v',100),b]),snap([a,b],[aNow,current('b',' ',180)]),
  snap([a,b],[aNow,{...bNow,name:''}]),snap([a,b],[aNow,{...bNow,variant_label:null}]),
  snap([a,b],[aNow,null]),snap([a,null])
 ])assert.equal(handoffUnitPriceChanges(snapshot,true),undefined);
});

test('invalid, fractional, string, negative, missing and unsafe money values fail closed',()=>{
 for(const value of [undefined,null,NaN,Infinity,-1,1.5,'100',true,Number.MAX_SAFE_INTEGER+1]){
  assert.equal(handoffUnitPriceChanges(snap([old('a','v',value),b]),true),undefined);
  assert.equal(handoffUnitPriceChanges(snap([a,b],[current('a','v',value),bNow]),true),undefined);
 }
});

test('missing legacy provenance, non-revalidation or unbound quote retains generic review only',()=>{
 assert.equal(handoffUnitPriceChanges(undefined,true),undefined);
 assert.equal(handoffUnitPriceChanges(null,true),undefined);
 assert.equal(handoffUnitPriceChanges({...snap(),handoff:null},true),undefined);
 assert.equal(handoffUnitPriceChanges({...snap(),handoff:{revalidation_required:true}},true),undefined);
 assert.equal(handoffUnitPriceChanges({...snap(),handoff:{revalidation_required:false,lines:[a,b]}},true),undefined);
 assert.equal(handoffUnitPriceChanges(snap(),false),undefined);
 assert.equal(handoffUnitPriceChanges(snap([],[]),true),undefined);
});
