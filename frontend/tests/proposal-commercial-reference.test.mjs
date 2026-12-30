import assert from 'node:assert/strict';
import test from 'node:test';
import {proposalCommercialReference} from '../src/features/accountbiz/proposal-commercial-reference.ts';

test('shared version projects captured unit and merchandise line values',()=>{
 const pack={quantity:3,quoted_unit_price_vnd:120000,pack_details:{quantity:6}};
 const other={quantity:2,quoted_unit_price_vnd:50000};
 assert.deepEqual(proposalCommercialReference([pack,other]),{lines:[{unitVnd:120000,lineVnd:360000},{unitVnd:50000,lineVnd:100000}],merchandiseVnd:460000});
 assert.equal(pack.quantity,3); // selling packs, not individual pieces
});

test('previously shared and revised versions preserve their own price context',()=>{
 const old={quantity:2,quoted_unit_price_vnd:100000};
 const revised={quantity:2,quoted_unit_price_vnd:150000};
 assert.equal(proposalCommercialReference([old]).merchandiseVnd,200000);
 assert.equal(proposalCommercialReference([revised]).merchandiseVnd,300000);
 assert.equal(proposalCommercialReference([old]).merchandiseVnd,200000);
});

test('missing legacy price keeps available lines but omits misleading partial total',()=>{
 assert.deepEqual(proposalCommercialReference([{quantity:2},{quantity:1,quoted_unit_price_vnd:100000}]),{lines:[null,{unitVnd:100000,lineVnd:100000}],merchandiseVnd:null});
});

test('invalid money, quantity, or overflow never becomes a fabricated amount',()=>{
 for(const row of [{quantity:0,quoted_unit_price_vnd:100},{quantity:2,quoted_unit_price_vnd:-1},{quantity:2,quoted_unit_price_vnd:'100'},{quantity:2.5,quoted_unit_price_vnd:100},{quantity:2,quoted_unit_price_vnd:Number.MAX_SAFE_INTEGER}])
  assert.deepEqual(proposalCommercialReference([row]),{lines:[null],merchandiseVnd:null});
 const large={quantity:1,quoted_unit_price_vnd:Number.MAX_SAFE_INTEGER};
 assert.equal(proposalCommercialReference([large,large]).merchandiseVnd,null);
});

test('zero captured price is a known amount while empty proposal has no total',()=>{
 assert.deepEqual(proposalCommercialReference([{quantity:2,quoted_unit_price_vnd:0}]),{lines:[{unitVnd:0,lineVnd:0}],merchandiseVnd:0});
 assert.deepEqual(proposalCommercialReference([]),{lines:[],merchandiseVnd:null});
});
