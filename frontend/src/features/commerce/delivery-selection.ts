import type {DeliveryOption,FulfillmentInput} from './checkout-state';

export type DeliverySelectionRecovery = {
 selection:FulfillmentInput;
 reason:'service'|'slot'|null;
};

/** Reconcile only a successful, current-zone availability response.
 * Never auto-select a different service/date or reuse old assembly consent. */
export function reconcileDeliverySelection(
 selection:FulfillmentInput,options:readonly DeliveryOption[]
):DeliverySelectionRecovery {
 if(!selection.option_id)return {selection,reason:null};
 const option=options.find(o=>o.id===selection.option_id&&o.zone===selection.zone);
 if(!option||option.method!==selection.method||!option.slots.length){
  return {selection:{...selection,option_id:'',method:'',slot:'',
   assembly_lines:[],assembly_unit_fee_vnd:null,assembly_consent_key:null,alternate_collector:''},reason:'service'};
 }
 if(selection.slot&&!option.slots.includes(selection.slot)){
  return {selection:{...selection,slot:'',assembly_consent_key:null},reason:'slot'};
 }
 return {selection,reason:null};
}
