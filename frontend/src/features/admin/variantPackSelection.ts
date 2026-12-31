import {generationPreviewCurrent,generationVisitCurrent,type GenerationPreviewScope,type GenerationContext} from './variantGenerationScope.ts';
export type PackDetails={reference_id:string;name:string;selling_unit:string;base_unit:string;quantity:number};
type PackRef={id:string;kind:string;active:boolean;name:string;selling_unit:string|null;base_unit:string|null;quantity:number|null};
type PackRow={variant_id:string;pack_details?:PackDetails|null};
export type VariantPackScope=GenerationPreviewScope&{variantId:string;currentPackId:string|null};
export type VariantPackIntent={scope:VariantPackScope;payload:{revision:number;pack_id:string}};
export type VariantPackAck={revision:number;variant_id:string;pack_id:string;pack:string};
export function packReferenceId(details:PackDetails|null|undefined):string|null{
 return typeof details?.reference_id==='string'&&details.reference_id.trim()?details.reference_id:null;
}
function sellingUnitSummary(quantity:number|null,baseUnit:string|null,sellingUnit:string|null):string{
 return typeof quantity==='number'&&Number.isSafeInteger(quantity)&&quantity>0&&typeof baseUnit==='string'&&baseUnit.trim()&&typeof sellingUnit==='string'&&sellingUnit.trim()?quantity+' '+baseUnit+'/'+sellingUnit:'';
}
export function variantPackSummary(details:PackDetails|null|undefined,fallback=''):string{
 if(!details||!packReferenceId(details)||typeof details.name!=='string'||!details.name.trim())return fallback;
 const units=sellingUnitSummary(details.quantity,details.base_unit,details.selling_unit);
 return details.name+(units?' · '+units:'');
}
export function packChoiceLabel(reference:PackRef):string{
 const units=sellingUnitSummary(reference.quantity,reference.base_unit,reference.selling_unit);
 return reference.name+(units?' · '+units:'');
}
export function variantPackRetired(details:PackDetails|null|undefined,refs:readonly PackRef[]):boolean{
 const id=packReferenceId(details);return id!==null&&refs.some(ref=>ref.id===id&&ref.kind==='pack'&&ref.active===false);
}
export function activePackChoices<T extends PackRef>(refs:readonly T[]):T[]{
 return refs.filter(ref=>ref.kind==='pack'&&ref.active===true&&typeof ref.id==='string'&&!!ref.id.trim());
}
export function variantPackCurrent(scope:VariantPackScope,now:GenerationContext,row:PackRow|undefined,packDimension:boolean):boolean{
 return !packDimension&&Number.isSafeInteger(scope.revision)&&scope.revision>0&&generationPreviewCurrent(scope,now,scope.revision)&&row?.variant_id===scope.variantId&&packReferenceId(row.pack_details)===scope.currentPackId;
}
/** Only a deliberate different Pack identity becomes a write. Selecting the
 * current effective Pack must not silently pin an inherited reference. */
export function captureVariantPackIntent(scope:VariantPackScope,now:GenerationContext,row:PackRow|undefined,packDimension:boolean,refs:readonly PackRef[],choice:string):VariantPackIntent|undefined{
 if(!variantPackCurrent(scope,now,row,packDimension)||!choice||choice===scope.currentPackId||activePackChoices(refs).filter(ref=>ref.id===choice).length!==1)return;
 return {scope:{...scope},payload:{revision:scope.revision,pack_id:choice}};
}
type Decision='ignore'|'install'|'read-required'|'saved-read-deferred';
export function variantPackAcknowledgement(intent:VariantPackIntent,now:GenerationContext,row:PackRow|undefined,packDimension:boolean,ack:VariantPackAck|null|undefined,competingEditor=false):Decision{
 if(!variantPackCurrent(intent.scope,now,row,packDimension))return 'ignore';
 if(!(ack?.variant_id===intent.scope.variantId&&ack.pack_id===intent.payload.pack_id&&Number.isSafeInteger(ack.revision)&&ack.revision===intent.scope.revision+1&&typeof ack.pack==='string'&&!!ack.pack.trim()))return 'read-required';
 // Another editor may have opened while the write was in flight. Its local
 // draft must not be discarded by the acknowledged write's refresh.
 return competingEditor?'saved-read-deferred':'install';
}
export function variantPackPostAckReadCurrent(scope:VariantPackScope,now:GenerationContext,reloadSequence:number,ackRevision:number):boolean{
 return generationVisitCurrent(scope,now)&&now.readFresh&&!now.loading&&!now.disabled&&now.sequence===reloadSequence&&reloadSequence===scope.sequence+1&&ackRevision===scope.revision+1&&Number.isSafeInteger(now.revision)&&now.revision>=ackRevision;
}

/** A new Pack operation must not discard another existing editor's staged
 * values, including a prior manual-create outcome awaiting its own read. */
export function packEditorBlocked(manualOpen:boolean,orderOpen:boolean,schemaOpen:boolean,sellingOpen:boolean,technicalOpen:boolean,variantDetailsOpen:boolean,manualFresh:boolean):boolean{
 return manualOpen||orderOpen||schemaOpen||sellingOpen||technicalOpen||variantDetailsOpen||!manualFresh;
}

/** A later explicit reread after a deferred ACK can occur after other scope
 * reads, but must itself be completed freshly in the original visit. */
export function variantPackDeferredReadCurrent(scope:VariantPackScope,now:GenerationContext,rereadSequence:number,ackRevision:number):boolean{
 return generationVisitCurrent(scope,now)&&now.readFresh&&!now.loading&&!now.disabled&&now.sequence===rereadSequence&&rereadSequence>scope.sequence&&ackRevision===scope.revision+1&&Number.isSafeInteger(now.revision)&&now.revision>=ackRevision;
}
