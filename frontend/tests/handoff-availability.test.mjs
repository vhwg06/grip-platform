import test from 'node:test';import assert from 'node:assert/strict';
import {parseHandoffShortages,shortageUnit} from '../src/features/accountbiz/handoff-availability.ts';
const quoted=[{product_id:'fixture',variant_id:'red',sku:'red-1',quantity:2}];
const row={product_id:'fixture',variant_id:'red',name:'Synthetic',sku:'red-1',label:'Red',pack:'Bộ 4',pack_details:{reference_id:'packref',name:'Bộ 4',selling_unit:'bộ',base_unit:'chiếc',quantity:4},required_quantity:2,available_quantity:1};
const body=(shortages=[row])=>({code:'HANDOFF_INSUFFICIENT_STOCK',error:'not rendered',shortages});
test('accept exact shortage in current selling units, do not multiply quantities',()=>{
 const parsed=parseHandoffShortages(body(),quoted);assert.deepEqual(parsed,[row]);assert.equal(shortageUnit(parsed[0]),'bộ');assert.equal(parsed[0].available_quantity,1);
});
test('unknown pack unit is truthful, not pieces',()=>{
 const parsed=parseHandoffShortages(body([{...row,pack_details:null,available_quantity:0}]),quoted);assert.equal(shortageUnit(parsed[0]),'đơn vị bán');assert.equal(parsed[0].available_quantity,0);
});
test('reject unrelated, malformed, duplicated or nonshortage response',()=>{
 for(const v of [undefined,{code:'other',shortages:[row]},body([]),body([{...row,variant_id:'other'}]),body([{...row,sku:'other'}]),body([{...row,required_quantity:3}]),body([{...row,available_quantity:2}]),body([{...row,available_quantity:-1}]),body([{...row,available_quantity:1.2}]),body([{...row,pack_details:{selling_unit:'guess'}}]),body([row,row])])assert.equal(parseHandoffShortages(v,quoted),null);
});
