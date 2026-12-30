import assert from 'node:assert/strict';
import test from 'node:test';
import {consultationSchedule} from '../src/features/accountbiz/consultation-schedule.ts';

test('actual consultation schedule retains exact instant and displays hour/minute and zone',()=>{
 const source='2030-02-03T08:30:00+07:00';
 const result=consultationSchedule(source,'UTC');
 assert.equal(result.dateTime,source);
 assert.match(result.label,/01:30/);
 assert.match(result.label,/UTC|GMT/);
 assert.match(result.label,/2030/);
});

test('same instant projects to explicitly selected reader timezone',()=>{
 const source='2030-02-03T01:30:00Z';
 const result=consultationSchedule(source,'Asia/Ho_Chi_Minh');
 assert.equal(result.dateTime,source);
 assert.match(result.label,/08:30/);
 assert.match(result.label,/GMT\+7|GMT\+07|UTC\+7/);
});

test('optional or invalid schedule is absent, not a substituted created date',()=>{
 for(const value of [null,undefined,'','not-a-date']){
  assert.equal(consultationSchedule(value,'UTC'),null);
 }
});
