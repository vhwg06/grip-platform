export type ReviewEligibility='unknown'|'checking'|'unavailable'|'eligible'|'ineligible'|'submitted';

/** Only an authoritative completed response establishes eligibility or an existing submission. */
export function resolvedReviewEligibility(result:unknown):ReviewEligibility{
 if(!result||typeof result!=='object'||!('eligible' in result)||!('already_submitted' in result)||typeof result.eligible!=='boolean'||typeof result.already_submitted!=='boolean')return 'unavailable';
 return result.already_submitted?'submitted':result.eligible?'eligible':'ineligible';
}

/** Eligibility belongs to the authenticated account whose request was checked. */
export function reviewEligibilityForViewer(status:ReviewEligibility,checkedOwner:string|undefined,viewerId:string|undefined):ReviewEligibility{
 return viewerId&&checkedOwner===viewerId?status:'unknown';
}
