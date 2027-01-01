import test from 'node:test';
import assert from 'node:assert/strict';
import {businessSelectionLabel,businessLineLabel,businessUnitLabel,handoffSelections} from '../src/features/accountbiz/business-pack.ts';

const details=Object.freeze({reference_id:'pack4',name:'Bộ 4 QA Quote',selling_unit:'bộ',base_unit:'chiếc',quantity:4});
const quoted=Object.freeze({product_id:'qa-quote-pack',variant_id:'red',sku:'qa-red',name:'QA Quote Pack Product',label:'Red QA Quote',pack:details.name,pack_details:details,quantity:2,quoted_unit_price_vnd:120000});
const current=Object.freeze({product_id:quoted.product_id,variant_id:quoted.variant_id,sku:quoted.sku,name:quoted.name,label:quoted.label,pack:quoted.pack,pack_details:details,quantity:2,current_unit_price_vnd:150000});

test('fixed Pack is explicit in picker and immutable quotation lines, selling count never expands',()=>{
 assert.match(businessSelectionLabel(quoted.name,quoted.label,quoted.pack),/Quy cách: Bộ 4 QA Quote/);
 assert.equal(businessUnitLabel(quoted.pack,quoted.pack_details),'/ bộ');
 const label=businessLineLabel(quoted);
 assert.match(label,/2 bộ × Bộ 4 QA Quote/);assert.match(label,/Mỗi bộ gồm 4 chiếc/);
 assert.doesNotMatch(label,/8 bộ|8 chiếc/);
 assert.equal(quoted.quantity*quoted.quoted_unit_price_vnd,240000);
 const duplicate=businessLineLabel({...quoted,label:quoted.label+' · '+quoted.pack});
 assert.equal(duplicate,label);
});
test('legacy historical rows distinguish absent snapshot vs known label-only and never invent units',()=>{
 const {pack,pack_details,...old}=quoted;
 assert.match(businessLineLabel(old),/Quy cách chưa ghi nhận/);
 assert.match(businessLineLabel({...old,pack:'Bộ ghi nhãn',pack_details:null}),/2 đơn vị bán × Bộ ghi nhãn/);
 assert.doesNotMatch(businessLineLabel({...old,pack:'',pack_details:null}),/Quy cách chưa ghi nhận/);
 assert.equal(businessUnitLabel('Bộ ghi nhãn',null),'/ đơn vị bán');
});
test('handoff keeps quote facts immutable, uses current canonical pack and price, exact sold count',()=>{
 const old=JSON.stringify(quoted);
 const [cart]=handoffSelections([quoted],[current]);
 assert.equal(cart.id,quoted.product_id);assert.equal(cart.variantId,quoted.variant_id);
 assert.equal(cart.quantity,2);assert.equal(cart.price,150000);assert.equal(cart.pack,details.name);
 assert.deepEqual(cart.packDetails,details);assert.equal(cart.quantity*cart.price,300000);
 assert.equal(JSON.stringify(quoted),old);
 const changed={...current,pack:'Hộp 6',pack_details:{reference_id:'pack6',name:'Hộp 6',selling_unit:'hộp',base_unit:'chiếc',quantity:6}};
 assert.equal(handoffSelections([quoted],[changed])[0].pack,'Hộp 6');assert.equal(quoted.pack,details.name);
 const {pack,pack_details,...legacy}=quoted;
 assert.equal(handoffSelections([legacy],[current])[0].pack,details.name);
 for(const bad of [[],[{...current,sku:'other'}],[{...current,variant_id:'other'}],[{...current,quantity:8}],[{...current,pack:undefined}]]){
  assert.throws(()=>handoffSelections([quoted],bad));
 }
});

test('handoff attaches only public canonical media for the exact product, variant and SKU',()=>{
 const image='/assets/storefront/hand-off.webp';
 const exact={id:current.product_id,image:'/assets/storefront/model.webp',variants:[{id:current.variant_id,sku:current.sku,image}]};
 const [cart]=handoffSelections([quoted],[current],[exact]);
 assert.equal(cart.image,image);
 assert.equal(cart.price,150000);assert.equal(cart.quantity,2);assert.deepEqual(cart.packDetails,details);
 assert.equal(handoffSelections([{...quoted,image:'/assets/storefront/historic.webp'}],[current],[])[0].image,undefined);
 const from=(variant)=>[{...exact,variants:[variant]}];
 for(const products of [
  [],[{...exact,id:'different-model'}],[exact,exact],
  from({...exact.variants[0],id:'different-variant'}),
  from({...exact.variants[0],sku:'different-sku'}),
  from({...exact.variants[0],sku:undefined}),
  [{...exact,variants:[...exact.variants,...exact.variants]}],
  ...[undefined,null,'','//elsewhere.test/p.webp','https://elsewhere.test/p.webp','/assets/../private.webp','/assets/%2e%2e/private.webp','/api/v1/admin/private.webp','/assets/private.webp?secret=x'].map(image=>from({...exact.variants[0],image})),
 ]) {
  const row=handoffSelections([quoted],[current],products)[0];
  assert.equal(row.image,undefined);
  assert.equal(row.price,150000);assert.equal(row.quantity,2);
 }
});
