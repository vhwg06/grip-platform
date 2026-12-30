import assert from 'node:assert/strict';
import test from 'node:test';
import {createPlacementReceiptHandoff} from './placement-receipt-handoff.ts';

const receipt=Object.freeze({id:'fixture-order',total_vnd:1000});

test('immediate matching acknowledged receipt is available once only',()=>{
 const handoff=createPlacementReceiptHandoff();
 handoff.remember(receipt,'fixture-actor');
 assert.strictEqual(handoff.take(receipt.id,'fixture-actor'),receipt);
 assert.equal(handoff.take(receipt.id,'fixture-actor'),null);
});

test('different actor cannot consume old placement handoff and mismatch discards cache',()=>{
 for(const actor of ['other-fixture-actor',null]){
  const handoff=createPlacementReceiptHandoff();
  handoff.remember(receipt,'fixture-actor');
  assert.equal(handoff.take(receipt.id,actor),null);
  assert.equal(handoff.take(receipt.id,'fixture-actor'),null);
 }
});

test('guest immediate display is not authorization for a later visit',()=>{
 const handoff=createPlacementReceiptHandoff();
 handoff.remember(receipt,null);
 assert.strictEqual(handoff.take(receipt.id,null),receipt);
 assert.equal(handoff.take(receipt.id,null),null);
});

test('different receipt route consumes no old receipt and discards pending handoff',()=>{
 const handoff=createPlacementReceiptHandoff();
 handoff.remember(receipt,'fixture-actor');
 assert.equal(handoff.take('different-fixture-order','fixture-actor'),null);
 assert.equal(handoff.take(receipt.id,'fixture-actor'),null);
});

test('route cleanup and independent component instances do not retain old receipt',()=>{
 const handoff=createPlacementReceiptHandoff(),another=createPlacementReceiptHandoff();
 handoff.remember(receipt,'fixture-actor');
 assert.equal(another.take(receipt.id,'fixture-actor'),null);
 handoff.clear();
 assert.equal(handoff.take(receipt.id,'fixture-actor'),null);
});

test('new placement handoff replaces previous pending response rather than merging',()=>{
 const handoff=createPlacementReceiptHandoff(),next={id:'fixture-next',total_vnd:2000};
 handoff.remember(receipt,'fixture-actor');
 handoff.remember(next,'fixture-actor');
 assert.strictEqual(handoff.take(next.id,'fixture-actor'),next);
 assert.equal(handoff.take(receipt.id,'fixture-actor'),null);
});
