import test from 'node:test';
import assert from 'node:assert/strict';
import {makeOrderApi} from '../src/features/commerce/api.ts';

// Pure in-process adapter regression. All transport is supplied below; no
// real orders, server requests, database, or browser are involved.
const ref='synthetic-order';
const lines=[{id:'synthetic-product',variantId:'synthetic-variant',quantity:1}];
const note='Để tại quầy lễ tân.\nGọi trước khi giao.';
const fields={customer_name:'Synthetic buyer',phone:'0900000000',delivery_address:'Synthetic address',note:''};

test('captured delivery note reaches the placement payload with interior line breaks retained',async()=>{
  const payloads=[];
  const api=makeOrderApi('/mock',async(url,init)=>{
    assert.equal(url,'/mock/orders');
    assert.equal(init.method,'POST');
    payloads.push(JSON.parse(init.body));
    return Response.json({id:ref});
  });
  await api.place(lines,{...fields,note:'  '+note+'  '},'synthetic-quote');
  await api.place(lines,{...fields,note:'  \n  '},'synthetic-quote');
  assert.equal(payloads.length,2);
  assert.equal(payloads[0].note,note);
  assert.equal(payloads[1].note,'');
});

test('canonical detail keeps a historical note unchanged and tolerates an older omitted note',async()=>{
  const order={id:ref,code:'SYNTHETIC',status:'confirmed',total_vnd:1000,created_at:'2026-01-01T00:00:00Z',items:[]};
  const captured='Người nhận: Synthetic recipient; '+note;
  let reads=0;
  const api=makeOrderApi('/mock',async(url,init)=>{
    assert.equal(url,'/mock/orders/'+ref);
    assert.equal(init.method,'GET');
    return Response.json(reads++===0?{...order,note:captured}:order);
  });
  assert.equal((await api.detail(ref)).note,captured);
  assert.equal((await api.detail(ref)).note,undefined);
  assert.equal(reads,2);
});
