import assert from 'node:assert/strict';
import test from 'node:test';
import {historicalCommercialRows} from './historical-commercial.ts';

const base={
 regular_merchandise_vnd:1_000_000,automatic_discount_vnd:0,coupon_discount_vnd:0,
 shipping_vnd:100_000,shipping_discount_vnd:0,total_vnd:1_100_000,coupon:null
};
const signed=(rows)=>rows.reduce((total,row)=>row.kind==='amount'
 ?total+(row.discount?-row.amount:row.amount):total,0);

test('ordinary order preserves base commercial rows without invented discount',()=>{
 const rows=historicalCommercialRows(base);
 assert.deepEqual(rows.map(r=>[r.key,r.amount,r.discount]),[
  ['merchandise',1_000_000,false],['automatic',0,true],['shipping',100_000,false]
 ]);
 assert.equal(signed(rows),base.total_vnd);
});

test('product discount and order coupon retain distinct accepted amounts',()=>{
 const captured=Object.freeze({...base,automatic_discount_vnd:50_000,coupon_discount_vnd:120_000,
  coupon:Object.freeze({code:'SAMPLE',name:'Synthetic coupon',effect:'fixed_order'}),total_vnd:930_000});
 const rows=historicalCommercialRows(captured);
 assert.deepEqual(rows.map(r=>r.key),['merchandise','automatic','code','coupon','shipping']);
 assert.equal(rows.find(r=>r.key==='automatic').amount,50_000);
 assert.equal(rows.find(r=>r.key==='coupon').amount,120_000);
 assert.equal(rows.find(r=>r.key==='code').code,'SAMPLE');
 assert.equal(signed(rows),captured.total_vnd);
 assert.equal(captured.total_vnd,930_000);
});

test('shipping coupon explains gross delivery fee and its discounted amount exactly once',()=>{
 const captured={...base,shipping_discount_vnd:80_000,coupon:{code:'SHIP',name:'Synthetic shipping'},total_vnd:1_020_000};
 const rows=historicalCommercialRows(captured);
 assert.equal(rows.find(r=>r.key==='shipping').amount,100_000);
 assert.equal(rows.find(r=>r.key==='shipping-discount').amount,80_000);
 assert.equal(rows.some(r=>r.key==='coupon'),false);
 assert.equal(rows.find(r=>r.key==='code').code,'SHIP');
 assert.equal(signed(rows),captured.total_vnd);
});

test('projection never overrides preserved order total or invents a current promotion',()=>{
 const captured=Object.freeze({...base,automatic_discount_vnd:20_000,total_vnd:1_350_000});
 const rows=historicalCommercialRows(captured);
 assert.equal(rows.find(r=>r.key==='automatic').amount,20_000);
 assert.equal(rows.some(r=>r.kind==='code'||r.key==='total'),false);
 assert.equal(captured.total_vnd,1_350_000);
});
