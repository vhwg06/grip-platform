import {api} from './api';
export interface Address {id:string;label:string;contact:string;address:string;primary:boolean}
export interface ProfileDto {id:string;email:string;display_name:string;phone:string}
export type AddressFields=Omit<Address,'id'>;
export const getProfile=()=>api<ProfileDto>('/me/profile');
export const getAddresses=()=>api<Address[]>('/me/addresses');
export const setProfile=(display_name:string,phone:string)=>api<ProfileDto>('/me/profile','PATCH',{display_name,phone});
export const createAddress=(fields:AddressFields)=>api<Address>('/me/addresses','POST',fields);
export const editAddress=(id:string,fields:AddressFields)=>api<Address>('/me/addresses/'+encodeURIComponent(id),'PUT',fields);
export const deleteAddress=(id:string)=>api<void>('/me/addresses/'+encodeURIComponent(id),'DELETE');
