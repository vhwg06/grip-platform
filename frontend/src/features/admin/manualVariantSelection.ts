import {generationPreviewCurrent,generationVisitCurrent,type GenerationPreviewScope,type GenerationContext} from './variantGenerationScope.ts';
type ManualChoice={key:string;label:string;active:boolean;value:unknown};
type ManualDimension={definition_id:string;active:boolean;values:readonly ManualChoice[]};
export type ManualVariantAck={revision:number;variant_id:string;status:string};
export type ManualVariantIntent={scope:GenerationPreviewScope;payload:{revision:number;selection:Record<string,unknown>;sku:string;label:string|null};combinationLabel:string};
export function manualVariantCurrent(scope:GenerationPreviewScope,now:GenerationContext):boolean{
 return Number.isSafeInteger(scope.revision)&&scope.revision>0&&generationPreviewCurrent(scope,now,scope.revision);
}
/** Resolve exactly one complete selection from the current ordered schema,
 * preserving typed source values. Canonical identity remains server-owned. */
export function captureManualVariantIntent(scope:GenerationPreviewScope,now:GenerationContext,dimensions:readonly ManualDimension[],picked:Readonly<Record<string,string>>,sku:string,label:string):ManualVariantIntent|undefined{
 if(!manualVariantCurrent(scope,now)||!sku.trim()||Object.keys(picked).length!==dimensions.length)return;
 const seen=new Set<string>(),entries:[string,unknown][]=[],labels:string[]=[];
 for(const dim of dimensions){
  const id=dim.definition_id;
  if(!dim.active||seen.has(id)||!Object.hasOwn(picked,id))return;
  const matches=dim.values.filter(value=>value.key===picked[id]);
  if(matches.length!==1||!matches[0].active||matches[0].value===undefined)return;
  seen.add(id);entries.push([id,matches[0].value]);labels.push(matches[0].label);
 }
 return {scope:{...scope},payload:{revision:scope.revision,selection:JSON.parse(JSON.stringify(Object.fromEntries(entries))) as Record<string,unknown>,sku:sku.trim(),label:label.trim()||null},combinationLabel:labels.join(' · ')||'Tiêu chuẩn'};
}
type ManualDecision='ignore'|'install'|'read-required';
export function manualVariantAcknowledgement(scope:GenerationPreviewScope,now:GenerationContext,ack:ManualVariantAck|null|undefined):ManualDecision{
 if(!manualVariantCurrent(scope,now))return 'ignore';
 return ack?.status==='created'&&Number.isSafeInteger(ack.revision)&&ack.revision===scope.revision+1&&typeof ack.variant_id==='string'&&!!ack.variant_id.trim()?'install':'read-required';
}
/** A post-create refresh must still be the one started after this ACK.
 * A newer valid revision may be observed, but never a superseded read. */
export function manualPostAckReadCurrent(scope:GenerationPreviewScope,now:GenerationContext,reloadSequence:number,ackRevision:number):boolean{
 return generationVisitCurrent(scope,now)&&now.readFresh&&!now.loading&&!now.disabled&&now.sequence===reloadSequence&&reloadSequence===scope.sequence+1&&ackRevision===scope.revision+1&&Number.isSafeInteger(now.revision)&&now.revision>=ackRevision;
}
/** Only exact documented domain rejections from the create command prove
 * this submission did not persist. Any other outcome requires a fresh read. */
export function manualCreateRejectionCanEdit(status:unknown,code:unknown):boolean{
 return status===409&&(code==='DUPLICATE_VARIANT_COMBINATION'||code==='SKU_ALREADY_EXISTS')||
  status===422&&(code==='INVALID_SKU'||code==='INVALID_DIMENSION_VALUE'||code==='MASTER_INACTIVE'||code==='VARIANT_COMBINATION_LIMIT_EXCEEDED');
}
