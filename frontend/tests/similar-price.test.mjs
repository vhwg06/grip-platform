import test from 'node:test';
import assert from 'node:assert/strict';
import {validatedStartingPrice,similarPriceDisplay} from '../src/features/storefront/similar-price.ts';

test('Similar products use authoritative minimum without replacing default price',()=>{
 assert.equal(validatedStartingPrice(120000,180000,3),120000);
 assert.deepEqual(similarPriceDisplay(180000,120000,3),{amount:120000,kind:'starting'});
 assert.deepEqual(similarPriceDisplay(180000,180000,3),{amount:180000,kind:'starting'});
 assert.deepEqual(similarPriceDisplay(180000,180000,1),{amount:180000,kind:'exact'});
});
test('Missing or inconsistent starting prices never label the default as an authoritative minimum',()=>{
 for(const value of [undefined,null,0,-1,180001,120000.5,'120000'])assert.deepEqual(similarPriceDisplay(180000,value,3),{amount:180000,kind:'default'});
 assert.deepEqual(similarPriceDisplay(180000,120000,1),{amount:180000,kind:'exact'});
 assert.equal(validatedStartingPrice(120000,180000,0),undefined);
});
