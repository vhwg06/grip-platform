import test from 'node:test';
import assert from 'node:assert/strict';
import {storeListingReturn,takeListingReturn} from '../src/features/storefront/listing-return.ts';
test('catalog root aliases preserve exact filtered page count on one canonical, bounded, single-use return',()=>{
 const data=new Map(),previous=globalThis.sessionStorage;
 globalThis.sessionStorage={setItem:(k,v)=>data.set(k,v),getItem:k=>data.get(k)??null,removeItem:k=>data.delete(k)};
 try{
  const f={category:'bench',material:'Vải dệt',maxPrice:1230000,sort:'price-asc',q:''};
  for(const [bare,canonical] of [['','/catalog'],['/','/catalog'],['/?category=bench','/catalog?category=bench'],['/search?q=Noma','/search?q=Noma']]){
    storeListingReturn(bare,f,2,18);
    assert.equal(takeListingReturn('/collections'),undefined);
    const restored=takeListingReturn(canonical);assert.equal(restored?.path,canonical);assert.deepEqual(restored?.filters,f);assert.equal(restored?.pages,2);assert.equal(restored?.limit,18);
    assert.equal(takeListingReturn(canonical),undefined);
  }
 }finally{if(previous===undefined)delete globalThis.sessionStorage;else globalThis.sessionStorage=previous}
});
