import assert from 'node:assert/strict';
import test from 'node:test';
import {canShowDegradedPublicReviews,reviewAuthor,anonymousReviewPageRequest,anonymousReviewProductRequest,publicReviewProductProjection} from '../src/features/accountbiz/public-review-session.ts';

test('only exact public reviews route and explicit transient Account status may use degraded public reading',()=>{
 for(const status of [500,502,503,504])assert.equal(canShowDegradedPublicReviews('/engagement/reviews',status),true);
 for(const status of [undefined,200,400,401,403,404,429])assert.equal(canShowDegradedPublicReviews('/engagement/reviews',status),false);
 for(const route of ['/account','/saved','/engagement/saved','/engagement/reviews/detail','/engagement/reviews-other','/business'])assert.equal(canShowDegradedPublicReviews(route,503),false);
});
test('degraded public-only mode never exposes cached or changing viewers as review author',()=>{
 const first={id:'first'},next={id:'next'};
 for(const viewer of [first,next,null])assert.equal(reviewAuthor(true,viewer),null);
 assert.equal(reviewAuthor(false,first),first);
 assert.equal(reviewAuthor(false,next),next);
 assert.equal(reviewAuthor(false,null),null);
});
test('degraded read descriptors permit exact anonymous public product and review GETs only',()=>{
 const init={method:'GET',credentials:'omit',redirect:'error',cache:'no-store',headers:{Accept:'application/json'}};
 assert.deepEqual(anonymousReviewPageRequest('model-1'),{path:'/engagement/products/model-1/reviews',init});
 assert.deepEqual(anonymousReviewPageRequest('model-1',20),{path:'/engagement/products/model-1/reviews?offset=20',init});
 assert.deepEqual(anonymousReviewProductRequest('model-1'),{path:'/products/model-1',init});
 assert.equal(anonymousReviewProductRequest(''),undefined);
 assert.equal(anonymousReviewPageRequest(''),undefined);
 assert.equal(anonymousReviewPageRequest('model-1',-1),undefined);
 assert.equal(anonymousReviewPageRequest('model-1',1_000_001),undefined);
});
test('degraded product card retains exact current public identity and supported display fields',()=>{
 const product={id:'model-1',slug:'model-one',name:'Product',description:'Description',image:'/assets/product.png',variant_count:1};
 assert.deepEqual(publicReviewProductProjection('model-1',product),{id:'model-1',slug:'model-one',name:'Product',description:'Description',image:''});
 assert.equal(publicReviewProductProjection('other',product),undefined);
 assert.equal(publicReviewProductProjection('model-1',null),undefined);
 assert.equal(publicReviewProductProjection('model-1',{...product,slug:''}),undefined);
 assert.equal(publicReviewProductProjection('model-1',{...product,image:null}).image,'');
});
