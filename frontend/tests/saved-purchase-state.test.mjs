import test from 'node:test';
import assert from 'node:assert/strict';
import {savedPurchaseState} from '../src/features/accountbiz/saved-purchase-state.ts';

test('Exact saved variants distinguish stale, observed unavailable and eligible-to-attempt',()=>{
 const product={defaultVariantId:'a',variants:[{id:'a',available:false},{id:'b',available:true},{id:'c'}]};
 assert.equal(savedPurchaseState(product,'missing'),'missing');
 assert.equal(savedPurchaseState(product,'a'),'unavailable');
 assert.equal(savedPurchaseState(product,'b'),'can-attempt');
 assert.equal(savedPurchaseState(product,'c'),'can-attempt');
 assert.equal(savedPurchaseState(undefined,'a'),'missing');
});
test('Model-only saved intent explains known unavailability or unresolved options without inferring unknown stock',()=>{
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[{id:'a',available:false}]},''),'unavailable');
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[{id:'a',available:false},{id:'b',available:false}]},''),'unavailable');
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[{id:'a',available:false},{id:'b'}]},''),'requires-options');
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[{id:'a',available:true},{id:'b',available:false}]},''),'requires-options');
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[{id:'a'}]},''),'can-attempt');
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[{id:'a',available:true}]},''),'can-attempt');
 assert.equal(savedPurchaseState({defaultVariantId:'other',variants:[{id:'a'}]},''),'requires-options');
 assert.equal(savedPurchaseState({defaultVariantId:'a',variants:[]},''),'missing');
});
