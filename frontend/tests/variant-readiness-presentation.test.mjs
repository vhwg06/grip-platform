import test from 'node:test';
import assert from 'node:assert/strict';
import {variantSaleReadinessLabel} from '../src/features/admin/variantReadinessPresentation.ts';

test('variant readiness distinguishes backend ready, not ready and unavailable projection',()=>{
 assert.equal(variantSaleReadinessLabel(true),'Đủ điều kiện bán');
 assert.equal(variantSaleReadinessLabel(false),'Chưa đủ điều kiện bán');
 assert.equal(variantSaleReadinessLabel(undefined),'Chưa có kết quả kiểm tra');
 assert.equal(variantSaleReadinessLabel(null),'Chưa có kết quả kiểm tra');
});
