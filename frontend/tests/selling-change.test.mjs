import test from 'node:test';
import assert from 'node:assert/strict';
import {bulkSellingChange,sellingEditChange,sellingEditCurrent,sellingScopeCurrent} from '../src/features/admin/sellingChange.ts';
const before={productId:'model',variantId:'variant',revision:9,price_vnd:100000,stock:15,active:true,makeDefault:false};
const values={price_vnd:before.price_vnd,stock:before.stock,active:before.active,makeDefault:before.makeDefault};
test('semantic price/status/default edits never carry the untouched inventory snapshot',()=>{
 assert.deepEqual(sellingEditChange(before,{...values,price_vnd:400000}),{price_vnd:400000});
 assert.deepEqual(sellingEditChange(before,{...values,active:false}),{active:false});
 assert.deepEqual(sellingEditChange(before,{...values,makeDefault:true}),{default_variant_id:'variant'});
 assert.deepEqual(sellingEditChange(before,values),{});
 assert.deepEqual(sellingEditChange(before,{...values,price_vnd:0,stock:0,active:false}),{price_vnd:0,stock:0,active:false});
 assert.equal(Object.hasOwn(sellingEditChange(before,{...values,price_vnd:400000}),'stock'),false);
});
test('bulk price/status changes send only their intended field, including explicit zero and false',()=>{
 assert.deepEqual(bulkSellingChange('price',0),{price_vnd:0});
 assert.deepEqual(bulkSellingChange('price',400000),{price_vnd:400000});
 assert.deepEqual(bulkSellingChange('active',undefined),{active:true});
 assert.deepEqual(bulkSellingChange('inactive',undefined),{active:false});
 assert.throws(()=>bulkSellingChange('price',undefined));
 assert.throws(()=>bulkSellingChange('price',1_000_000_000_001));
 assert.throws(()=>bulkSellingChange('pack',0));
});
test('an explicit stock edit validates input and stale form scopes are not reused',()=>{
 assert.deepEqual(sellingEditChange(before,{...values,stock:0}),{stock:0});
 assert.throws(()=>sellingEditChange(before,{...values,stock:undefined}));
 assert.throws(()=>sellingEditChange(before,{...values,stock:-1}));
 assert.throws(()=>sellingEditChange(before,{...values,price_vnd:undefined}));
 assert.throws(()=>sellingEditChange({...before,makeDefault:true},values));
 assert.equal(sellingEditCurrent(before,'model','variant',9),true);
 assert.equal(sellingEditCurrent(before,'another','variant',9),false);
 assert.equal(sellingEditCurrent(before,'model','another',9),false);
 assert.equal(sellingEditCurrent(before,'model','variant',10),false);
});

test('old semantic batch cannot resume after A to B to A or unmount',()=>{
 const captured={productId:'A',generation:3};
 assert.equal(sellingScopeCurrent(captured,'A',3,true),true);
 assert.equal(sellingScopeCurrent(captured,'B',4,true),false);
 assert.equal(sellingScopeCurrent(captured,'A',5,true),false);
 assert.equal(sellingScopeCurrent(captured,'A',3,false),false);
 assert.equal(sellingScopeCurrent({productId:'A',generation:5},'A',5,true),true);
 // A same-route data reload does not change the route generation.
 assert.equal(sellingScopeCurrent(captured,'A',3,true),true);
});
