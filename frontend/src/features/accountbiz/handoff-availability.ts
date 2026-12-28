import type {Line,PackDetails} from './b2b-api';
export interface HandoffShortage {
 product_id:string;variant_id:string;name:string;sku:string;label:string;pack:string;pack_details:PackDetails|null;
 required_quantity:number;available_quantity:number;
}
const record=(v:unknown):v is Record<string,unknown>=>!!v&&typeof v==='object'&&!Array.isArray(v);
const nonempty=(v:unknown):v is string=>typeof v==='string'&&v.trim().length>0;
function validPack(v:unknown):v is PackDetails|null{
 return v===null||record(v)&&nonempty(v.reference_id)&&nonempty(v.name)&&nonempty(v.selling_unit)&&nonempty(v.base_unit)&&typeof v.quantity==='number'&&Number.isFinite(v.quantity)&&v.quantity>0;
}
/** Consumers never infer availability from an unrecognized error body or display
 * another selection. Current selling units are supplied by server, not expanded. */
export function parseHandoffShortages(body:unknown,quoted:readonly Line[]):HandoffShortage[]|null{
 if(!record(body)||body.code!=='HANDOFF_INSUFFICIENT_STOCK'||!Array.isArray(body.shortages)||!body.shortages.length||body.shortages.length>quoted.length)return null;
 const out:HandoffShortage[]=[],seen=new Set<string>();
 for(const item of body.shortages){
  if(!record(item)||!nonempty(item.product_id)||!nonempty(item.variant_id)||!nonempty(item.name)||!nonempty(item.sku)||typeof item.label!=='string'||typeof item.pack!=='string'||!validPack(item.pack_details)
   ||typeof item.required_quantity!=='number'||!Number.isSafeInteger(item.required_quantity)||item.required_quantity<1
   ||typeof item.available_quantity!=='number'||!Number.isSafeInteger(item.available_quantity)||item.available_quantity<0||item.available_quantity>=item.required_quantity)return null;
  const key=JSON.stringify([item.product_id,item.variant_id]),match=quoted.filter(l=>l.product_id===item.product_id&&l.variant_id===item.variant_id);
  if(seen.has(key)||match.length!==1||match[0].sku!==item.sku||match[0].quantity!==item.required_quantity)return null;
  seen.add(key);
  out.push({product_id:item.product_id,variant_id:item.variant_id,name:item.name,sku:item.sku,label:item.label,pack:item.pack,pack_details:item.pack_details,required_quantity:item.required_quantity,available_quantity:item.available_quantity});
 }
 return out;
}
export const shortageUnit=(row:HandoffShortage)=>row.pack_details?.selling_unit??'đơn vị bán';
