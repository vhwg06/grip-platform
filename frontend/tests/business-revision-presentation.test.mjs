import assert from 'node:assert/strict';
import test from 'node:test';
import {businessRevisionPresentation} from '../src/features/accountbiz/business-revision-presentation.ts';

const p1=Object.freeze({id:'proposal-v1',status:'shared'});
const p1Old=Object.freeze({...p1,status:'superseded'});
const p2=Object.freeze({id:'proposal-v2',status:'shared'});
const q1=Object.freeze({id:'quote-v1',proposal_id:p1.id,status:'issued'});
const q1Old=Object.freeze({...q1,status:'superseded'});
const q2=Object.freeze({id:'quote-v2',proposal_id:p2.id,status:'issued'});

test('a first shared proposal with no quotation uses proposal feedback wording',()=>{
 const copy=businessRevisionPresentation('proposal_shared',undefined,[p1]);
 assert.equal(copy.target,'proposal');
 assert.equal(copy.heading,'Yêu cầu điều chỉnh phương án');
 assert.equal(copy.feedback,'Phản hồi về phương án');
 assert.equal(copy.quoteHeading,'Báo giá');
});

test('the current issued quotation linked to the sole shared proposal uses quotation wording',()=>{
 for(const [quote,proposals] of [[q1,[p1]],[q2,[p1Old,p2]]]){
  const copy=businessRevisionPresentation('quotation_issued',quote,proposals);
  assert.equal(copy.target,'quotation');
  assert.equal(copy.heading,'Yêu cầu điều chỉnh báo giá');
  assert.equal(copy.feedback,'Phản hồi về báo giá');
  assert.equal(copy.quoteSummary,'Chi tiết báo giá hiện tại');
  assert.equal(copy.quoteHeading,'Báo giá');
 }
});

test('new shared proposal revision keeps old superseded quotation as previous evidence',()=>{
 const proposals=Object.freeze([p1Old,p2]);
 const copy=businessRevisionPresentation('proposal_shared',q1Old,proposals);
 assert.equal(copy.target,'proposal');
 assert.equal(copy.heading,'Yêu cầu điều chỉnh phương án');
 assert.equal(copy.feedback,'Phản hồi về phương án');
 assert.equal(copy.quoteHeading,'Báo giá trước đó');
 assert.equal(copy.quoteSummary,'Xem báo giá trước đó');
 assert.equal(q1Old.proposal_id,p1Old.id);
 assert.equal(proposals[1].id,p2.id);
});

test('revision requested does not infer whether earlier feedback came from quotation or proposal',()=>{
 for(const proposals of [[p1],[p1Old,p2]]){
  const copy=businessRevisionPresentation('revision_requested',q1Old,proposals);
  assert.equal(copy.target,'unknown');
  assert.equal(copy.heading,'Yêu cầu điều chỉnh');
  assert.equal(copy.quoteHeading,'Báo giá');
  assert.equal(copy.quoteSummary,'Xem báo giá trước đó');
 }
});

test('mismatched, duplicate, missing or noncurrent proposal and quotation identities use neutral wording',()=>{
 for(const [status,quote,proposals] of [
  ['quotation_issued',q1,[p1Old,p2]],
  ['quotation_issued',q1,[p1,p2]],
  ['quotation_issued',q1,[p1,p1Old]],
  ['quotation_issued',q1,[]],
  ['quotation_issued',{...q1,id:' '},[p1]],
  ['quotation_issued',{...q1,status:'expired'},[p1]],
  ['quotation_issued',q1Old,[p1]],
  ['proposal_shared',q1,[p1Old,p2]],
  ['proposal_shared',undefined,[]],
  ['proposal_shared',undefined,[{id:'',status:'shared'}]],
  ['proposal_shared',q1Old,[p1,p2]],
 ]){
  const copy=businessRevisionPresentation(status,quote,proposals);
  assert.equal(copy.target,'unknown');
  assert.equal(copy.heading,'Yêu cầu điều chỉnh');
  assert.equal(copy.feedback,'Nội dung điều chỉnh');
  assert.notEqual(copy.quoteSummary,'Chi tiết báo giá hiện tại');
 }
});

test('ordinary nonrevision stages retain the generic quotation heading',()=>{
 for(const status of ['submitted','consulting','accepted','declined','purchased']){
  const copy=businessRevisionPresentation(status,q1Old,[p1Old,p2]);
  assert.equal(copy.quoteHeading,'Báo giá');
  assert.equal(copy.target,'unknown');
 }
});
