type ReviewPageIdentity={revision?:string;count:number;average:number|null};

/** Do not merge offset pages across a known or unverified published-set change.
 * Revision is a public-set change detector, not an authorization token. */
export function canContinueReviewPage(current:ReviewPageIdentity,next:ReviewPageIdentity):boolean{
 return typeof current.revision==='string'&&current.revision.length>0&&current.revision===next.revision&&current.count===next.count&&current.average===next.average;
}
