import assert from 'node:assert/strict';
import test from 'node:test';
import {captureRequestDecision,matchesDecisionContext,matchesDecisionResponse,handleDecisionFailure} from '../src/features/accountbiz/request-decision.ts';

test('only explicit acceptance or decline carries the actual quote reference',()=>{
 const accept=captureRequestDecision('accept','request-a','quote-a','');
 const decline=captureRequestDecision('decline','request-a','quote-a','');
 assert.deepEqual(accept,{kind:'accept',requestId:'request-a',quotationId:'quote-a'});
 assert.deepEqual(decline,{kind:'decline',requestId:'request-a',quotationId:'quote-a'});
 for(const unsupported of ['', 'replace','cancel','unknown']){
  assert.equal(captureRequestDecision(unsupported,'request-a','quote-a',''),null);
 }
});

test('revision preserves trimmed explicit feedback without inventing a quote',()=>{
 assert.deepEqual(captureRequestDecision('revision','request-a',undefined,'  Change size  '),{
  kind:'revision',requestId:'request-a',note:'Change size'
 });
 assert.equal(captureRequestDecision('revision','request-a','quote-a','  '),null);
 assert.equal(captureRequestDecision('revision','request-a','quote-a',' x '),null);
});

test('decision requires request ref and accept/decline requires quote ref',()=>{
 assert.equal(captureRequestDecision('accept',undefined,'quote-a',''),null);
 assert.equal(captureRequestDecision('decline','request-a',undefined,''),null);
 assert.equal(captureRequestDecision('revision',undefined,undefined,'Change'),null);
});

test('accept and decline result context requires same request and same quotation',()=>{
 for(const action of ['accept','decline']){
  const intent=captureRequestDecision(action,'request-a','quote-a','');
  assert.equal(matchesDecisionContext(intent,'request-a','quote-a'),true);
  assert.equal(matchesDecisionContext(intent,'request-b','quote-a'),false);
  assert.equal(matchesDecisionContext(intent,'request-a','quote-b'),false);
  assert.equal(matchesDecisionContext(intent,undefined,undefined),false);
 }
});

test('revision context is request-owned and response must match its request identity',()=>{
 const intent=captureRequestDecision('revision','request-a','quote-a','Change');
 assert.equal(matchesDecisionContext(intent,'request-a',undefined),true);
 assert.equal(matchesDecisionContext(intent,'request-b','quote-a'),false);
 assert.equal(matchesDecisionResponse(intent,'request-a'),true);
 assert.equal(matchesDecisionResponse(intent,'request-b'),false);
 assert.equal(matchesDecisionResponse(intent,undefined),false);
});

import {createBusinessRequestLoader} from '../src/features/accountbiz/business-request-loader.ts';

test('a current conflict closes stale quote projection during read-only recovery',async()=>{
 const states=[];let complete;let reads=0;let errors=0;
 const loader=createBusinessRequestLoader(state=>states.push(state),String);
 const pending=new Promise(resolve=>{complete=resolve});
 const recovery=handleDecisionFailure(409,()=>true,()=>{errors++},()=>loader.load(()=>{reads++;return pending}));
 assert.deepEqual(states,[{status:'loading'}]);
 const expired={request:{id:'request-a'},quotations:[{id:'quote-a',status:'expired'}]};
 complete(expired);await recovery;
 assert.equal(reads,1);assert.equal(errors,0);
 assert.deepEqual(states,[{status:'loading'},{status:'ready',data:expired}]);
});

test('failed recovery leaves read error instead of reviving stale data',async()=>{
 const states=[];const loader=createBusinessRequestLoader(state=>states.push(state),String);
 await handleDecisionFailure(409,()=>true,()=>assert.fail('no standalone error'),()=>loader.load(async()=>{throw 'unavailable'}));
 assert.deepEqual(states,[{status:'loading'},{status:'error',message:'unavailable'}]);
});

test('a stale decision failure cannot refresh a new route or write its error',async()=>{
 for(const status of [409,400,undefined])await handleDecisionFailure(status,()=>false,()=>assert.fail('stale error'),async()=>assert.fail('stale refresh'));
});

test('non-conflict failures retain ordinary validation/error recovery',async()=>{
 let errors=0;
 for(const status of [400,401,403,422,undefined])await handleDecisionFailure(status,()=>true,()=>{errors++},async()=>assert.fail('unnecessary refresh'));
 assert.equal(errors,5);
});

test('a conflict recovery already in flight cannot replace a subsequent request view',async()=>{
 const states=[];let complete;
 const loader=createBusinessRequestLoader(state=>states.push(state),String);
 const previous=new Promise(resolve=>{complete=resolve});
 const recovery=handleDecisionFailure(409,()=>true,()=>assert.fail('conflict is read recovery'),()=>loader.load(()=>previous));
 assert.deepEqual(states.at(-1),{status:'loading'});
 const current={request:{id:'request-b'},quotations:[{id:'quote-b',status:'issued'}]};
 await loader.load(async()=>current);
 complete({request:{id:'request-a'},quotations:[{id:'quote-a',status:'expired'}]});
 await recovery;
 assert.deepEqual(states.at(-1),{status:'ready',data:current});
 assert.equal(states.filter(s=>s.status==='ready').length,1);
});
