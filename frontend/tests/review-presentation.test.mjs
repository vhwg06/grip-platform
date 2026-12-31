import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewPresentation} from '../src/features/storefront/review-presentation.ts';

test('PDP distinguishes a published zero/null aggregate from unresolved or unavailable review data',()=>{
 assert.deepEqual(reviewPresentation(true,undefined,false),{kind:'loading'});
 assert.deepEqual(reviewPresentation(true,undefined,true),{kind:'unavailable'});
 assert.deepEqual(reviewPresentation(true,{count:0,average:null},false),{kind:'empty'});
 assert.deepEqual(reviewPresentation(true,{count:0,average:null},true),{kind:'unavailable'});
 assert.deepEqual(reviewPresentation(false,undefined,false),{kind:'empty'},'fixture mode does not invent reviews');
});
test('PDP price proof and review summary receive one authoritative published count/rating',()=>{
 assert.deepEqual(reviewPresentation(true,{count:24,average:4.25},false),{kind:'published',count:24,average:4.25});
 assert.deepEqual(reviewPresentation(true,{count:1,average:5},false),{kind:'published',count:1,average:5});
 assert.deepEqual(reviewPresentation(true,{count:2,average:null},false),{kind:'published',count:2,average:null},'null average cannot create a fabricated rating');
 assert.deepEqual(reviewPresentation(true,{count:0,average:0},false),{kind:'empty'},'zero count cannot render decorative stars');
});
