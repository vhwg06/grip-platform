import test from 'node:test';
import assert from 'node:assert/strict';
import {displayStatus,displayChannel} from '../src/features/accountbiz/business-labels.ts';

test('every canonical Business Solutions lifecycle state has a localized label',()=>{
 const expected={
  submitted:'Đã gửi',consulting:'Đang tư vấn',proposal_shared:'Đã chia sẻ phương án',
  quotation_issued:'Đã phát hành báo giá',revision_requested:'Đã yêu cầu điều chỉnh',
  accepted:'Đã chấp nhận',declined:'Đã từ chối',purchased:'Đã mua',
  draft:'Bản nháp',shared:'Đã chia sẻ',superseded:'Đã thay thế',issued:'Có hiệu lực',expired:'Hết hiệu lực'
 };
 for(const [code,label] of Object.entries(expected))assert.equal(displayStatus(code),label);
});
test('channels are named in Vietnamese and unknown codes never become visible copy',()=>{
 for(const [code,label] of Object.entries({async:'Tin nhắn',online:'Trực tuyến',offline:'Trực tiếp'}))assert.equal(displayChannel(code),label);
 for(const code of ['unexpected_code','constructor','__proto__']){
  assert.equal(displayStatus(code),'Trạng thái chưa xác định');
  assert.equal(displayChannel(code),'Kênh chưa xác định');
 }
});
