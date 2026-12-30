import test from 'node:test';
import assert from 'node:assert/strict';
import {canContinueReviewPage} from '../src/features/accountbiz/review-page-continuation.ts';
const snapshot={revision:'abc:def',count:24,average:4.2};

test('review pages only append when the published-set revision and aggregates agree',()=>{
 assert.equal(canContinueReviewPage(snapshot,{...snapshot}),true);
 assert.equal(canContinueReviewPage(snapshot,{...snapshot,revision:'different:set'}),false);
 assert.equal(canContinueReviewPage(snapshot,{...snapshot,count:23}),false);
 assert.equal(canContinueReviewPage(snapshot,{...snapshot,average:4.1}),false);
 assert.equal(canContinueReviewPage(snapshot,{...snapshot,revision:undefined}),false);
 assert.equal(canContinueReviewPage({...snapshot,revision:undefined},{...snapshot,revision:undefined}),false);
 assert.equal(canContinueReviewPage({...snapshot,revision:''},{...snapshot,revision:''}),false);
});
