import assert from 'node:assert/strict';
import test from 'node:test';
import {acceptedHandoffExpired} from '../src/features/accountbiz/accepted-handoff-expiry.ts';

const now=Date.parse('2026-01-01T12:00:00Z');
const request=Object.freeze({id:'r',business_id:'b',status:'accepted'});
const handoff=Object.freeze({id:'h',request_id:'r',business_id:'b',proposal_id:'p2',quotation_id:'q2',order_id:null});
const oldQuote=Object.freeze({id:'q1',business_id:'b',proposal_id:'p1',status:'superseded',valid_until:'2025-12-01T10:00:00Z'});
const quote=Object.freeze({id:'q2',business_id:'b',proposal_id:'p2',status:'accepted',valid_until:'2026-01-01T11:59:59Z'});
const detail=Object.freeze({request,handoff,quotations:Object.freeze([oldQuote,quote])});
const withQuote=q=>({...detail,quotations:[oldQuote,q]});
test('only an exact known unpurchased accepted handoff expiring at or before now has recovery',()=>{
 assert.equal(acceptedHandoffExpired(detail,now),true);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2026-01-01T12:00:00Z'}),now),true);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2026-01-01T19:00:00+07:00'}),now),true);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2026-01-01T11:59:59.999Z'}),now),true);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2026-01-01T11:59:59.999999Z'}),now),true);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2026-01-01T12:00:00.000000Z'}),now),true);
 const subms=withQuote({...quote,valid_until:'2026-01-01T12:00:00.000001Z'});
 assert.equal(acceptedHandoffExpired(subms,now),false);
 assert.equal(acceptedHandoffExpired(subms,now+1),true);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2026-01-01T19:00:00.000001+07:00'}),now),false);
 assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until:'2024-02-29T00:00:00Z'}),now),true);
 assert.equal(quote.status,'accepted');
 assert.equal(handoff.order_id,null);
});

test('future, no expiry and unknown timestamp do not add expiry recovery',()=>{
 for(const valid_until of ['2026-01-01T12:00:00.001Z','2026-01-02T00:00:00Z',null,undefined,'','bad','1','2026-15-01T12:00:00Z','2026-01-01','2026-01-01T11:00:00','2025-02-29T00:00:00Z','2024-02-30T00:00:00Z','2025-04-31T00:00:00Z','2025-12-31T24:00:00Z','2025-12-31T12:00:00+24:00','2025-12-31T12:00:00+01:60','2025-12-31T00:00:00Z\n',42])
  assert.equal(acceptedHandoffExpired(withQuote({...quote,valid_until}),now),false);
 assert.equal(acceptedHandoffExpired(detail,NaN),false);
});

test('purchased, missing, nonaccepted or mismatched request/handoff contexts remain unchanged',()=>{
 for(const altered of [
  null,
  {...detail,handoff:null},
  {...detail,handoff:{...handoff,order_id:'order'}},
  {...detail,handoff:{...handoff,order_id:undefined}},
  {...detail,handoff:{...handoff,id:' '}},
  {...detail,handoff:{...handoff,request_id:'other'}},
  {...detail,handoff:{...handoff,business_id:'other'}},
  {...detail,handoff:{...handoff,quotation_id:'q1'}},
  {...detail,handoff:{...handoff,proposal_id:'p1'}},
  {...detail,request:{...request,status:'purchased'}},
  {...detail,request:{...request,status:'quotation_issued'}},
  {...detail,request:{...request,id:' '}},
 ])
  assert.equal(acceptedHandoffExpired(altered,now),false);
});

test('duplicate, competing, noncurrent or conflicting quote identities are neutral',()=>{
 for(const quotes of [
  [],
  [oldQuote],
  [quote,oldQuote],
  [oldQuote,quote,quote],
  [{...oldQuote,status:'accepted'},quote],
  [{...oldQuote,status:'issued'},quote],
  [{...oldQuote,id:quote.id},quote],
  [{...oldQuote,id:' '},quote],
  [oldQuote,{...quote,status:'issued'}],
  [oldQuote,{...quote,status:'expired'}],
  [oldQuote,{...quote,proposal_id:'p1'}],
  [oldQuote,{...quote,business_id:'other'}],
  [oldQuote,{...quote,id:'q3'}],
 ]) assert.equal(acceptedHandoffExpired({...detail,quotations:quotes},now),false);
});
