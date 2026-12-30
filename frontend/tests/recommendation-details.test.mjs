import test from 'node:test';
import assert from 'node:assert/strict';
import {recommendationDetails} from '../src/features/storefront/recommendation-details.ts';

test('recommendation details retain actual curation reason and product evidence',()=>{
 assert.deepEqual(recommendationDetails({reason:'Phù hợp góc đọc',description:'Vải dệt · chân gỗ'}),['Phù hợp góc đọc','Vải dệt · chân gỗ']);
 assert.deepEqual(recommendationDetails({reason:' Vải dệt ',description:'Vải dệt'}),['Vải dệt']);
 assert.deepEqual(recommendationDetails({description:'Gỗ · chân thấp'}),['Gỗ · chân thấp']);
 assert.deepEqual(recommendationDetails({reason:'Cùng danh mục',description:'  '}),['Cùng danh mục']);
 assert.deepEqual(recommendationDetails({reason:'  ',description:''}),[]);
});
