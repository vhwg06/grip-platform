import test from 'node:test';
import assert from 'node:assert/strict';
import {captureEditorFeatureIntent,editorFeatureCurrent,editorFeatureAcknowledgement} from '../src/features/content/editor-feature.ts';
const saved={id:'content-a',revision:4,status:'published',featured_rank:2,has_draft_changes:true,publish_at:null,unpublish_at:'2027-01-02T04:00:00Z',schedule_timezone:'Asia/Ho_Chi_Minh',schedule_error:null,slug:'content-a',title:'Saved title',summary:'Saved summary',kind:'guide',tags:['Phòng ngủ'],blocks:[{kind:'heading',value:'Step 1'},{kind:'paragraph',value:'Saved body'}],seo_title:'SEO',seo_description:'Description'};
const now={path:'/admin/content/content-a',visit:1,read:2,id:'content-a',currentId:'content-a',revision:4,editing:true,alive:true,waiting:false,blocked:false,source:saved};
const ack={...saved,revision:5,featured_rank:7};

test('feature command retains exact current published context and existing lifecycle gate',()=>{
 const intent=captureEditorFeatureIntent(now,7);
 assert.equal(intent.id,'content-a');assert.equal(intent.revision,4);assert.equal(intent.rank,7);
 assert.equal(intent.saved.document.blocks[1].value,'Saved body');
 assert.equal(captureEditorFeatureIntent(now,null).rank,null);
 for(const rank of [-1,10001,1.5,NaN,'4'])assert.equal(captureEditorFeatureIntent(now,rank),undefined);
 for(const changed of [{blocked:true},{alive:false},{waiting:true},{editing:false},{currentId:'content-b'},{revision:5},{source:undefined},{source:{...saved,status:'draft'}},{source:{...saved,status:'archived'}}]){
  assert.equal(captureEditorFeatureIntent({...now,...changed},7),undefined);
 }
});
test('exact feature ACK returns only rank and revision, preserving all authored editor fields',()=>{
 const intent=captureEditorFeatureIntent(now,7);
 const local={draft:{...intent.saved.document,title:'Local title',blocks:[{kind:'paragraph',value:'Local body'}]},activeBlock:0,pubTime:'2027-01-03T11:30',offTime:'2027-01-04T12:30',scheduleOpen:true,rank:7,revision:4,dirty:true};
 const before=structuredClone(local);
 const decision=editorFeatureAcknowledgement(intent,{...now,blocked:true},ack);
 assert.deepEqual(decision,{kind:'install',revision:5,rank:7});
 const after={...local,revision:decision.revision,rank:decision.rank};
 assert.deepEqual(after,{...before,revision:5,rank:7});
 assert.deepEqual(local,before);
 const remove=captureEditorFeatureIntent(now,null);
 assert.deepEqual(editorFeatureAcknowledgement(remove,now,{...ack,featured_rank:null}),{kind:'install',revision:5,rank:null});
});
test('captured saved document is immutable and feature ACK cannot replace it or its unrelated metadata',()=>{
 const source=structuredClone(saved),intent=captureEditorFeatureIntent({...now,source},7);
 source.blocks[1].value='new body';
 assert.equal(intent.saved.document.blocks[1].value,'Saved body');
 for(const changed of [{id:'content-b'},{revision:4},{revision:6},{featured_rank:8},{status:'unpublished'},{title:'changed'},{blocks:[{kind:'paragraph',value:'changed'}]},{has_draft_changes:false},{unpublish_at:null},{schedule_timezone:'UTC'},{schedule_error:'changed'}]){
  assert.deepEqual(editorFeatureAcknowledgement(intent,now,{...ack,...changed}),{kind:'read-required'});
 }
 assert.deepEqual(editorFeatureAcknowledgement(intent,now,undefined),{kind:'read-required'});
});
test('replaced visit, stale source revision/read and changed saved source do not overwrite the current editor',()=>{
 const intent=captureEditorFeatureIntent(now,7);
 assert.equal(editorFeatureCurrent(intent,now),true);
 for(const changed of [{path:'/admin/content/content-b'},{id:'content-b'},{currentId:'content-b'},{visit:3},{read:3},{revision:5},{editing:false},{alive:false},{waiting:true},{source:{...saved,revision:5}},{source:{...saved,featured_rank:3}},{source:{...saved,title:'another saved draft'}}]){
  assert.equal(editorFeatureCurrent(intent,{...now,...changed}),false);
  assert.deepEqual(editorFeatureAcknowledgement(intent,{...now,...changed},ack),{kind:'ignore'});
 }
});
