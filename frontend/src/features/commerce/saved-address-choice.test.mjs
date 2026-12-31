import assert from 'node:assert/strict';
import test from 'node:test';
import {savedAddressNeedsConfirmation,savedAddressChoicePending,createCheckoutDeliveryIntent,copySavedDeliveryAddress,uniqueSavedDeliveryAddress} from './saved-address-choice.ts';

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

const blank=()=>({delivery_address:'',recipient:''});
const home=Object.freeze({id:'home',primary:true,address:'Synthetic A',contact:'Recipient A'});
const changed=Object.freeze({id:'changed',primary:true,address:'Synthetic B',contact:'Recipient B'});
const pick=(intent,draft=blank(),method='delivery',viewer='actor-a',owner='actor-a',entries=[home])=>
 intent.defaultCandidate(draft,method,viewer,owner,entries);

test('untouched delivery fields accept one current-owner valid default, including unselected method',()=>{
 const intent=createCheckoutDeliveryIntent(blank());
 assert.equal(pick(intent),home);
 assert.equal(pick(intent,blank(),''),home);
 // Inquiry does not consume intent; the actual automatic copy explicitly claims it.
 intent.claim();
 intent.observe({delivery_address:home.address,recipient:home.contact});
 assert.equal(pick(intent,blank(),'delivery','actor-a','actor-a',[changed]),undefined);
 assert.equal(home.address,'Synthetic A');
});

test('manual address, recipient or whitespace edits remain owned after both fields are cleared and default changes',()=>{
 for(const entered of [
  {delivery_address:'Temporary address',recipient:''},
  {delivery_address:'',recipient:'Temporary recipient'},
  {delivery_address:' ',recipient:''}
 ]){
  const intent=createCheckoutDeliveryIntent(blank());
  intent.observe(entered);
  intent.observe(blank());
  // Route remount, repeat address read, actor change or a new preferred entry cannot reset intent.
  assert.equal(pick(intent,blank(),'delivery','actor-a','actor-a',[changed]),undefined);
  assert.equal(pick(intent,blank(),'delivery','actor-b','actor-b',[changed]),undefined);
 }
});

test('explicit entry choice consumes automatic intent even when values have not changed; explicit copy still independent',()=>{
 const intent=createCheckoutDeliveryIntent(blank());
 intent.claim(); // e.g. user chooses "Nhập mới" or explicitly accepts a saved entry
 assert.equal(pick(intent),undefined);
 assert.equal(savedAddressNeedsConfirmation(blank(),home),false);
 assert.equal(savedAddressNeedsConfirmation({delivery_address:home.address,recipient:home.contact},changed),true);
 // Intent does not prohibit the existing explicit, confirmed selection.
 const previous=Object.freeze({delivery_address:home.address,recipient:home.contact,note:'Current checkout note'});
 const confirmedCopy=copySavedDeliveryAddress(previous,changed);
 intent.observe(confirmedCopy);
 assert.deepEqual(confirmedCopy,{delivery_address:'Synthetic B',recipient:'Recipient B',note:'Current checkout note'});
 assert.notEqual(confirmedCopy,previous);
 assert.equal(previous.delivery_address,home.address);
 assert.equal(changed.address,'Synthetic B');
 assert.equal(pick(intent,blank()),undefined);
});

test('pickup does not copy or consume intent; later delivery can use the current owner only if untouched',()=>{
 const intent=createCheckoutDeliveryIntent(blank());
 assert.equal(pick(intent,blank(),'pickup'),undefined);
 assert.equal(pick(intent,blank(),'delivery','actor-b','actor-a'),undefined);
 assert.equal(pick(intent,blank(),'delivery','actor-b','actor-b',[changed]),changed);
 intent.claim();
 assert.equal(pick(intent,blank(),'pickup'),undefined);
 assert.equal(pick(intent,blank(),'delivery','actor-b','actor-b',[changed]),undefined);
});

test('only an explicit new-draft reset restores initial eligibility; nonempty initial/reset draft stays owned',()=>{
 const initial={delivery_address:'Checkout-owned',recipient:''};
 const intent=createCheckoutDeliveryIntent(initial);
 intent.observe(blank());
 assert.equal(pick(intent),undefined);
 intent.reset(blank());
 assert.equal(pick(intent),home);
 intent.claim();
 intent.reset(initial);
 assert.equal(pick(intent),undefined);
});

test('no current account read, missing, malformed or conflicting default never prefill or consume fresh intent',()=>{
 const intent=createCheckoutDeliveryIntent(blank());
 assert.equal(pick(intent,blank(),'delivery',null,'actor-a'),undefined);
 assert.equal(pick(intent,blank(),'delivery','actor-a',null),undefined);
 for(const entries of [
  [],
  [{...home,primary:false}],
  [{...home,id:''}],
  [{...home,address:' '}],
  [{...home,contact:' '}],
  [home,changed]
 ])assert.equal(pick(intent,blank(),'delivery','actor-a','actor-a',entries),undefined);
 assert.equal(pick(intent),home);
});

test('duplicate selected IDs never silently resolve the wrong row, even when only one is primary',()=>{
 const intent=createCheckoutDeliveryIntent(blank());
 const conflicting={...home,primary:false,address:'Different synthetic address',contact:'Different recipient'};
 for(const entries of [[conflicting,home],[home,conflicting]]){
  assert.equal(uniqueSavedDeliveryAddress(entries,home.id),undefined);
  assert.equal(pick(intent,blank(),'delivery','actor-a','actor-a',entries),undefined);
 }
 // A later unambiguous read may still prefill an untouched draft.
 assert.equal(pick(intent),home);
});

test('only ambiguity of the selected identity blocks a choice; unrelated duplicate nonprimary IDs do not',()=>{
 const intent=createCheckoutDeliveryIntent(blank());
 const other={id:'other',primary:false,address:'Synthetic other',contact:'Other recipient'};
 const entries=[other,home,{...other,address:'Conflicting other'}];
 assert.equal(uniqueSavedDeliveryAddress(entries,home.id),home);
 assert.equal(uniqueSavedDeliveryAddress(entries,other.id),undefined);
 assert.equal(uniqueSavedDeliveryAddress(entries,'missing'),undefined);
 assert.equal(uniqueSavedDeliveryAddress(entries,''),undefined);
 assert.equal(pick(intent,blank(),'delivery','actor-a','actor-a',entries),home);
});
