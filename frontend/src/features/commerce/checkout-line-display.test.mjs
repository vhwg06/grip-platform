import assert from 'node:assert/strict';
import test from 'node:test';
import {checkoutLineDisplayText} from './checkout-line-display.ts';

const line=Object.freeze({price:125,quantity:2});
const money=amount=>amount+' đ';
const pending='Đang xác nhận…',unconfirmed='Chưa xác nhận';

test('live cart line with pending pricing does not render a captured catalog total',()=>{
 assert.equal(checkoutLineDisplayText(true,line,undefined,pending,()=>{throw Error('must not format stale money')}),pending);
});
test('live failed or mismatched binding renders the existing unconfirmed pricing state',()=>{
 for(const captured of [line,{price:0,quantity:2},{price:250,quantity:3}]){
  assert.equal(checkoutLineDisplayText(true,captured,undefined,unconfirmed,()=>{throw Error('must not format stale money')}),unconfirmed);
 }
});
test('current exact bound line uses its effective quantity and allocated coupon rather than cart price',()=>{
 const price=Object.freeze({effective_unit_vnd:90,coupon_vnd:5});
 for(const state of [pending,unconfirmed])
  assert.equal(checkoutLineDisplayText(true,line,price,state,money),'175 đ');
 assert.equal(checkoutLineDisplayText(true,line,{effective_unit_vnd:90},unconfirmed,money),'180 đ');
});
test('a valid zero bound price or fully discounted line remains a displayed monetary zero',()=>{
 assert.equal(checkoutLineDisplayText(true,line,{effective_unit_vnd:0,coupon_vnd:0},unconfirmed,money),'0 đ');
 assert.equal(checkoutLineDisplayText(true,line,{effective_unit_vnd:100,coupon_vnd:200},unconfirmed,money),'0 đ');
});
test('demo fallback and its bound pricing arithmetic are unchanged',()=>{
 assert.equal(checkoutLineDisplayText(false,line,undefined,pending,money),'250 đ');
 assert.equal(checkoutLineDisplayText(false,line,{effective_unit_vnd:90,coupon_vnd:5},unconfirmed,money),'175 đ');
 assert.equal(checkoutLineDisplayText(false,{...line,price:0},undefined,unconfirmed,money),'0 đ');
});
