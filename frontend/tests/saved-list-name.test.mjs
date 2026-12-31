import assert from 'node:assert/strict';
import test from 'node:test';
import {savedListNameInput,savedListNameText} from '../src/features/accountbiz/saved-list-name.ts';

const invalid=(value,message)=>{
 const result=savedListNameInput(value);
 assert.deepEqual(result,{ok:false,message});
 assert.equal(Object.hasOwn(result,'name'),false);
};
test('list name requires one non-White_Space scalar and trims only Rust outer whitespace',()=>{
 for(const value of ['','  ','\t\n','\u0085\u2003\u3000']){
  assert.equal(savedListNameText(value),'');
  invalid(value,'Vui lòng nhập tên danh sách.');
 }
 assert.deepEqual(savedListNameInput(' \u0085Góc đọc  sách\u3000 '),{ok:true,name:'Góc đọc  sách'});
 assert.deepEqual(savedListNameInput('\uFEFF'),{ok:true,name:'\uFEFF'});
 assert.deepEqual(savedListNameInput('\u0085\uFEFFTên\uFEFF\u2003'),{ok:true,name:'\uFEFFTên\uFEFF'});
});
test('all 80 Unicode scalars, including supplementary characters, can be entered losslessly',()=>{
 for(const name of ['😀'.repeat(80),'ế'.repeat(80),'e\u0301'.repeat(40)]){
  assert.deepEqual(savedListNameInput('\u0085'+name+'\u3000'),{ok:true,name});
  invalid(name+'x','Tên danh sách không được dài quá 80 ký tự.');
 }
 assert.deepEqual(savedListNameInput('😀'),{ok:true,name:'😀'});
});
test('reserved default-list label is rejected case-insensitively after canonical trim',()=>{
 for(const value of ['Đã lưu','ĐÃ LƯU','\u0085đã Lưu\u3000',' \u0110\u00C3 L\u01AFU '])invalid(value,'Tên “Đã lưu” dành cho danh sách mặc định. Chọn tên khác.');
 for(const name of ['Đã lưu 2','Đã lưu (bản sao)','Đã  lưu','Đa\u0303 lưu','\uFEFFĐã lưu'])assert.deepEqual(savedListNameInput(name),{ok:true,name});
});
test('reject raw NUL and unpaired surrogates without transport payload',()=>{
 for(const value of ['A\0B','\0','\uD800','A\uDFFF','\uD800\uD800'])invalid(value,'Tên danh sách chứa ký tự không được hỗ trợ.');
 assert.deepEqual(savedListNameInput('\uD83D\uDE00'),{ok:true,name:'😀'});
});
