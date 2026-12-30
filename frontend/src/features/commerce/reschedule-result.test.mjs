import assert from 'node:assert/strict';
import test from 'node:test';
import {rescheduleResultNotice} from './reschedule-result.ts';

const witness={groupId:'group-a',requestedSlot:'2027-01-10',previousVersion:2};
const selected={id:'group-a',slot:'2027-01-10',version:3,status:'preparing'};
const view=(...groups)=>({groups,history:[]});
const success='Lịch giao nhận đã được cập nhật.';
const unconfirmed=/chưa xác nhận được ngày đã chọn/;

test('no acknowledged decision produces no success notice',()=>{
 assert.equal(rescheduleResultNotice(null,view(selected),false),'');
});

test('acknowledged exact newer group and date reports canonical success',()=>{
 assert.equal(rescheduleResultNotice(witness,view({id:'group-b',slot:'2027-01-11',version:4,status:'preparing'},selected),false),success);
});

test('a later canonical read with another slot supersedes earlier matching feedback',()=>{
 assert.equal(rescheduleResultNotice(witness,view(selected),false),success);
 assert.match(rescheduleResultNotice(witness,view({...selected,slot:'2027-01-12',version:4}),false),unconfirmed);
});

test('another group on the requested date or missing group is no evidence',()=>{
 assert.match(rescheduleResultNotice(witness,view({...selected,id:'group-b'}),false),unconfirmed);
 assert.match(rescheduleResultNotice(witness,view(),false),unconfirmed);
});

test('unchanged version or cancelled group cannot establish the current schedule',()=>{
 assert.match(rescheduleResultNotice(witness,view({...selected,version:2}),false),unconfirmed);
 assert.match(rescheduleResultNotice(witness,view({...selected,status:'cancelled',version:4}),false),unconfirmed);
});

test('matching acknowledgement remains distinguished from an unverified follow-up read',()=>{
 assert.match(rescheduleResultNotice(witness,view(selected),true),/Máy chủ đã ghi nhận.*Chưa xác nhận/);
 assert.equal(rescheduleResultNotice(witness,view(selected),false),success);
});
