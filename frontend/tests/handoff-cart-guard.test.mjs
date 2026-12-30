import assert from 'node:assert/strict';
import test from 'node:test';
import {cartReplacementSnapshot,handoffCartGate} from '../src/features/accountbiz/handoff-cart-guard.ts';

const cart=Object.freeze([
 Object.freeze({key:'fixture-variant-a',quantity:2,price:1000}),
 Object.freeze({key:'fixture-variant-b',quantity:1,price:2000})
]);

test('empty cart may accept handoff without replacement confirmation',()=>{
 assert.equal(handoffCartGate([],0,null),'ready');
});

test('nonempty cart requires exact observed replacement confirmation',()=>{
 const snapshot=cartReplacementSnapshot(cart);
 assert.equal(handoffCartGate(cart,0,null),'confirm');
 assert.equal(handoffCartGate(cart.map(line=>({...line})),0,snapshot),'ready');
});

test('any new selection, quantity or price requires reconfirmation after asynchronous read',()=>{
 const snapshot=cartReplacementSnapshot(cart);
 for(const changed of [
  [...cart,{key:'new-line',quantity:1,price:500}],
  [cart[0]],
  [{...cart[0],quantity:3},cart[1]],
  [{...cart[0],price:1500},cart[1]],
  [{...cart[0],key:'new-configuration'},cart[1]]
 ]){
  assert.equal(handoffCartGate(changed,0,snapshot),'confirm');
 }
 assert.equal(handoffCartGate(cart,0,snapshot),'ready');
});

test('unresolved Add always blocks handoff, even empty cart or matching confirmation',()=>{
 assert.equal(handoffCartGate([],1,null),'pending');
 assert.equal(handoffCartGate(cart,1,cartReplacementSnapshot(cart)),'pending');
 assert.equal(handoffCartGate(cart,2,null),'pending');
});

test('cleared confirmation is not reusable if a later cart is nonempty',()=>{
 const original=cartReplacementSnapshot(cart);
 assert.equal(handoffCartGate(cart,0,original),'ready');
 assert.equal(handoffCartGate(cart,0,null),'confirm');
 assert.equal(handoffCartGate([],0,original),'ready');
});
