import assert from 'node:assert/strict';
import test from 'node:test';
import {quotationIdentity} from '../src/features/accountbiz/quotation-identity.ts';

test('quotation preserves its exact reference and linked historical proposal version',()=>{
 const quote=Object.freeze({id:'quote-000000000000000000000000000001',proposal_id:'proposal-v1'});
 const proposals=Object.freeze([
  Object.freeze({id:'proposal-v1',version:1}),
  Object.freeze({id:'proposal-v2',version:2})
 ]);
 assert.deepEqual(quotationIdentity(quote,proposals),{
  reference:quote.id,proposalVersion:1
 });
 assert.equal(quote.proposal_id,'proposal-v1');
});

test('missing linked proposal does not substitute the latest visible version',()=>{
 const quote={id:'quote-synthetic',proposal_id:'not-in-public-projection'};
 assert.deepEqual(quotationIdentity(quote,[{id:'proposal-v3',version:3}]),{
  reference:quote.id,proposalVersion:null
 });
});

test('malformed historical proposal version is omitted without losing quotation reference',()=>{
 for(const version of [0,-1,1.5,NaN,undefined]){
  assert.deepEqual(quotationIdentity({id:'q',proposal_id:'p'},[{id:'p',version}]),{
   reference:'q',proposalVersion:null
  });
 }
});

test('missing document reference is not replaced with an invented code',()=>{
 assert.equal(quotationIdentity({id:'',proposal_id:'p'},[{id:'p',version:1}]),null);
 assert.equal(quotationIdentity({id:'   ',proposal_id:'p'},[{id:'p',version:1}]),null);
});
