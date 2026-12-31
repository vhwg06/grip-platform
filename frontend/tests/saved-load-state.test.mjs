import test from 'node:test';
import assert from 'node:assert/strict';
import {savedLoadFailure,showSavedEmpty} from '../src/features/accountbiz/saved-load-state.ts';

const initial={share:true,listLoaded:false,projectionStarted:false,fallback:'Lỗi kết nối'};
test('only an actual missing share read is treated as possibly revoked',()=>{
 assert.deepEqual(savedLoadFailure({...initial,status:404}),{retry:false,message:'Không tìm thấy danh sách được chia sẻ. Liên kết có thể đã thu hồi.'});
 for(const status of [undefined,401,403,500,503]){
  assert.deepEqual(savedLoadFailure({...initial,status}),{retry:true,message:'Lỗi kết nối'});
 }
 assert.deepEqual(savedLoadFailure({...initial,share:false,status:404}),{retry:true,message:'Lỗi kết nối'});
});
test('product projection failure cannot revoke an already-read shared or owned list',()=>{
 for(const share of [true,false]){
  for(const status of [undefined,404,500]){
   assert.deepEqual(savedLoadFailure({...initial,share,listLoaded:true,projectionStarted:true,status}),{retry:true,message:'Chưa thể tải thông tin sản phẩm. Vui lòng thử lại.'});
  }
 }
 assert.deepEqual(savedLoadFailure({...initial,listLoaded:true,status:404}),{retry:true,message:'Lỗi kết nối'});
});
test('honest empty list requires no saved selections, no load/error and no create panel',()=>{
 assert.equal(showSavedEmpty(0,false,'',''),true);
 assert.equal(showSavedEmpty(1,false,'',''),false);
 assert.equal(showSavedEmpty(0,true,'',''),false);
 assert.equal(showSavedEmpty(0,false,'Chưa tải được danh sách',''),false);
 assert.equal(showSavedEmpty(0,false,'','create'),false);
});
