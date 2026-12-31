import test from 'node:test';
import assert from 'node:assert/strict';
import {technicalValueLabel} from '../src/features/admin/technicalValuePresentation.ts';
const length=value=>({value:{millimetres_scaled:value,scale:1_000_000}});

test('canonical micro-mm readback is exact for zero, fractional and largest safe integers',()=>{
 for(const [raw,expected] of [[0,'0 mm'],[200_000_000,'200 mm'],[200_000_001,'200.000001 mm'],[125_500_000,'125.5 mm'],[1,'0.000001 mm'],[Number.MAX_SAFE_INTEGER,'9007199254.740991 mm']]){
  assert.equal(technicalValueLabel('number',length(raw)),expected);
 }
});
test('malformed or unsafe technical lengths are explicitly unavailable rather than inferred or rounded',()=>{
 const invalid='Giá trị chưa xác nhận được';
 for(const value of [null,0,'200 mm',[],{}, {millimetres_scaled:1}, {millimetres_scaled:1,scale:1000}, {millimetres_scaled:'1',scale:1_000_000}, {millimetres_scaled:-1,scale:1_000_000}, {millimetres_scaled:1.5,scale:1_000_000}, {millimetres_scaled:Number.MAX_SAFE_INTEGER+1,scale:1_000_000}, {millimetres_scaled:1,scale:1_000_000,unit:'cm'}]){
  assert.equal(technicalValueLabel('number',{value}),invalid);
 }
});
test('boolean false and text are displayed with their exact meaning, not JSON quoting or coercion',()=>{
 assert.equal(technicalValueLabel('boolean',{value:false}),'Không');
 assert.equal(technicalValueLabel('boolean',{value:true}),'Có');
 assert.equal(technicalValueLabel('boolean',{value:'false'}),'Giá trị chưa xác nhận được');
 assert.equal(technicalValueLabel('text',{value:'Gỗ tự nhiên "A"'}),'Gỗ tự nhiên "A"');
 assert.equal(technicalValueLabel('text',{value:'  '}),'Giá trị chưa xác nhận được');
 assert.equal(technicalValueLabel('text',{value:0}),'Giá trị chưa xác nhận được');
});
test('enum/master reference labels come from retained evidence, not code/identity guessing',()=>{
 assert.equal(technicalValueLabel('enum',{value:'stable-code',reference_name:'Hoàn thiện đã ngừng dùng'}),'Hoàn thiện đã ngừng dùng');
 assert.equal(technicalValueLabel('master_reference',{value:'reference-id',reference_name:'Gỗ sồi'}),'Gỗ sồi');
 for(const kind of ['enum','master_reference']){
  assert.equal(technicalValueLabel(kind,{value:'id',reference_name:null}),'Giá trị chưa xác nhận được');
  assert.equal(technicalValueLabel(kind,{value:'id'}),'Giá trị chưa xác nhận được');
  assert.equal(technicalValueLabel(kind,{value:'id',reference_name:' '}),'Giá trị chưa xác nhận được');
  assert.equal(technicalValueLabel(kind,{value:{raw:'id'},reference_name:'label'}),'Giá trị chưa xác nhận được');
 }
});
test('an unset technical definition has no evidence; malformed present evidence is distinct',()=>{
 for(const kind of ['number','boolean','text','enum','master_reference']){
  assert.equal(technicalValueLabel(kind,undefined),'Chưa có');
  assert.equal(technicalValueLabel(kind,{value:null}),'Giá trị chưa xác nhận được');
 }
 assert.equal(technicalValueLabel('unknown',{value:'x'}),'Giá trị chưa xác nhận được');
});
