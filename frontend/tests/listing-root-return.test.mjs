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

const baselineFilters={category:'bench',material:'',maxPrice:null,sort:'relevant',q:'Noma'};
function withListingStorage(run){
 const data=new Map(),previous=globalThis.sessionStorage,realNow=Date.now;
 let now=10000000;
 globalThis.sessionStorage={setItem:(k,v)=>data.set(k,v),getItem:k=>data.get(k)??null,removeItem:k=>data.delete(k)};
 Date.now=()=>now;
 try{run({data,setNow:value=>{now=value}})}finally{
  Date.now=realNow;if(previous===undefined)delete globalThis.sessionStorage;else globalThis.sessionStorage=previous;
 }
}
test('listing auth context expires at the bounded TTL and refuses future timestamps',()=>{
 withListingStorage(({data,setNow})=>{
  storeListingReturn('/catalog',baselineFilters,1,6);
  setNow(10000000+15*60*1000);
  assert.deepEqual(takeListingReturn('/catalog')?.filters,baselineFilters);
  assert.equal(data.size,0);
  setNow(10000000);storeListingReturn('/catalog',baselineFilters,1,6);
  setNow(10000000+15*60*1000+1);
  assert.equal(takeListingReturn('/catalog'),undefined);
  assert.equal(data.size,0,'expired matching intent is consumed rather than restored later');
  setNow(10000000);storeListingReturn('/catalog',baselineFilters,1,6);
  setNow(9999999);
  assert.equal(takeListingReturn('/catalog'),undefined);
  assert.equal(data.size,0,'future matching intent is also discarded');
 });
});
test('listing return rejects unbounded page/filter inputs while preserving inclusive valid limits',()=>{
 withListingStorage(({data})=>{
  storeListingReturn('/catalog',baselineFilters,100,1200);
  assert.equal(takeListingReturn('/catalog')?.pages,100);
  const invalid=[
   [baselineFilters,0,6],[baselineFilters,101,6],[baselineFilters,1.5,6],[baselineFilters,1,5],[baselineFilters,1,1201],
   [{...baselineFilters,category:'c'.repeat(121)},1,6],[{...baselineFilters,material:'m'.repeat(121)},1,6],
   [{...baselineFilters,q:'q'.repeat(1001)},1,6],[{...baselineFilters,maxPrice:-1},1,6],
   [{...baselineFilters,maxPrice:Infinity},1,6],[{...baselineFilters,sort:'unknown'},1,6]
  ];
  for(const [filters,pages,limit] of invalid){
   data.clear();storeListingReturn('/catalog',filters,pages,limit);
   assert.equal(data.size,0);assert.equal(takeListingReturn('/catalog'),undefined);
  }
  storeListingReturn('/catalog',{...baselineFilters,category:'c'.repeat(120),material:'m'.repeat(120),q:'q'.repeat(1000),maxPrice:0},1,6);
  assert.equal(takeListingReturn('/catalog')?.filters.maxPrice,0);
 });
});
test('corrupted matching listing snapshot is discarded; storage unavailability remains recoverable',()=>{
 withListingStorage(({data})=>{
  storeListingReturn('/catalog',baselineFilters,1,6);
  const [key,raw]=[...data.entries()][0],saved=JSON.parse(raw);
  data.set(key,JSON.stringify({...saved,filters:{...saved.filters,sort:'bad'}}));
  assert.equal(takeListingReturn('/catalog'),undefined);
  assert.equal(data.size,0);
  data.set(key,'not json');
  assert.equal(takeListingReturn('/catalog'),undefined);
  globalThis.sessionStorage={setItem:()=>{throw Error('unavailable')},getItem:()=>{throw Error('unavailable')}};
  assert.doesNotThrow(()=>storeListingReturn('/catalog',baselineFilters,1,6));
  assert.equal(takeListingReturn('/catalog'),undefined);
 });
});
