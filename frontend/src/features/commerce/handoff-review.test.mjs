import test from 'node:test';
import assert from 'node:assert/strict';
import {handoffRevalidationAccepted,handoffReviewCanPlace,handoffReturnPath} from './handoff-review.ts';
const q=(id,required=true)=>({id,snapshot:{handoff:{revalidation_required:required}}});
test('only the same reviewed quote may use explicit handoff acknowledgement',()=>{
 assert.equal(handoffReviewCanPlace(q('a'),null),false);
 assert.equal(handoffRevalidationAccepted(q('a'),'a'),true);
 assert.equal(handoffReviewCanPlace(q('b'),'a'),false);
 assert.equal(handoffReviewCanPlace(q('a',false),null),true);
 assert.equal(handoffRevalidationAccepted(q('a',false),'a'),false);
 assert.equal(handoffReviewCanPlace(null,'a'),false);
});
test('recovery targets only internal business request paths',()=>{
 assert.equal(handoffReturnPath('/business/request/a-123'),'/business/request/a-123');
 assert.equal(handoffReturnPath('https://example.invalid'),'/business');
 assert.equal(handoffReturnPath('//example.invalid'),'/business');
 assert.equal(handoffReturnPath('/business/request/../other'),'/business');
});
