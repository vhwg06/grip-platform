import test from 'node:test';
import assert from 'node:assert/strict';
import {resolvedReviewEligibility,reviewEligibilityForViewer} from '../src/features/accountbiz/review-eligibility.ts';

test('completed review eligibility responses distinguish eligibility and existing submissions',()=>{
 assert.equal(resolvedReviewEligibility({eligible:true,already_submitted:false}),'eligible');
 assert.equal(resolvedReviewEligibility({eligible:false,already_submitted:false}),'ineligible');
 assert.equal(resolvedReviewEligibility({eligible:false,already_submitted:true}),'submitted');
 assert.equal(resolvedReviewEligibility({eligible:false}),'unavailable');
 assert.equal(resolvedReviewEligibility(null),'unavailable');
});
test('review eligibility failure remains unverified and status is account-bound',()=>{
 assert.equal(reviewEligibilityForViewer('unavailable','a','a'),'unavailable');
 assert.equal(reviewEligibilityForViewer('checking','a','a'),'checking');
 assert.equal(reviewEligibilityForViewer('submitted','a','b'),'unknown');
 assert.equal(reviewEligibilityForViewer('eligible','a',undefined),'unknown');
});
