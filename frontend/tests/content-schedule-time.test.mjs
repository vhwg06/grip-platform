import test from 'node:test';
import assert from 'node:assert/strict';
import {formatScheduledTime,validScheduleTimezone} from '../src/features/content/schedule-time.ts';
import {applySchedules,blank,projectDoc,saveDraft,schedule,taxonomy} from '../src/features/content/domain.ts';
test('a stored scheduling zone determines the visible date and time independently of the viewer',()=>{
 const instant='2026-01-31T18:30:00Z';
 assert.match(formatScheduledTime(instant,'Asia/Ho_Chi_Minh'),/^01\/02\/2026 01:30 .*Asia\/Ho_Chi_Minh$/);
 assert.match(formatScheduledTime(instant,'America/Los_Angeles'),/^31\/01\/2026 10:30 .*America\/Los_Angeles$/);
 assert.match(formatScheduledTime(instant,null),/^31\/01\/2026 18:30 .*UTC \(múi giờ gốc chưa được lưu\)$/);
 assert.match(formatScheduledTime(instant,'Mars/Olympus'),/^31\/01\/2026 18:30 .*múi giờ đã lưu Mars\/Olympus không được hỗ trợ/);
 assert.equal(formatScheduledTime('bad','Asia/Ho_Chi_Minh'),'Thời điểm không hợp lệ');
 assert.equal(validScheduleTimezone('Asia/Ho_Chi_Minh'),true);
 assert.equal(validScheduleTimezone('UTC'),true);
 assert.equal(validScheduleTimezone('Mars/Olympus'),false);
 assert.equal(validScheduleTimezone('Asia/Ho Chi Minh'),false);
});
test('scheduled timezone follows pending actions, not live content or later draft edits',()=>{
 const now='2026-02-01T00:00:00Z',later='2026-02-02T00:00:00Z',after='2026-02-03T00:00:00Z';
 const d={...blank(),title:'Lịch',slug:'lich',summary:'Giới thiệu',blocks:[{kind:'paragraph',value:'Nội dung'}]};
 const row=projectDoc(d,'one',now);
 const pending=schedule(row,later,after,now,[],taxonomy,'Asia/Ho_Chi_Minh');
 assert.equal(pending.schedule_timezone,'Asia/Ho_Chi_Minh');
 assert.equal(pending.publish_at,later);
 assert.equal(pending.unpublish_at,after);
 const edited=saveDraft(pending,{...d,title:'Bản mới'},now);
 assert.equal(edited.schedule_timezone,'Asia/Ho_Chi_Minh');
 assert.equal(schedule(edited,null,null,now,[],taxonomy).schedule_timezone,null);
 const [live]=applySchedules([edited],later,[]);
 assert.equal(live.status,'published');
 assert.equal(live.live.title,d.title);
 assert.equal(live.schedule_timezone,'Asia/Ho_Chi_Minh'); // remaining unpublish uses same saved zone
 assert.equal(live.unpublish_at,after);
 const [ended]=applySchedules([live],after,[]);
 assert.equal(ended.status,'unpublished');
 assert.equal(ended.schedule_timezone,null);
 const only=schedule(row,later,null,now,[],taxonomy,'UTC');
 assert.equal(applySchedules([only],later,[])[0].schedule_timezone,null);
 assert.equal(schedule(row,later,null,now,[]).schedule_timezone,null); // backward compatible
 assert.throws(()=>schedule(row,later,null,now,[],taxonomy,'Mars/Olympus'));
 const withProduct=projectDoc({...d,blocks:[{kind:'product',value:'known'}]},'two',now);
 const failed=schedule(withProduct,later,after,now,['known'],taxonomy,'UTC');
 const [due]=applySchedules([failed],later,[]);
 assert.ok(due.schedule_error);
 assert.equal(due.schedule_timezone,null);
});
