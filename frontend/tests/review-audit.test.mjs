import test from 'node:test';import assert from 'node:assert/strict';
import {moderationActionLabel,moderationReasonLabel,moderationStateLabel,moderationActor,moderationTime} from '../src/features/admin/review-audit.ts';
test('localized moderation action/reason/state covers actual server codes',()=>{
 assert.equal(moderationActionLabel('approve'),'Phê duyệt');assert.equal(moderationActionLabel('reject'),'Từ chối');assert.equal(moderationActionLabel('hide'),'Ẩn đánh giá');
 assert.equal(moderationReasonLabel('off_topic'),'Không liên quan');assert.equal(moderationReasonLabel('private_information'),'Thông tin riêng tư');
 assert.equal(moderationStateLabel('rejected'),'Đã từ chối');assert.equal(moderationReasonLabel(null),'Không ghi nhận lý do');
 for(const code of ['constructor','__proto__','unexpected'])assert.equal(moderationActionLabel(code),'Thao tác chưa xác định');
});
test('audit actor/time preserve actual historical record and never invent missing fields',()=>{
 assert.equal(moderationActor('operator-42'),'operator-42');assert.equal(moderationActor(null),'Không ghi nhận');
 const time=moderationTime('2026-12-26T10:00:00Z');assert.equal(time.iso,'2026-12-26T10:00:00Z');assert.match(time.label,/17:00:00/);
 const exact='2026-12-26T10:00:00.123456+00:00';assert.equal(moderationTime(exact).iso,exact);
 assert.equal(moderationTime(undefined),undefined);assert.equal(moderationTime('not-a-date'),undefined);
});
import {submittedDayBoundary} from '../src/features/admin/review-audit.ts';
test('submitted day matches displayed Vietnamese timezone, includes same-day edges only',()=>{
 assert.equal(submittedDayBoundary('2026-12-28'),'2026-12-27T17:00:00.000Z');
 assert.equal(submittedDayBoundary('2026-12-28',true),'2026-12-28T17:00:00.000Z');
 assert.equal(submittedDayBoundary('2026-12-31',true),'2026-12-31T17:00:00.000Z');
 assert.equal(submittedDayBoundary('2028-02-29',true),'2028-02-29T17:00:00.000Z');
 for(const day of ['', '2026-02-30','2026-13-01','2026-1-1'])assert.equal(submittedDayBoundary(day),undefined);
 const start=Date.parse(submittedDayBoundary('2026-12-28')),end=Date.parse(submittedDayBoundary('2026-12-28',true));
 const included=(stamp)=>Date.parse(stamp)>=start&&Date.parse(stamp)<end;
 assert.ok(!included('2026-12-27T16:59:59.999Z'));assert.ok(included('2026-12-27T17:00:00.000Z'));
 assert.ok(included('2026-12-28T16:59:59.999Z'));assert.ok(!included('2026-12-28T17:00:00.000Z'));
});
