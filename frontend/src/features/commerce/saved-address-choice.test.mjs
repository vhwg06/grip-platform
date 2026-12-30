import assert from 'node:assert/strict';
import test from 'node:test';
import {savedAddressNeedsConfirmation,savedAddressChoicePending} from './saved-address-choice.ts';

const saved={address:'Saved address',contact:'Saved recipient'};

test('blank buyer draft can copy account address without replacement confirmation',()=>{
 const draft={delivery_address:'',recipient:''};
 assert.equal(savedAddressNeedsConfirmation(draft,saved),false);
 assert.equal(savedAddressNeedsConfirmation({delivery_address:'  ',recipient:'  '},saved),false);
});

test('matching saved entry needs no confirmation and does not change draft',()=>{
 const draft=Object.freeze({delivery_address:saved.address,recipient:saved.contact});
 assert.equal(savedAddressNeedsConfirmation(draft,saved),false);
 assert.equal(draft.delivery_address,saved.address);
 assert.equal(draft.recipient,saved.contact);
});

test('existing address or recipient difference needs explicit replacement even if other field is blank',()=>{
 for(const draft of [
  {delivery_address:'Different address',recipient:saved.contact},
  {delivery_address:saved.address,recipient:'Different recipient'},
  {delivery_address:'Different address',recipient:''},
  {delivery_address:'',recipient:'Different recipient'}
 ]){
  assert.equal(savedAddressNeedsConfirmation(draft,saved),true);
 }
});

test('unresolved saved choice blocks delivery or not-yet-selected fulfillment',()=>{
 assert.equal(savedAddressChoicePending('fixture-saved-b','delivery'),true);
 assert.equal(savedAddressChoicePending('fixture-saved-b',''),true);
});

test('resolved choice or pickup has no unresolved delivery-address requirement',()=>{
 assert.equal(savedAddressChoicePending('','delivery'),false);
 assert.equal(savedAddressChoicePending('',''),false);
 assert.equal(savedAddressChoicePending('fixture-saved-b','pickup'),false);
});
