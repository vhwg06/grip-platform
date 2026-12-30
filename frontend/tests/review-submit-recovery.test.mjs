import test from 'node:test';
import assert from 'node:assert/strict';
import {recoveryAfterEligibility,canSubmitReview} from '../src/features/accountbiz/review-submit-recovery.ts';

test('an unconfirmed submit blocks another POST until authoritative eligibility is rechecked',()=>{
 assert.equal(canSubmitReview('eligible','idle'),true);
 assert.equal(canSubmitReview('eligible','checking'),false);
 for(const state of ['unknown','checking','unavailable'])assert.equal(recoveryAfterEligibility('checking',state),'checking');
 const retry=recoveryAfterEligibility('checking','eligible');
 assert.equal(retry,'retry-ready');assert.equal(canSubmitReview('eligible',retry),true);
});
test('existing submission or confirmed ineligibility cannot allow another submission',()=>{
 const recorded=recoveryAfterEligibility('checking','submitted'),blocked=recoveryAfterEligibility('checking','ineligible');
 assert.equal(recorded,'recorded');assert.equal(blocked,'blocked');
 assert.equal(canSubmitReview('submitted',recorded),false);assert.equal(canSubmitReview('ineligible',blocked),false);
 assert.equal(canSubmitReview('eligible',recorded),false);assert.equal(canSubmitReview('eligible',blocked),false);
 assert.equal(recoveryAfterEligibility('idle','eligible'),'idle');
});
