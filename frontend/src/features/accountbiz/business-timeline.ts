import type {Detail} from './b2b-api';
import {displayStatus} from './business-labels.ts';
export interface Stage {key:string;label:string;current:boolean;at?:string}
/** One row per actual observed stage, not per status label. Current state marks the matching row. */
export function requestTimeline(detail:Pick<Detail,'request'|'consultations'|'proposals'|'quotations'>):Stage[]{
  const current=detail.request.status;
  const stages:Stage[]=[];
  const append=(key:string,label:string,at?:string)=>{
    if(stages.some(s=>s.key===key))return;
    stages.push({key,label,current:key===current,...(at?{at}:{})});
  };
  append('submitted','Đã tiếp nhận',detail.request.created_at);
  if(detail.consultations.length)append('consulting',current==='consulting'?displayStatus(current):'Đã trao đổi tư vấn');
  if(detail.proposals.length)append('proposal_shared',displayStatus('proposal_shared'));
  if(detail.quotations.length)append('quotation_issued',displayStatus('quotation_issued'));
  append(current,displayStatus(current));
  return stages;
}
