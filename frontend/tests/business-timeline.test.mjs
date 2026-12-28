import test from 'node:test';
import assert from 'node:assert/strict';
import {requestTimeline} from '../src/features/accountbiz/business-timeline.ts';
const d=(status,consultations=[],proposals=[],quotations=[])=>({request:{status,created_at:'2025-01-01T00:00:00Z'},consultations,proposals,quotations});
test('submitted and quotation current mark existing stage uniquely',()=>{
 for(const detail of [d('submitted'),d('consulting',[{}]),d('proposal_shared',[{}],[{}]),d('quotation_issued',[{}],[{}],[{}])]){
  const rows=requestTimeline(detail);assert.equal(rows.filter(x=>x.current).length,1);
  assert.equal(rows.filter(x=>x.key===detail.request.status).length,1);
  assert.equal(new Set(rows.map(x=>x.label)).size,rows.length);
 }
});
test('revision/decline preserve observed prior quote and distinct current state',()=>{
 for(const state of ['revision_requested','declined','accepted']){
  const rows=requestTimeline(d(state,[],[{}],[{},{}]));
  assert.deepEqual(rows.map(x=>x.key),['submitted','proposal_shared','quotation_issued',state]);
  assert.equal(rows.at(-1).current,true);assert.equal(rows.filter(x=>x.current).length,1);
 }
});
test('no fabricated consultation or quotation stages',()=>{
 assert.deepEqual(requestTimeline(d('submitted')).map(x=>x.key),['submitted']);
 assert.deepEqual(requestTimeline(d('consulting')).map(x=>x.key),['submitted','consulting']);
});
