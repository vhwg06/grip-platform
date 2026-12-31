import test from 'node:test';
import assert from 'node:assert/strict';
import {technicalDefinitionChoices,canToggleTechnicalDefinition,toggleTechnicalDefinition,captureTechnicalDefinitionIds,retiredTechnicalDefinitionNote,technicalDefinitionReadCurrent} from '../src/features/admin/technicalDefinitionSelection.ts';
const attached=[
 {definition_id:'active-a',label:'A',active:true,has_values:true},
 {definition_id:'retired-unused',label:'Unused retired',active:false,has_values:false},
 {definition_id:'retired-used',label:'Used retired',active:false,has_values:true},
 {definition_id:'retired-unknown',label:'Unknown retired',active:false},
];
const ref=(id,active,kind='definition')=>({id,name:id,kind,active});
const refs=[ref('new-b',true),ref('retired-used',false),ref('active-a',true),ref('retired-unused',false),ref('never-attached-retired',false),ref('not-definition',true,'pack')];
const choices=technicalDefinitionChoices(refs,attached);
const initial=attached.map(d=>d.definition_id);
const find=id=>choices.find(d=>d.id===id);
test('initial retired declarations remain visible, including missing independent reference read, but no new inactive choice',()=>{
 assert.deepEqual(choices.map(d=>d.id),['new-b','retired-used','active-a','retired-unused','retired-unknown']);
 assert.equal(find('retired-unused').retiredAttached,true);
 assert.equal(find('retired-unknown').active,false);
 assert.equal(find('retired-unknown').name,'Unknown retired');
 assert.equal(find('never-attached-retired'),undefined);
 assert.equal(find('not-definition'),undefined);
});
test('only explicitly unused already attached retired definition toggles on exact Draft',()=>{
 assert.equal(canToggleTechnicalDefinition(find('retired-unused'),'draft'),true);
 for(const status of ['published','archived',undefined,null,'unknown'])assert.equal(canToggleTechnicalDefinition(find('retired-unused'),status),false);
 assert.equal(canToggleTechnicalDefinition(find('retired-used'),'draft'),false);
 assert.equal(canToggleTechnicalDefinition(find('retired-unknown'),'draft'),false);
 assert.equal(canToggleTechnicalDefinition(find('active-a'),'published'),true);
 assert.equal(canToggleTechnicalDefinition(find('new-b'),'draft'),true);
 assert.equal(toggleTechnicalDefinition(choices,attached,initial,'draft','never-attached-retired',true),undefined);
});
test('explicit staged deselect and reselect of unused retired attachment preserves retained order and never auto saves',()=>{
 const removed=toggleTechnicalDefinition(choices,attached,initial,'draft','retired-unused',false);
 assert.deepEqual(removed,['active-a','retired-used','retired-unknown']);
 assert.deepEqual(initial,['active-a','retired-unused','retired-used','retired-unknown']);
 assert.ok(find('retired-unused'));
 assert.equal(retiredTechnicalDefinitionNote(find('retired-unused'),'draft',false),'Ngừng dùng · sẽ bỏ khai báo khi lưu');
 const restored=toggleTechnicalDefinition(choices,attached,removed,'draft','retired-unused',true);
 assert.deepEqual(restored,initial);
 const plus=toggleTechnicalDefinition(choices,attached,removed,'draft','new-b',true);
 assert.deepEqual(plus,['active-a','retired-used','retired-unknown','new-b']);
 assert.deepEqual(toggleTechnicalDefinition(choices,attached,plus,'draft','retired-unused',true),[...initial,'new-b']);
});
test('capture only permits Draft unused retired omission, retains other history, rejects new retired IDs',()=>{
 const removed=initial.filter(id=>id!=='retired-unused');
 assert.deepEqual(captureTechnicalDefinitionIds(choices,attached,removed,'draft'),removed);
 for(const status of ['published','archived',undefined])assert.equal(captureTechnicalDefinitionIds(choices,attached,removed,status),undefined);
 assert.equal(captureTechnicalDefinitionIds(choices,attached,initial.filter(id=>id!=='retired-used'),'draft'),undefined);
 assert.equal(captureTechnicalDefinitionIds(choices,attached,initial.filter(id=>id!=='retired-unknown'),'draft'),undefined);
 assert.equal(captureTechnicalDefinitionIds(choices,attached,[...initial,'never-attached-retired'],'draft'),undefined);
 assert.equal(captureTechnicalDefinitionIds(choices,attached,[...initial,'retired-unused'],'draft'),undefined);
 assert.deepEqual(captureTechnicalDefinitionIds(choices,attached,initial,'published'),initial);
 const captured=captureTechnicalDefinitionIds(choices,attached,removed,'draft');removed.push('new-b');assert.deepEqual(captured,['active-a','retired-used','retired-unknown']);
});
test('a successfully detached retired definition cannot be assigned again on the next read',()=>{
 const after=attached.filter(d=>d.definition_id!=='retired-unused'),afterChoices=technicalDefinitionChoices(refs,after),ids=after.map(d=>d.definition_id);
 assert.equal(afterChoices.some(d=>d.id==='retired-unused'),false);
 assert.equal(toggleTechnicalDefinition(afterChoices,after,ids,'draft','retired-unused',true),undefined);
 assert.equal(captureTechnicalDefinitionIds(afterChoices,after,[...ids,'retired-unused'],'draft'),undefined);
});
test('retired attachment edit requires exact completed current model declaration read',()=>{
 const scope={productId:'model-a',sequence:2,revision:4},now={...scope,variantId:'',loaded:true,loading:false,disabled:false};
 assert.equal(technicalDefinitionReadCurrent(scope,now),true);
 assert.equal(technicalDefinitionReadCurrent(null,now),false);
 for(const stale of [{productId:'model-b'},{sequence:3},{revision:5},{variantId:'variant-a'},{loaded:false},{loading:true},{disabled:true}]){
  assert.equal(technicalDefinitionReadCurrent(scope,{...now,...stale}),false);
 }
 for(const revision of [0,-1,NaN,Number.MAX_SAFE_INTEGER+1]){
  assert.equal(technicalDefinitionReadCurrent({...scope,revision},{...now,revision}),false);
 }
});
