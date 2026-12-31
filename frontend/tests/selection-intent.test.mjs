import test from 'node:test';import assert from 'node:assert/strict';
import {buildSaveIntent,parseSaveIntent,takeRestoredIntent,takeOwnedRestoredIntent,listingSaveReceipt} from '../src/features/accountbiz/selection-intent.ts';
const route='/products/moc',time=1000000;
test('exact saved selection and bounded quantity survive intended return context',()=>{
 const raw=JSON.stringify(buildSaveIntent('moc','dark',route,{quantity:2},time));
 assert.deepEqual(takeRestoredIntent(raw,'moc',route,time+1000),{variantId:'dark',quantity:2});
 assert.equal(takeRestoredIntent(raw,'noma',route,time+1000),undefined);
 assert.equal(takeRestoredIntent(raw,'moc','/products/moc?other=1',time+1000),undefined);
 assert.equal(takeRestoredIntent(raw,'moc',route,time+15*60*1000+1),undefined);
 assert.equal(takeRestoredIntent(raw,'moc',route,time-1),undefined);
});
test('invalid quantities and corrupt intent cannot affect restored selection',()=>{
 for(const quantity of [0,100,1.5,-42,NaN,'2']){
  const raw=JSON.stringify(buildSaveIntent('moc','dark',route,{quantity},time));
  assert.deepEqual(takeRestoredIntent(raw,'moc',route,time),{variantId:'dark'});
 }
 assert.equal(parseSaveIntent('{garbage',route,time),undefined);
 assert.equal(parseSaveIntent(JSON.stringify({p:'moc',v:'',back:route,at:time}),route,time),undefined);
});

test('restored exact Save acknowledgement is bound to the completing account',()=>{
 const base=buildSaveIntent('moc','dark',route,{quantity:2},time);
 const raw=JSON.stringify({...base,ownerId:'a'});
 assert.deepEqual(takeOwnedRestoredIntent(raw,'moc',route,'a',time),{variantId:'dark',quantity:2});
 assert.equal(takeOwnedRestoredIntent(raw,'moc',route,'b',time),undefined);
 assert.equal(takeOwnedRestoredIntent(raw,'moc',route,undefined,time),undefined);
 assert.equal(takeOwnedRestoredIntent(JSON.stringify(base),'moc',route,'a',time),undefined);
 assert.equal(takeOwnedRestoredIntent(raw,'moc','/catalog','a',time),undefined);
});

test('listing Save receipt acknowledges exact current variant or explicitly prior selection when default changed or disappeared',()=>{
 const raw=JSON.stringify({...buildSaveIntent('moc','dark','/catalog',{quantity:1},time),ownerId:'a'});
 const receipt=takeOwnedRestoredIntent(raw,'moc','/catalog','a',time);
 assert.equal(listingSaveReceipt(receipt,'dark'),'back');
 assert.equal(listingSaveReceipt(receipt,'natural'),'back-other');
 assert.equal(listingSaveReceipt(receipt,undefined),'back-other');
 assert.equal(listingSaveReceipt(receipt,''),'back-other');
 assert.equal(listingSaveReceipt(takeOwnedRestoredIntent(raw,'moc','/catalog','b',time),'dark'),'none');
 assert.equal(listingSaveReceipt(takeOwnedRestoredIntent(raw,'moc','/search','a',time),'dark'),'none');
 assert.equal(listingSaveReceipt(takeOwnedRestoredIntent(raw,'other','/catalog','a',time),'dark'),'none');
 for(const invalid of [undefined,null,{}, {variantId:''},{variantId:42},{variantId:'x'.repeat(201)}])assert.equal(listingSaveReceipt(invalid,'dark'),'none');
});
