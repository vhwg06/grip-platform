/** Presentation of authoritative moderator events; no inferred actor/time or raw enum fallback. */
export interface ModerationEvent {
 actor_id?:string|null;
 action?:string|null;
 reason?:string|null;
 prior_state?:string|null;
 new_state?:string|null;
 acted_at?:string|null;
}
export const moderationReasons:Readonly<Record<string,string>>={spam:'Nội dung rác',off_topic:'Không liên quan',abusive:'Nội dung xúc phạm',private_information:'Thông tin riêng tư'};
const actions:Readonly<Record<string,string>>={approve:'Phê duyệt',reject:'Từ chối',hide:'Ẩn đánh giá'};
export const moderationStates:Readonly<Record<string,string>>={pending:'Chờ duyệt',published:'Đã đăng',rejected:'Đã từ chối',hidden:'Đã ẩn'};
function label(labels:Readonly<Record<string,string>>,value:string|null|undefined,fallback:string):string{return typeof value==='string'&&Object.hasOwn(labels,value)?labels[value]:fallback;}
export const moderationActionLabel=(value:ModerationEvent['action'])=>label(actions,value,'Thao tác chưa xác định');
export const moderationReasonLabel=(value:ModerationEvent['reason'])=>value?label(moderationReasons,value,'Lý do chưa xác định'):'Không ghi nhận lý do';
export const moderationStateLabel=(value:ModerationEvent['new_state'])=>label(moderationStates,value,'Trạng thái chưa xác định');
export function moderationActor(value:ModerationEvent['actor_id']):string{return typeof value==='string'&&value.trim()?value:'Không ghi nhận';}
export function moderationTime(value:ModerationEvent['acted_at']):{iso:string;label:string}|undefined{
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$/.test(value))return;
 const date=new Date(value);if(Number.isNaN(date.getTime()))return;
 // PostgreSQL records microseconds; HTML time keeps the original validated timestamp.
 return {iso:value,label:new Intl.DateTimeFormat('vi-VN',{dateStyle:'medium',timeStyle:'medium',timeZone:'Asia/Ho_Chi_Minh'}).format(date)+' (giờ Việt Nam)'};
}

/** Date inputs are calendar days in the same Việt Nam timezone as displayed times.
 * Convert start to inclusive midnight and end to the next exclusive midnight.
 * Vietnam currently uses UTC+07:00 year-round. Never infer a missing date. */
export function submittedDayBoundary(day:string,endExclusive=false):string|undefined{
 if(!/^\d{4}-\d{2}-\d{2}$/.test(day))return;
 const utcDay=new Date(day+'T00:00:00Z');
 if(Number.isNaN(utcDay.getTime())||utcDay.toISOString().slice(0,10)!==day)return;
 return new Date(utcDay.getTime()-7*60*60*1000+(endExclusive?24*60*60*1000:0)).toISOString();
}
