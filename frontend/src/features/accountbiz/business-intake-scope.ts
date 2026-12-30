import type {IntakeDto,RequestDto} from './b2b-api';

export interface IntakeOrigin{
 source:string;product:string|null;variant:string|null;qty:string|null;slug:string|null;
}
export interface IntakeDraft {
 title:string;requirements:string;budget:string;contact:string;usage:string;qty:string;
}

/** Purpose/type/step are intentionally absent: they are steps within one
 * intake, not a different customer/business/source intent. */
export function intakeScopeKey(actorId:string,businessId:string,origin:IntakeOrigin):string{
 return JSON.stringify([actorId,businessId,origin.source,origin.product,origin.variant,origin.qty,origin.slug]);
}

export function initialIntakeDraft(origin:IntakeOrigin,defaultContact:string):IntakeDraft{
 return {title:'',requirements:'',budget:'',contact:defaultContact,
  usage:origin.source==='product'?[origin.product,origin.variant].filter(Boolean).join(' · ').slice(0,200):'',
  qty:origin.source==='product'?(origin.qty??'').slice(0,120):''};
}

/** In-memory comparison only; never persisted or exposed. */
export function intakeDraftFingerprint(draft:IntakeDraft):string{
 return JSON.stringify([draft.title,draft.requirements,draft.budget,draft.contact,draft.usage,draft.qty]);
}

export function buildIntakePayload(businessId:string,type:'planning'|'order',draft:IntakeDraft,source:string,guideSlug?:string):IntakeDto{
 return {
  business_id:businessId,request_type:type==='order'?'order_assistance':'planning_help',
  summary:draft.title.trim(),
  requirements:[draft.requirements.trim(),draft.usage&&'Không gian / sản phẩm: '+draft.usage,draft.qty&&'Quy mô: '+draft.qty,
   source&&'Ngữ cảnh: '+source,guideSlug&&'Hướng dẫn: '+guideSlug].filter(Boolean).join('\n'),
  budget_note:draft.budget.trim(),preferred_contact:draft.contact.trim()
 };
}

export function matchesCreatedIntake(
 actorId:string,payload:Pick<IntakeDto,'business_id'|'request_type'>,
 result:Pick<RequestDto,'id'|'owner_id'|'business_id'|'request_type'>|null|undefined
):boolean{
 return typeof result?.id==='string'&&!!result.id.trim()&&result.owner_id===actorId&&
  result.business_id===payload.business_id&&result.request_type===payload.request_type;
}
