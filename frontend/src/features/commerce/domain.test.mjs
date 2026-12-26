import test from 'node:test';
import assert from 'node:assert/strict';
import { addLine, changeQuantity, sumLines, createOrder, canCancel, canRequestAfterSale } from './domain.ts';

const bench={id:'moc', name:'Ghế băng Mộc', price:3190000, variant:'Sage · chân gỗ'};
test('same SKU/variant merges; distinct variants remain independent',()=>{
  const a=addLine([],bench), b=addLine(a,bench);
  assert.equal(a[0].quantity,1); assert.equal(b.length,1); assert.equal(b[0].quantity,2);
  const c=addLine(b,{...bench,variant:'Óc chó'});
  assert.equal(c.length,2);assert.equal(sumLines(c),9570000);
});
test('quantities constrained, non-numeric prices rejected',()=>{
  const a=addLine([],{...bench,quantity:120}); assert.equal(a[0].quantity,99);
  assert.equal(changeQuantity(a,a[0].key,-2)[0].quantity,1);
  assert.throws(()=>addLine([],{...bench,price:-1}));
});
test('checkout snapshots prices and items, does not accept an empty cart',()=>{
  const a=addLine([],bench); const o=createOrder(a,'standard','GR-TEST','2026-01-01T00:00:00Z',50000);
  assert.equal(o.total,3240000);assert.equal(o.payment,'cod');
  a[0].quantity=3;assert.equal(o.lines[0].quantity,1);
  assert.throws(()=>createOrder([],'pickup','GR-TEST','2026-01-01T00:00:00Z'));
  assert.ok(canCancel(o));assert.ok(!canRequestAfterSale(o));
  assert.ok(!canCancel({...o,status:'shipping'}));assert.ok(canRequestAfterSale({...o,status:'delivered'}));
});

test('known null Pack and old ordinary cart share identity; changed typed Pack never merges silently',()=>{
 const old=addLine([],bench);
 const next=addLine(old,{...bench,packDetails:null});
 assert.equal(next.length,1);assert.equal(next[0].quantity,2);
 const d={reference_id:'r',name:'Pack',selling_unit:'bộ',base_unit:'chiếc',quantity:4};
 const typed=addLine([],{...bench,pack:'Pack',packDetails:d});
 assert.equal(addLine(typed,{...bench,pack:'Pack',packDetails:{...d,quantity:5}}).length,2);
});
