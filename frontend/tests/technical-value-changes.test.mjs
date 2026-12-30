import test from 'node:test';
import assert from 'node:assert/strict';
import {technicalValueChanges,technicalSnapshotRevision} from '../src/features/admin/technicalValueChanges.ts';

const defs=[
 {definition_id:'length',kind:'number',active:true},
 {definition_id:'flag',kind:'boolean',active:true},
 {definition_id:'other',kind:'number',active:true},
 {definition_id:'finish',kind:'master_reference',active:true},
 {definition_id:'retired',kind:'text',active:false}
];
test('blank input keeps existing technical values; only an explicit clear overrides an edit and emits null',()=>{
 assert.deepEqual(technicalValueChanges(defs,{length:'',flag:''},{},[],['length','flag']),{});
 assert.deepEqual(technicalValueChanges(defs,{length:'25',flag:'false',other:'0',finish:'ref-id'},{length:'cm',other:'mm'},['length'],['length','flag']),{
  length:null,flag:false,other:{amount:0,unit:'mm'},finish:'ref-id'
 });
 assert.deepEqual(technicalValueChanges(defs,{length:'2.5'},{length:'cm'},[],['length']),{length:{amount:2.5,unit:'cm'}});
});
test('stale, missing or inactive clear intents fail before sending any changes',()=>{
 for(const [clear,existing] of [[['retired'],['retired']],[['length'],[]],[['missing'],['missing']]]){
  assert.throws(()=>technicalValueChanges(defs,{flag:'false'},{},clear,existing),/Không thể bỏ giá trị kỹ thuật/);
 }
});

test('technical editor accepts a single definitions snapshot or matching value revision only',()=>{
 assert.equal(technicalSnapshotRevision(12,null),12);
 assert.equal(technicalSnapshotRevision(12,12),12);
 assert.throws(()=>technicalSnapshotRevision(11,12),/đã thay đổi trong khi tải/);
 assert.throws(()=>technicalSnapshotRevision(12,11),/đã thay đổi trong khi tải/);
});
