import {api} from './api';
import {activeBusinessContext,businessContextKey} from './business-context-selection';
export type BusinessRole='owner'|'admin'|'member';
export interface Business {id:string;name:string;status:'active'|'inactive';role:BusinessRole}
export interface Member {account_id:string;display_name:string;role:BusinessRole}
export interface Invite{id:string;business_id:string;business_name?:string;email:string;role:'admin'|'member';status:string;expires_at:string}
export interface BusinessDetail{business:Business;members:Member[];invitations:Invite[]}
const base='/membership/businesses';
export const myBusinesses=()=>api<Business[]>(base);
export const membershipsInbox=()=>api<Invite[]>('/membership/invitations');
export const businessDetail=(id:string)=>api<BusinessDetail>(base+'/'+encodeURIComponent(id));
export const createBusiness=(name:string)=>api<Business>(base,'POST',{name});
export const renameBusiness=(id:string,name:string)=>api<void>(base+'/'+encodeURIComponent(id),'PATCH',{name});
export const deactivateBusiness=(id:string)=>api<void>(base+'/'+encodeURIComponent(id)+'/deactivate','POST',{accept:true});
export const inviteMember=(id:string,email:string,role:'admin'|'member')=>api<Invite>(base+'/'+encodeURIComponent(id)+'/invitations','POST',{email,role});
export const resolveInvitation=(id:string,accept:boolean)=>api<void>('/membership/invitations/'+encodeURIComponent(id),'POST',{accept});
export const changeRole=(id:string,account_id:string,role:'admin'|'member')=>api<void>(base+'/'+encodeURIComponent(id)+'/members/'+encodeURIComponent(account_id),'PATCH',{role});
export const removeMember=(id:string,account_id:string)=>api<void>(base+'/'+encodeURIComponent(id)+'/members/'+encodeURIComponent(account_id),'DELETE');
export const transferOwner=(id:string,account_id:string)=>api<void>(base+'/'+encodeURIComponent(id)+'/transfer','POST',{account_id,confirm:true});
export function chooseContext(account:string,id:string){try{sessionStorage.setItem(businessContextKey(account),id);}catch{/* session-only preference */}}
export function readContext(account:string, businesses:Business[]):Business|null {
 return activeBusinessContext(businesses,()=>sessionStorage.getItem(businessContextKey(account)));
}
