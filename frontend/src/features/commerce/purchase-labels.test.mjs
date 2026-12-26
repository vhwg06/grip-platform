import test from 'node:test';
import assert from 'node:assert/strict';
import {historicalAllocationLabel,packName,packQuantityLabel,configurationWithoutPack,purchasePacksMatchQuote,quotePurchaseLine} from './purchase-labels.ts';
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

test('fixed MasterReference pack is visible separately and quantity stays count of packs',()=>{
 assert.equal(packQuantityLabel(2,'Bộ 4 QA'),'2 bộ × Bộ 4 QA');
 assert.equal(configurationWithoutPack('Red','Bộ 4 QA'),'Red');
 assert.equal(configurationWithoutPack('Red · Bộ 4 QA','Bộ 4 QA'),'Red');
 assert.equal(configurationWithoutPack('Bộ 4 QA','Bộ 4 QA'),'');
 assert.equal(packQuantityLabel(2,''),'');
 assert.equal(packName(' Bộ 4 QA '),'Bộ 4 QA');
 const packed=[{...lines[0],name:'QA Pack',variant_label:'Red · Bộ 4 QA',pack:'Bộ 4 QA'}];
 assert.equal(historicalAllocationLabel(packed,{line_id:'a',quantity:2}),'QA Pack · Red · SKU: MOC-NATURAL · 2 bộ × Bộ 4 QA');
});

test('authoritative accepted quote preserves exact pack identity and sellable quantity',()=>{
 const cart=[{id:'fixed-pack',variantId:'red',variant:'Red',pack:'Bộ 4 QA',quantity:2}];
 const quote=[{product_id:'fixed-pack',variant_id:'red',pack:'Bộ 4 QA',quantity:2,unit_price_vnd:120000}];
 assert.equal(purchasePacksMatchQuote(cart,quote),true);
 assert.equal(quotePurchaseLine(cart[0],quote),quote[0]);
 assert.equal(purchasePacksMatchQuote(cart,[{...quote[0],pack:'Bộ 6 QA'}]),false);
 assert.equal(purchasePacksMatchQuote(cart,[{...quote[0],quantity:8}]),false);
 assert.equal(purchasePacksMatchQuote(cart,[{...quote[0],variant_id:'blue'}]),false);
});
