import type {ReviewEligibility} from './review-eligibility';

export type ReviewSubmissionRecovery='idle'|'checking'|'retry-ready'|'recorded'|'blocked';

/** After an unconfirmed submission, only an authoritative new read may permit an explicit retry. */
export function recoveryAfterEligibility(recovery:ReviewSubmissionRecovery,eligibility:ReviewEligibility):ReviewSubmissionRecovery{
 if(recovery!=='checking')return recovery;
 if(eligibility==='eligible')return 'retry-ready';
 if(eligibility==='submitted')return 'recorded';
 if(eligibility==='ineligible')return 'blocked';
 return 'checking';
}
export function canSubmitReview(eligibility:ReviewEligibility,recovery:ReviewSubmissionRecovery):boolean{
 return eligibility==='eligible'&&(recovery==='idle'||recovery==='retry-ready');
}
