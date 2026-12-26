import test from 'node:test';
import assert from 'node:assert/strict';
import { products,selectProducts,formatPrice } from '../src/features/storefront/catalog.ts';
const f={category:'all',q:'',material:'',maxPrice:null,sort:'relevant'};
test('default variants are explicit unique combinations; packs never set cart qty',()=>{
 for(const p of products){assert.ok(p.variants.find(v=>v.id===p.defaultVariantId));assert.equal(new Set(p.variants.map(v=>JSON.stringify([v.finish,v.size,v.pack]))).size,p.variants.length);assert.ok(p.variants.every(v=>!('quantity' in v)))}
});
test('mock shopper filters combine and sorting never mutates source order',()=>{
 assert.deepEqual(selectProducts(products,{...f,q:'ghe bang moc'}).map(p=>p.id),['moc']);
 assert.deepEqual(selectProducts(products,{...f,maxPrice:2500000,material:'Vải dệt'}).map(p=>p.id),['noma']);
 assert.equal(selectProducts(products,{...f,sort:'price-asc'})[0].id,'noma');
 assert.equal(products[0].id,'moc');assert.equal(formatPrice(3190000),'3.190.000₫');
});
