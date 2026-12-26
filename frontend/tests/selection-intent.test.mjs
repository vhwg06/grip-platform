import test from 'node:test';import assert from 'node:assert/strict';
import {buildSaveIntent,parseSaveIntent,takeRestoredIntent} from '../src/features/accountbiz/selection-intent.ts';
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
