import assert from 'node:assert/strict';
import test from 'node:test';
import {captureAftersalesSubmission,matchesAftersalesDraft,matchesAftersalesResponse} from './aftersales-submission.ts';

const capture=(intent='return')=>captureAftersalesSubmission('fixture-actor','fixture-order','fixture-line',intent,2,'Fixture description');

test('capture binds exact item, quantity, reason and supported intent',()=>{
 assert.deepEqual(capture(),{actorId:'fixture-actor',orderId:'fixture-order',lineId:'fixture-line',intent:'return',quantity:2,reason:'Fixture description'});
 for(const args of [
  ['fixture-actor',undefined,'line','return',1,'reason'],
  ['fixture-actor','order',undefined,'return',1,'reason'],
  ['fixture-actor','order','line','other',1,'reason'],
  ['fixture-actor','order','line','return',0,'reason'],
  ['fixture-actor','order','line','return',1.5,'reason']
 ])assert.equal(captureAftersalesSubmission(...args),null);
});

test('current draft must still match actor, order, line, intent, quantity and reason',()=>{
 const expected=capture('damaged');
 assert.equal(matchesAftersalesDraft(expected,{...expected}),true);
 for(const changes of [
  {actorId:'other-actor'},{actorId:null},{orderId:'other-order'},{lineId:'other-line'},
  {intent:'missing'},{quantity:1},{reason:'Changed description'}
 ])assert.equal(matchesAftersalesDraft(expected,{...expected,...changes}),false);
 assert.equal(matchesAftersalesDraft(expected,null),false);
});

test('new return receipt requires exact case reference, order, line and quantity',()=>{
 const expected=capture();
 const result={id:'fixture-return',order_id:expected.orderId,line_id:expected.lineId,quantity:expected.quantity};
 assert.equal(matchesAftersalesResponse(expected,result),true);
 for(const changes of [
  {id:''},{order_id:'other-order'},{line_id:'other-line'},{quantity:1},{line_id:undefined},
  {quantity:undefined},{intent:'damaged'}
 ])assert.equal(matchesAftersalesResponse(expected,{...result,...changes}),false);
 assert.equal(matchesAftersalesResponse(expected,null),false);
});

test('support confirmation must identify the exact supported issue, not a different intent',()=>{
 const expected=capture('damaged');
 const result={id:'fixture-case',order_id:expected.orderId,line_id:expected.lineId,quantity:expected.quantity,intent:'damaged'};
 assert.equal(matchesAftersalesResponse(expected,result),true);
 assert.equal(matchesAftersalesResponse(expected,{...result,intent:'missing'}),false);
 assert.equal(matchesAftersalesResponse(expected,{...result,intent:undefined}),false);
});

test('guest local capture remains only a context marker, not actor equivalence after change',()=>{
 const guest=captureAftersalesSubmission(null,'fixture-order','fixture-line','return',1,'Reason');
 assert.equal(matchesAftersalesDraft(guest,{...guest}),true);
 assert.equal(matchesAftersalesDraft(guest,{...guest,actorId:'fixture-actor'}),false);
});
