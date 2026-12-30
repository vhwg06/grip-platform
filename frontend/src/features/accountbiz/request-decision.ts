export type RequestDecisionIntent =
 | {kind:'revision';requestId:string;note:string}
 | {kind:'accept'|'decline';requestId:string;quotationId:string};

/** Only an explicit supported action with its own required references may
 * become a request decision. Unknown/cancelled actions are not declines. */
export function captureRequestDecision(
 action:string,requestId:string|undefined,quotationId:string|undefined,note:string
):RequestDecisionIntent|null{
 if(!requestId)return null;
 if(action==='revision'){
  const trimmed=note.trim();
  return trimmed.length>=2?{kind:'revision',requestId,note:trimmed}:null;
 }
 if((action==='accept'||action==='decline')&&quotationId)return {kind:action,requestId,quotationId};
 return null;
}

export function matchesDecisionContext(
 intent:RequestDecisionIntent,requestId:string|undefined,quotationId:string|undefined
):boolean {
 return requestId===intent.requestId&&(intent.kind==='revision'||quotationId===intent.quotationId);
}

export function matchesDecisionResponse(intent:RequestDecisionIntent,responseRequestId:string|undefined):boolean{
 return responseRequestId===intent.requestId;
}

/** A conflict means the previously displayed actions are no longer reliable.
 * Refresh the canonical request only; never repeat the submitted decision. */
export async function handleDecisionFailure(
 status:number|undefined,isCurrent:()=>boolean,showError:()=>void,refreshDetail:()=>Promise<void>
):Promise<void>{
 if(!isCurrent())return;
 if(status===409)await refreshDetail();
 else showError();
}
