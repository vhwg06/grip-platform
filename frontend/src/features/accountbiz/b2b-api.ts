import {api} from './api';
export interface IntakeDto {business_id:string;request_type:'planning_help'|'order_assistance';summary:string;requirements:string;budget_note:string;preferred_contact:string}
export interface RequestDto extends IntakeDto{id:string;owner_id:string;status:string;created_at:string;updated_at:string}
export interface PackDetails{reference_id:string;name:string;selling_unit:string;base_unit:string;quantity:number}
export interface Line{product_id:string;variant_id:string;sku:string;label:string;name:string;pack?:string;pack_details?:PackDetails|null;quantity:number;quoted_unit_price_vnd:number}
export type CurrentHandoffLine=Omit<Line,'quoted_unit_price_vnd'>&{current_unit_price_vnd:number;pack:string};
export interface Quote{id:string;proposal_id:string;business_id:string;lines:Line[];total_vnd:number;status:string;valid_until:string;issued_at:string}
export interface Detail {request:RequestDto;consultations:{id:string;channel:string;scheduled_at:string|null;outcome:string;created_at:string}[];proposals:{id:string;version:number;summary:string;lines:Line[];status:string;shared_at:string|null}[];quotations:Quote[];revisions:{id:string;note:string;created_at:string}[];handoff:null|{id:string;request_id:string;business_id:string;proposal_id:string;quotation_id:string;accepted_by:string;order_id:string|null;created_at:string}}
const base='/business/requests';
export const listRequests=(business:string)=>api<RequestDto[]>(base+'?business_id='+encodeURIComponent(business));
export const createRequest=(body:IntakeDto)=>api<RequestDto>(base,'POST',body);
export const readRequest=(id:string)=>api<Detail>(base+'/'+encodeURIComponent(id));
export const currentHandoff=(id:string)=>api<{lines:CurrentHandoffLine[];quoted_total_vnd:number;current_merchandise_vnd:number}>(base+'/'+encodeURIComponent(id)+'/handoff/current','GET',undefined,true);
export const reviseRequest=(id:string,note:string)=>api<Detail>(base+'/'+encodeURIComponent(id)+'/revisions','POST',{note});
export const decide=(id:string,quote:string,accept:boolean)=>api<Detail>(base+'/'+encodeURIComponent(id)+'/'+(accept?'accept':'decline'),'POST',{quotation_id:quote});
export {displayStatus,displayChannel} from './business-labels';
