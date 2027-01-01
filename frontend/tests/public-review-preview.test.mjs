import test from 'node:test';
import assert from 'node:assert/strict';
import {PUBLIC_REVIEW_PREVIEW_LIMIT,publicReviewPreview} from '../src/features/accountbiz/public-review-preview.ts';

const row=(id,rating=4)=>({id,product_id:'moc',rating,title:'',body:'Trải nghiệm thật',published_at:'2027-01-01T00:00:00+00:00',author_display:'Khách hàng GRIP',verified_purchase:true});
const page=(reviews=[row('a'),row('b',5),row('c',3)],count=reviews.length,average=count===0?null:4)=>({count,average,revision:'public-revision',next_offset:count>3?3:null,reviews});
test('PDP preview preserves one authoritative aggregate and bounded published rows, with safe fields and blank title',()=>{
 assert.equal(PUBLIC_REVIEW_PREVIEW_LIMIT,3);
 const p=publicReviewPreview('moc',page(undefined,7,4.6));assert.equal(p.productId,'moc');assert.equal(p.count,7);assert.equal(p.average,4.6);
 assert.deepEqual(p.reviews.map(r=>r.id),['a','b','c']);assert.equal(p.reviews[0].title,'');assert.equal(p.reviews[0].verified_purchase,true);
 assert.ok(!Object.hasOwn(p.reviews[0],'product_id'));
 assert.deepEqual(publicReviewPreview('moc',page([],0,null)).reviews,[]);
});
test('PDP preview fails closed on malformed aggregate/page/rows, stale product, private/pending fields or duplicate ids',()=>{
 const mutations=[
  {...page(),count:-1},{...page(),count:2},{...page(),average:0},{...page(),average:NaN},{...page(),revision:''},{...page(),next_offset:3},{...page([],0,null),average:0},
  ...[{product_id:'noma'},{rating:0},{rating:2.5},{body:''},{body:'x'.repeat(4001)},{title:'x'.repeat(141)},{published_at:'bad'},{published_at:'1'},{author_display:'private name'},{verified_purchase:false},{owner_id:'private'},{state:'pending'}].map(change=>page([{...row('a'),...change}],1,4)),
  page([row('a'),row('a')],2,4),
 ];
 for(const value of mutations)assert.throws(()=>publicReviewPreview('moc',value),/Dữ liệu đánh giá không hợp lệ/);
});
