import test from 'node:test';
import assert from 'node:assert/strict';
import {newPromo,promoValidityField,promoValidityValue,validatePromo} from '../src/features/admin/promoModel.ts';

test('promotion name-only edit preserves both full persisted validity strings',()=>{
 const valid_from='2026-09-01T08:15:42.123456+07:00';
 const valid_until='2026-09-30T23:59:58.654321+07:00';
 const start=promoValidityField(valid_from),end=promoValidityField(valid_until);
 assert.equal(start.localMinute.length,16);
 assert.equal(end.localMinute.length,16);
 const src={...newPromo('coupon'),name:'Renamed rule',code:'SUMMER10',valid_from:promoValidityValue(start.localMinute,start),valid_until:promoValidityValue(end.localMinute,end)};
 const validated=validatePromo(src,[]);
 assert.equal(validated.valid_from,valid_from);
 assert.equal(validated.valid_until,valid_until);
});
test('promotion changed minute converts as before, blank clears, returning to original preserves exact instant',()=>{
 const original='2026-09-01T08:15:42.123+07:00',baseline=promoValidityField(original);
 const changed='2026-10-01T13:21';
 assert.notEqual(changed,baseline.localMinute);
 assert.equal(promoValidityValue(changed,baseline),new Date(changed).toISOString());
 assert.equal(promoValidityValue('',baseline),null);
 assert.equal(promoValidityValue(baseline.localMinute,baseline),original);
});
test('new or previously unset promotion validity remains null unless a minute is entered',()=>{
 const baseline=promoValidityField(null);
 assert.deepEqual(baseline,{original:null,localMinute:''});
 assert.equal(promoValidityValue('',baseline),null);
 assert.equal(promoValidityValue('2026-09-01T00:00',baseline),new Date('2026-09-01T00:00').toISOString());
});
test('ambiguous fall-back local minute preserves the original earlier or later instant',()=>{
 const previous=process.env.TZ;
 try{
  process.env.TZ='America/New_York';
  const earlier='2026-11-01T01:30:15.123-04:00',later='2026-11-01T01:30:45.987-05:00';
  const start=promoValidityField(earlier),end=promoValidityField(later);
  assert.equal(start.localMinute,'2026-11-01T01:30');
  assert.equal(end.localMinute,start.localMinute);
  assert.equal(promoValidityValue(start.localMinute,start),earlier);
  assert.equal(promoValidityValue(end.localMinute,end),later);
  assert.notEqual(Date.parse(earlier),Date.parse(later));
 }finally{if(previous===undefined)delete process.env.TZ;else process.env.TZ=previous;}
});
