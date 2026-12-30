import test from 'node:test';
import assert from 'node:assert/strict';
import {appendCatalogPage,collectCatalogWindow} from '../src/features/storefront/catalog-page-continuation.ts';
const page=(ids,total,page,hasMore,revision='same:set')=>({items:ids.map(id=>({id})),total,page,hasMore,revision});

test('Catalog appends only adjacent, disjoint pages from the same public set and count',()=>{
 const first=page(['a','b'],5,1,true);
 assert.deepEqual(appendCatalogPage(first,page(['c','d'],5,2,true)),page(['a','b','c','d'],5,2,true));
 assert.deepEqual(appendCatalogPage(appendCatalogPage(first,page(['c','d'],5,2,true)),page(['e'],5,3,false)),page(['a','b','c','d','e'],5,3,false));
 assert.equal(appendCatalogPage(first,page(['c','d'],5,2,true,'changed:set')),undefined);
 assert.equal(appendCatalogPage(first,page(['c','d'],6,2,true)),undefined);
 assert.equal(appendCatalogPage({...first,revision:undefined},page(['c','d'],5,2,true)),undefined);
 assert.equal(appendCatalogPage(first,page(['b','c'],5,2,true)),undefined);
 assert.equal(appendCatalogPage(first,page(['e'],5,3,false)),undefined);
 assert.equal(appendCatalogPage(first,page(['c'],5,2,false)),undefined);
 assert.equal(appendCatalogPage(first,page([],5,2,true)),undefined);
});
test('Restored/full Catalog window stops at detected change instead of exposing a mixed result',async()=>{
 const calls=[];const first=page(['a','b'],4,1,true),changed=page(['c','d'],4,2,false,'changed:set');
 const result=await collectCatalogWindow(async n=>{calls.push(n);return n===1?first:changed},10);
 assert.equal(result,undefined);assert.deepEqual(calls,[1,2]);
 const coherent=await collectCatalogWindow(async n=>n===1?first:page(['c','d'],4,2,false),2);
 assert.deepEqual(coherent,page(['a','b','c','d'],4,2,false));
 assert.deepEqual(await collectCatalogWindow(async()=>page([],0,1,false),1),page([],0,1,false));
 assert.equal(await collectCatalogWindow(async()=>page(['a','a'],2,1,false),1),undefined);
});
