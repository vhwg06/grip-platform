/** Staged dimension ordering changes only display order or the explicit list
 * of allowed values. Stable IDs/option keys and raw typed values are retained. */
export type OrderChoice={key:string;label:string;active:boolean;value:unknown};
export type OrderDimension={definition_id:string;role:string;label:string;values:OrderChoice[]};
export type DimensionOrderDraft={productId:string;revision:number;dimensions:OrderDimension[]};
type Direction=-1|1;
export function beginDimensionOrder(productId:string,revision:number,dimensions:readonly OrderDimension[]):DimensionOrderDraft{
 return {productId,revision,dimensions:dimensions.map(d=>({definition_id:d.definition_id,role:d.role,label:d.label,values:d.values.map(v=>({...v}))}))};
}
function move<T>(items:readonly T[],index:number,direction:Direction):T[]{
 const result=[...items],next=index+direction;
 if(index>=0&&index<items.length&&next>=0&&next<items.length)[result[index],result[next]]=[result[next],result[index]];
 return result;
}
export function moveOrderedDimension(draft:DimensionOrderDraft,id:string,direction:Direction):DimensionOrderDraft{
 return {...draft,dimensions:move(draft.dimensions,draft.dimensions.findIndex(d=>d.definition_id===id),direction)};
}
export function moveOrderedValue(draft:DimensionOrderDraft,id:string,key:string,direction:Direction):DimensionOrderDraft{
 return {...draft,dimensions:draft.dimensions.map(d=>d.definition_id===id?{...d,values:move(d.values,d.values.findIndex(v=>v.key===key),direction)}:d)};
}
export function removeOrderedValue(draft:DimensionOrderDraft,id:string,key:string):DimensionOrderDraft{
 return {...draft,dimensions:draft.dimensions.map(d=>d.definition_id===id&&d.values.length>1?{...d,values:d.values.filter(v=>v.key!==key)}:d)};
}
const identity=(dimensions:readonly OrderDimension[])=>JSON.stringify(dimensions.map(d=>[d.definition_id,d.role,d.values.map(v=>v.key)]));
export function canSaveDimensionOrder(draft:DimensionOrderDraft,productId:string,revision:number,original:readonly OrderDimension[]):boolean{
 if(draft.productId!==productId||draft.revision!==revision||draft.dimensions.length!==original.length)return false;
 const ids=new Set(draft.dimensions.map(d=>d.definition_id));
 if(ids.size!==original.length)return false;
 const valid=draft.dimensions.every(d=>{
  const old=original.find(o=>o.definition_id===d.definition_id);
  const keys=new Set(d.values.map(v=>v.key));
  return !!old&&old.role===d.role&&keys.size>0&&keys.size===d.values.length&&d.values.every(v=>old.values.some(o=>o.key===v.key));
 });
 return valid&&identity(draft.dimensions)!==identity(original);
}
export function dimensionOrderPayload(draft:DimensionOrderDraft){
 return draft.dimensions.map(d=>({definition_id:d.definition_id,role:d.role,values:d.values.map(v=>v.value)}));
}
