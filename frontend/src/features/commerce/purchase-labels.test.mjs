import test from 'node:test';
import assert from 'node:assert/strict';
import {historicalAllocationLabel,packName,packQuantityLabel,configurationWithoutPack,purchasePacksMatchQuote,quotePurchaseLine,cartUnitsLabel,describePack} from './purchase-labels.ts';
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

test('B2B requires explicit current Pack details, distinguishes unknown from null and changed reference',()=>{
 const details={reference_id:'ref-4',name:'Bộ 4 QA',selling_unit:'bộ',base_unit:'chiếc',quantity:4};
 const cart=[{id:'fixed',variantId:'red',pack:'Bộ 4 QA',packDetails:details,quantity:2}];
 const quote=[{product_id:'fixed',variant_id:'red',pack:'Bộ 4 QA',pack_details:details,quantity:2}];
 assert.equal(purchasePacksMatchQuote(cart,quote,true),true);
 assert.equal(purchasePacksMatchQuote([{...cart[0],packDetails:undefined}],quote,true),false);
 assert.equal(purchasePacksMatchQuote(cart,[{...quote[0],pack_details:{...details,reference_id:'other'}}],true),false);
 assert.equal(purchasePacksMatchQuote(cart,[{...quote[0],pack_details:{...details,quantity:6}}],true),false);
 assert.equal(purchasePacksMatchQuote([{...cart[0],pack:'',packDetails:null}],[{...quote[0],pack:'',pack_details:null}],true),true);
 assert.equal(purchasePacksMatchQuote([{...cart[0],packDetails:undefined}],quote),true,'ordinary storefront legacy selection remains valid');
 assert.equal(cartUnitsLabel([...cart,{quantity:1,pack:''},{quantity:3,pack:'Hộp 6',packDetails:{...details,selling_unit:'hộp'}}]),'2 bộ · 1 sản phẩm · 3 hộp');
 assert.equal(packQuantityLabel(2,'Hộp 6',{...details,selling_unit:'hộp'}),'2 hộp × Hộp 6');
 assert.equal(describePack(null,null),'Không có dữ liệu quy cách trong báo giá cũ');
 assert.equal(describePack('',null),'Không có quy cách đóng gói');
 assert.equal(describePack('Bộ 4 QA',details),'Bộ 4 QA · 1 bộ gồm 4 chiếc');
});
