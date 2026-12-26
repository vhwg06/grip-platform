import { writable, get } from 'svelte/store';
import { LIVE, api } from './api';
import { loadValue, saveValue, isRecord } from './storage';

export type QuoteItem = {name:string;quantity:number;unit_price_vnd:number};
export interface BusinessRequest {
  quote?: {items:QuoteItem[];delivery_vnd:number}; id: string; company:string; contact_name:string; email:string; brief:string; status:string; created_at:string;
}
export type Intake = Pick<BusinessRequest,'company'|'contact_name'|'email'|'brief'>;
const initial: BusinessRequest[] = [{
  id:'BS-1024', company:'GRIP Studio', contact_name:'Minh Anh', email:'hien@example.test',
  brief:'Tư vấn lựa chọn POÄNG và LÖVBACKEN cho khu tiếp khách.', status:'quotation_issued', quote:{items:[{name:'POÄNG',quantity:2,unit_price_vnd:3190000},{name:'LÖVBACKEN',quantity:1,unit_price_vnd:2480000}],delivery_vnd:0}, created_at:'2026-10-24T09:00:00Z',
}];
const isList = (v:unknown): v is BusinessRequest[] => Array.isArray(v) && v.length <= 100
  && v.every(x => isRecord(x) && ['id','company','contact_name','email','brief','status','created_at'].every(k=>typeof x[k]==='string'));
const key = 'grip:v1:demo-business-requests';
export const requests = writable<BusinessRequest[]>(LIVE ? [] : loadValue(key, initial, isList));
if (!LIVE) requests.subscribe(x => saveValue(key,x));
export async function refreshRequests() {
  if (LIVE) requests.set(await api<BusinessRequest[]>('/business/requests'));
}
export async function submitRequest(body:Intake):Promise<BusinessRequest> {
  const row = LIVE ? await api<BusinessRequest>('/business/requests','POST',body) : {
    ...body,id:'BS-'+crypto.randomUUID().slice(0,8).toUpperCase(),status:'submitted',created_at:new Date().toISOString(),
  };
  requests.update(rows=>[row,...rows.filter(x=>x.id!==row.id)].slice(0,100)); return row;
}
export async function requestRevision(id:string, brief:string) {
  const row = get(requests).find(x=>x.id===id);
  if (!row) throw Error('Không tìm thấy yêu cầu.');
  const changed = LIVE ? await api<BusinessRequest>('/business/requests/'+encodeURIComponent(id),'PATCH',{brief})
    : {...row,brief,status:'revision_requested'};
  requests.update(xs=>xs.map(x=>x.id===id?changed:x));
}
export function demoDecision(id:string, status:'accepted'|'declined') {
  if (LIVE) throw Error('Đây không phải thao tác được hỗ trợ trên API.');
  requests.update(xs=>xs.map(x=>x.id!==id?x:{...x,status}));
}
export const statusName = (status:string) => ({
  submitted:'Đã gửi', contacted:'Đang tư vấn', active:'Đang xử lý', quotation_issued:'Đã có báo giá',
  revision_requested:'Đã yêu cầu điều chỉnh', revision_submitted:'Đã gửi bản sửa', accepted:'Đã chấp nhận',
  declined:'Đã từ chối', completed:'Hoàn tất', closed:'Đã đóng',
}[status] ?? status);

export function issueDemoQuote(id:string,items:QuoteItem[],delivery_vnd=0) {
 if (LIVE || !items.length || items.some(i=>!i.name.trim()||!Number.isSafeInteger(i.quantity)||i.quantity<1||!Number.isSafeInteger(i.unit_price_vnd)||i.unit_price_vnd<0)||!Number.isSafeInteger(delivery_vnd)||delivery_vnd<0) return;
 requests.update(rows=>rows.map(row=>row.id===id?{...row,status:'quotation_issued',quote:{items:items.map(i=>({...i})),delivery_vnd}}:row));
}
