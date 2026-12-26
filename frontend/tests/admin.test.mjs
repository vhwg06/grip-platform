import test from 'node:test';import assert from 'node:assert/strict';
import {makeCatalogRepository,blankDraft,missingForPublish,slugify,filterProducts} from '../src/features/admin/catalog.ts';
import {previewCombinations,selectedCombinations,canonical} from '../src/features/admin/variantEngine.ts';
import {makeWorkbench} from '../src/features/admin/workbench.ts';
import {newPromo,promoStatus,validatePromo} from '../src/features/admin/promoModel.ts';
const mem=()=>{const s=new Map();return {getItem:k=>s.get(k)??null,setItem:(k,v)=>s.set(k,v)}};
const variant=(sku='TEST')=>({id:'var1',label:'Tiêu chuẩn',sku,stock:0,price:100000,active:true,selection:{}});
const draft=(changes={})=>({...blankDraft(),name:'Đèn Mộc',category:'Đèn',variants:[variant()],...changes});
test('create draft normalizes Vietnamese slug; duplicate slug/SKU and stale revision leave original intact',()=>{
 const repo=makeCatalogRepository(mem()),p=repo.save(draft());assert.equal(p.slug,'den-moc');
 assert.throws(()=>repo.save(draft({slug:'den-moc',variants:[]})),/Đường dẫn/);
 assert.throws(()=>repo.save(draft({name:'Khác',variants:[variant('  teSt  ')]})),/SKU/);
 const next=repo.save({...p,name:'Tên mới'},p.id,p.revision);assert.equal(next.slug,p.slug);assert.throws(()=>repo.save({...p,name:'X'},p.id,p.revision),/thay đổi/);assert.equal(repo.get(p.id).name,'Tên mới');
 assert.equal(filterProducts(repo.list(),'ten moi','draft')[0].id,p.id);
});
test('one-way lifecycle; explicit default and primary required; cannot revive/discard identity',()=>{
 const s=mem(),repo=makeCatalogRepository(s),p=repo.save(draft());assert.ok(missingForPublish(p).includes('ảnh chính'));
 assert.throws(()=>repo.save({...p,status:'published'},p.id,p.revision),/đăng bán/);
 const active=repo.save({...p,defaultVariantId:'var1',primaryImage:'fixture.png',status:'published'},p.id,p.revision);
 assert.throws(()=>repo.save({...active,status:'draft'},p.id,active.revision),/trạng thái/);
 assert.throws(()=>repo.save({...active,slug:'changed'},p.id,active.revision),/Đường dẫn/);
 const end=repo.save({...active,status:'archived'},p.id,active.revision);
 assert.throws(()=>repo.save({...end,status:'published'},p.id,end.revision),/trạng thái/);
 assert.equal(makeCatalogRepository(s).get(p.id).status,'archived');assert.equal(typeof repo.remove,'undefined');
});
test('new products are Draft only, invalid prices and duplicate canonical tuple rejected',()=>{
 const r=makeCatalogRepository();assert.throws(()=>r.save(draft({status:'published'})),/bản nháp/);
 assert.throws(()=>r.save(draft({variants:[{...variant(),price:-1}]})),/Giá/);
 assert.throws(()=>r.save(draft({variants:[variant('a'),{...variant('b'),id:'var2'}]})),/Tổ hợp/);
});
test('selected generation is idempotent and bounded before materializing every combination',()=>{
 const make=(key,n)=>({key,label:key,options:Array.from({length:n},(_,i)=>({code:'c'+i,label:'L'+i}))});
 const d=[make('color',11),make('size',10)];const preview=previewCombinations(d,[]);assert.equal(preview.total,110);assert.equal(preview.warning,true);
 const key=canonical(d,{color:'c0',size:'c1'});assert.equal(canonical([...d].reverse(),{size:'c1',color:'c0'}),key);
 const first=selectedCombinations(d,[],[key,key,'invalid']);assert.equal(first.added.length,1);assert.deepEqual(first.invalid,['invalid']);
 assert.equal(selectedCombinations(d,[first.added[0].selection],[key]).added.length,0);
 assert.throws(()=>previewCombinations([make('color',101),make('size',10)],[]),/1.000/);
 const big=[make('values',501)];assert.throws(()=>selectedCombinations(big,[],previewCombinations(big,[]).rows.map(x=>x.key)),/500/);
});
test('operator cannot remove final privileged admin or silently reject a review without a reason',()=>{
 const admin=makeWorkbench('access',mem());assert.throws(()=>admin.transition('minh','removed','test'),/cuối cùng/);
 const reviews=makeWorkbench('reviews',mem());assert.throws(()=>reviews.transition('r-moc','rejected'),/lý do/);
 const row=reviews.transition('r-moc','rejected','Không liên quan');assert.equal(row.history.length,1);assert.throws(()=>reviews.transition('r-moc','published'),/Không hỗ trợ/);
});
test('coupon normalized, range and date validation, time-derived status not manually set',()=>{
 const d={...newPromo('coupon'),name:' Demo ',code:'  summer10 ',value:10,valid_from:'2026-04-01T00:00:00Z',valid_until:'2026-05-01T00:00:00Z'};const x=validatePromo(d,[]);assert.equal(x.code,'SUMMER10');
 const p={...x,id:'one',active:true,usage_count:0};assert.equal(promoStatus(p,Date.parse('2026-03-01')),'Sắp tới');assert.equal(promoStatus(p,Date.parse('2026-04-01')),'Đang áp dụng');assert.equal(promoStatus(p,Date.parse('2026-05-01')),'Đã hết hạn');
 assert.throws(()=>validatePromo({...d,code:'summer10'},[p]),/được sử dụng/);assert.throws(()=>validatePromo({...d,value:101},[]),/giảm/);
});
