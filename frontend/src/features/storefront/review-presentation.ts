type Summary={count:number;average:number|null};
export type ReviewPresentation={kind:'empty'}|{kind:'loading'}|{kind:'unavailable'}|({kind:'published'}&Summary);

/** Both PDP social proof and the review section use the same public published aggregate.
 * An unresolved or failed read is not an authoritative zero-review state. */
export function reviewPresentation(live:boolean,summary:Summary|undefined,error:boolean):ReviewPresentation{
 if(!error&&(!live||summary?.count===0))return {kind:'empty'};
 if(summary?.count)return {kind:'published',count:summary.count,average:summary.average};
 if(error)return {kind:'unavailable'};
 return {kind:'loading'};
}
