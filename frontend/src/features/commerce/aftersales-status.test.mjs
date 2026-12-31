import assert from 'node:assert/strict';
import test from 'node:test';
import {aftersalesStatusLabel} from './aftersales-status.ts';

const unknown='Trạng thái chưa xác định';

test('live return request, approval, rejection and physical receipt use distinct actual states',()=>{
 const labels={requested:'Đã gửi',approved:'Đã chấp thuận trả hàng',rejected:'Không được duyệt',received:'Đã nhận hàng trả'};
 for(const [status,label] of Object.entries(labels))
  assert.equal(aftersalesStatusLabel('return',status,true),label);
 assert.notEqual(labels.approved,labels.received);
 for(const label of Object.values(labels))assert.doesNotMatch(label,/hoàn tiền|đã giao|bảo hành/i);
});

test('all implemented live support intents retain only the submitted, reviewed, closed labels',()=>{
 for(const intent of ['damaged','missing','part','quality','warranty']){
  for(const [status,label] of Object.entries({submitted:'Đã gửi',in_review:'Đang xem xét',closed:'Đã đóng'}))
   assert.equal(aftersalesStatusLabel(intent,status,true),label);
  for(const foreign of ['requested','approved','rejected','received','completed','delivered','refunded'])
   assert.equal(aftersalesStatusLabel(intent,foreign,true),unknown);
 }
});

test('return does not borrow support, Order, refunded or unknown states',()=>{
 for(const status of ['submitted','in_review','closed','processing','shipped','delivered','completed','refunded','constructor','__proto__',''])
  assert.equal(aftersalesStatusLabel('return',status,true),unknown);
 for(const intent of ['exchange','unsupported','constructor',''])
  assert.equal(aftersalesStatusLabel(intent,'approved',true),unknown);
});

test('the local demo retains its implemented smaller return lifecycle without claiming receipt',()=>{
 for(const [status,label] of Object.entries({submitted:'Đã gửi',approved:'Đã chấp thuận trả hàng',closed:'Đã đóng'}))
  assert.equal(aftersalesStatusLabel('return',status,false),label);
 for(const status of ['requested','received','rejected','delivered'])
  assert.equal(aftersalesStatusLabel('return',status,false),unknown);
 assert.equal(aftersalesStatusLabel('missing','submitted',false),unknown);
});
