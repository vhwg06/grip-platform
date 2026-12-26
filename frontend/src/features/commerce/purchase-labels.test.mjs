import test from 'node:test';
import assert from 'node:assert/strict';
import {historicalAllocationLabel} from './purchase-labels.ts';
const lines=[
 {line_id:'a',product_id:'moc',name:'Ghế băng Mộc',variant_id:'natural',variant_label:'Gỗ tự nhiên',sku:'MOC-NATURAL',quantity:3,unit_price_vnd:3190000},
 {line_id:'b',product_id:'moc',name:'Ghế băng Mộc',variant_id:'dark',variant_label:'Gỗ tối',sku:'MOC-DARK',quantity:1,unit_price_vnd:3190000}
];
test('allocations for same product identify exact historical purchased variant and SKU',()=>{
 assert.equal(historicalAllocationLabel(lines,{line_id:'a',quantity:1}),'Ghế băng Mộc · Gỗ tự nhiên · SKU: MOC-NATURAL × 1');
 assert.equal(historicalAllocationLabel(lines,{line_id:'b',quantity:1}),'Ghế băng Mộc · Gỗ tối · SKU: MOC-DARK × 1');
 assert.equal(historicalAllocationLabel(lines,{line_id:'a',quantity:2}),'Ghế băng Mộc · Gỗ tự nhiên · SKU: MOC-NATURAL × 2');
});
test('missing historical mapping never substitutes another SKU',()=>{
 const x=historicalAllocationLabel(lines,{line_id:'missing',quantity:1});
 assert.match(x,/chưa khả dụng/);assert.doesNotMatch(x,/MOC-NATURAL|MOC-DARK/);
});
