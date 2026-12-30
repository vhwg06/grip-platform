import test from 'node:test';
import assert from 'node:assert/strict';
import {normalizeOrderEmail,isOrderEmailValid,makeOrderApi} from '../src/features/commerce/api.ts';

test('optional order contact is normalized with local case retained',()=>{
 assert.equal(normalizeOrderEmail(),undefined);
 assert.equal(normalizeOrderEmail('  '),undefined);
 assert.equal(normalizeOrderEmail('  QA+Case@EXAMPLE.TEST '),'QA+Case@example.test');
 for(const value of ['not-email','a@@example.test','a@.test','a@example.','a@y','a..b@example.test','a@-example.test','a@example..test','a b@example.test','a@exa_mple.test','a\0@example.test','x'.repeat(65)+'@example.test'])assert.equal(isOrderEmailValid(value),false,value);
});
test('actual placement adapter sends optional captured contact only',async()=>{
 const bodies=[];
 const api=makeOrderApi('/api/v1',async(_url,init)=>{bodies.push(JSON.parse(init.body));return new Response(JSON.stringify({id:'synthetic'}),{status:201,headers:{'Content-Type':'application/json'}})});
 const lines=[{id:'moc',variantId:'natural',quantity:1}];
 const fields={customer_name:'Synthetic QA',phone:'0900000000',delivery_address:'Synthetic address',note:''};
 await api.place(lines, {...fields,customer_email:'  QA+Case@EXAMPLE.TEST '},'quote-id');
 assert.equal(bodies[0].customer_email,'QA+Case@example.test');
 await api.place(lines,fields,'quote-id');
 assert.equal(Object.hasOwn(bodies[1],'customer_email'),false);
 await assert.rejects(api.place(lines,{...fields,customer_email:'not-email'},'quote-id'),/Email người mua không hợp lệ/);
 assert.equal(bodies.length,2);
});
