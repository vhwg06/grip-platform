import assert from 'node:assert/strict';
import test from 'node:test';
import {get} from 'svelte/store';
import {purchaseContext,ordinaryCartEditAllowed,assertOrdinaryCartEditable,guardOrdinaryCartEdit,HANDOFF_CART_LOCK_MESSAGE} from './purchase-context.ts';

const business={businessId:'business-fixture'};
const handoff={...business,handoffId:'quotation-fixture'};

test('ordinary personal and business-without-handoff carts remain editable',()=>{
 for(const context of [null,business]){
  let edits=0;
  assert.equal(ordinaryCartEditAllowed(context),true);
  assert.equal(guardOrdinaryCartEdit(context,()=>{edits++;return 'result'}),'result');
  assert.equal(edits,1);
 }
});

test('accepted handoff rejects ordinary add, quantity and remove callbacks without mutation',()=>{
 for(const operation of ['add','quantity','remove']){
  const changes=[];
  assert.equal(ordinaryCartEditAllowed(handoff),false);
  assert.throws(()=>guardOrdinaryCartEdit(handoff,()=>changes.push(operation)),
   error=>error.message===HANDOFF_CART_LOCK_MESSAGE);
  assert.deepEqual(changes,[]);
 }
 assert.throws(()=>assertOrdinaryCartEditable(handoff),
  error=>error.message===HANDOFF_CART_LOCK_MESSAGE);
});

test('shared context store is consulted at edit time, not a previous unlocked snapshot',()=>{
 const original=get(purchaseContext);
 const changes=[];
 try{
  purchaseContext.set(null);
  guardOrdinaryCartEdit(get(purchaseContext),()=>changes.push('before'));
  purchaseContext.set(handoff);
  assert.throws(()=>guardOrdinaryCartEdit(get(purchaseContext),()=>changes.push('late')),
   error=>error.message===HANDOFF_CART_LOCK_MESSAGE);
  purchaseContext.set(business);
  guardOrdinaryCartEdit(get(purchaseContext),()=>changes.push('after'));
  assert.deepEqual(changes,['before','after']);
 }finally{purchaseContext.set(original);}
});

test('ordinary edit errors remain visible to the original caller',()=>{
 assert.throws(()=>guardOrdinaryCartEdit(null,()=>{throw Error('ordinary failure')}),
  /ordinary failure/);
});
