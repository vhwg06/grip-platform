import assert from 'node:assert/strict';
import test from 'node:test';
import {requestRecency} from '../src/features/accountbiz/request-recency.ts';

test('request list uses canonical last update, not original creation day',()=>{
 const source=Object.freeze({created_at:'2029-01-02T08:00:00Z',updated_at:'2030-08-26T08:00:00Z'});
 const result=requestRecency(source,'UTC');
 assert.equal(result.kind,'updated');
 assert.equal(result.dateTime,source.updated_at);
 assert.equal(result.label,'Cập nhật '+new Intl.DateTimeFormat('vi-VN',{
  year:'numeric',month:'2-digit',day:'2-digit',timeZone:'UTC'
 }).format(new Date(source.updated_at)));
 assert.equal(source.created_at,'2029-01-02T08:00:00Z');
});

test('legacy created-only record is never described as an update',()=>{
 for(const updated_at of [null,undefined,'','not-a-date']){
  const source={created_at:'2030-08-20T08:00:00Z',updated_at};
  const result=requestRecency(source,'UTC');
  assert.equal(result.kind,'created');
  assert.equal(result.dateTime,source.created_at);
  assert.match(result.label,/^Tạo ngày /);
  assert.doesNotMatch(result.label,/Cập nhật/);
 }
});

test('no usable timestamp produces no recency label',()=>{
 for(const source of [{},{created_at:'not-a-date',updated_at:'not-a-date'}]){
  assert.equal(requestRecency(source,'UTC'),null);
 }
});

test('unchanged request legitimately displays its original update instant',()=>{
 const instant='2030-08-20T08:00:00Z';
 const result=requestRecency({created_at:instant,updated_at:instant},'UTC');
 assert.equal(result.kind,'updated');
 assert.equal(result.dateTime,instant);
});
