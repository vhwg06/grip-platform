import test from 'node:test';
import assert from 'node:assert/strict';
import {exactProductProjection} from '../src/features/accountbiz/exact-product-projection.ts';

test('saved and review projections never substitute a different ProductModel with the requested slug',()=>{
 const correct={id:'original-model',slug:'published-original'};
 const alias={id:'other-model',slug:'original-model'};
 assert.equal(exactProductProjection('original-model',correct),correct);
 assert.equal(exactProductProjection('original-model',alias),undefined);
 assert.equal(exactProductProjection('ORIGINAL-MODEL',correct),undefined);
 assert.equal(exactProductProjection('',{id:''}),undefined);
});
