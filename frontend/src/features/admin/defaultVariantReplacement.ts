import {sellingEditChange,type SellingEditSnapshot,type SellingEditValues,type SellingChange} from './sellingChange.ts';
import {generationPreviewCurrent,generationVisitCurrent,type GenerationContext,type GenerationPreviewScope} from './variantGenerationScope.ts';
type ReplacementRow={variant_id:string;active:boolean;price_vnd:number;sale_ready?:boolean};
export type DefaultReplacementScope=GenerationPreviewScope&{variantId:string;defaultId:string};
export type DefaultReplacementAck={revision:number;variant_id:string;active:boolean;price_vnd:number;stock?:number};
export type DefaultReplacementIntent={scope:DefaultReplacementScope;payload:SellingChange&{revision:number;default_variant_id:string};expectedActive:boolean;expectedPrice:number};
export function needsDefaultReplacement(snapshot:SellingEditSnapshot,values:SellingEditValues):boolean{
 return snapshot.makeDefault&&(!values.makeDefault||snapshot.active&&!values.active||typeof snapshot.price_vnd==='number'&&snapshot.price_vnd>0&&values.price_vnd===0);
}
export function defaultReplacementOptions<T extends ReplacementRow>(rows:readonly T[],currentId:string):T[]{
 return rows.filter(row=>typeof row.variant_id==='string'&&!!row.variant_id.trim()&&row.variant_id!==currentId&&row.sale_ready===true&&row.active===true&&Number.isSafeInteger(row.price_vnd)&&row.price_vnd>0);
}
export function defaultReplacementCurrent(scope:DefaultReplacementScope,now:GenerationContext,currentDefaultId:string,snapshot:SellingEditSnapshot|null,rows:readonly ReplacementRow[]):boolean{
 return generationPreviewCurrent(scope,now,scope.revision)&&Number.isSafeInteger(scope.revision)&&scope.revision>0&&
  !!snapshot&&snapshot.makeDefault&&snapshot.productId===scope.productId&&snapshot.variantId===scope.variantId&&snapshot.revision===scope.revision&&
  !!scope.variantId&&scope.defaultId===scope.variantId&&currentDefaultId===scope.defaultId&&rows.filter(row=>row.variant_id===scope.variantId).length===1;
}
/** Only an explicit current same-model replacement augments the semantic
 * change. Never choose a first/cheapest row or resend unchanged stock. */
export function captureDefaultReplacementIntent(scope:DefaultReplacementScope,now:GenerationContext,currentDefaultId:string,snapshot:SellingEditSnapshot,values:SellingEditValues,rows:readonly ReplacementRow[],selected:string):DefaultReplacementIntent|undefined{
 if(!defaultReplacementCurrent(scope,now,currentDefaultId,snapshot,rows)||!needsDefaultReplacement(snapshot,values)||!selected||defaultReplacementOptions(rows,scope.variantId).filter(row=>row.variant_id===selected).length!==1)return;
 if(typeof values.price_vnd!=='number'||!Number.isSafeInteger(values.price_vnd)||values.price_vnd<0||values.price_vnd>1_000_000_000_000||typeof values.active!=='boolean')return;
 const change=sellingEditChange(snapshot,{...values,makeDefault:true});
 return {scope:{...scope},payload:{revision:scope.revision,...change,default_variant_id:selected},expectedActive:values.active,expectedPrice:values.price_vnd};
}
type Decision='ignore'|'install'|'read-required';
export function defaultReplacementAcknowledgement(intent:DefaultReplacementIntent,now:GenerationContext,currentDefaultId:string,snapshot:SellingEditSnapshot|null,rows:readonly ReplacementRow[],ack:DefaultReplacementAck|null|undefined):Decision{
 if(!defaultReplacementCurrent(intent.scope,now,currentDefaultId,snapshot,rows))return 'ignore';
 if(!ack||ack.variant_id!==intent.scope.variantId||!Number.isSafeInteger(ack.revision)||ack.revision!==intent.scope.revision+1||ack.active!==intent.expectedActive||ack.price_vnd!==intent.expectedPrice||Object.hasOwn(intent.payload,'stock')&&ack.stock!==intent.payload.stock)return 'read-required';
 return 'install';
}
/** The command ACK does not contain the default ID. Only the exact subsequent
 * read and parent projection may confirm the chosen replacement. */
export function defaultReplacementPostReadCurrent(scope:DefaultReplacementScope,now:GenerationContext,reloadSequence:number,ackRevision:number):boolean{
 return generationVisitCurrent(scope,now)&&now.readFresh&&!now.loading&&!now.disabled&&now.sequence===reloadSequence&&reloadSequence===scope.sequence+1&&ackRevision===scope.revision+1&&Number.isSafeInteger(now.revision)&&now.revision>=ackRevision;
}
export type DefaultReplacementParentRequest={productId:string;generation:number;sequence:number;schemaRevision:number};
export type DefaultReplacementParentReadback={request:DefaultReplacementParentRequest;productId:string;modelRevision:number;defaultId:string|null};
type ParentScope={productId:string;loadSequence:number;refreshSequence:number};
type ParentContext=ParentScope&{alive:boolean;live:boolean;loading:boolean};
export function defaultReplacementParentRequest(scope:DefaultReplacementScope,now:GenerationContext,reloadSequence:number,ackRevision:number):DefaultReplacementParentRequest|undefined{
 if(!defaultReplacementPostReadCurrent(scope,now,reloadSequence,ackRevision))return;
 return {productId:scope.productId,generation:scope.generation,sequence:reloadSequence,schemaRevision:now.revision};
}
export function defaultReplacementParentReadCurrent(scope:ParentScope,now:ParentContext):boolean{
 return now.alive&&now.live&&!now.loading&&!!scope.productId&&scope.productId===now.productId&&scope.loadSequence===now.loadSequence&&scope.refreshSequence===now.refreshSequence;
}
/** Return evidence from the actual existing captured parent read, not its
 * eventual prop value or a callback that may have swallowed a failure. */
export function defaultReplacementParentReadback(request:DefaultReplacementParentRequest,scope:ParentScope,now:ParentContext,row:{id:string;revision:number;defaultVariantId?:string|null}|undefined):DefaultReplacementParentReadback|undefined{
 if(!defaultReplacementParentReadCurrent(scope,now)||request.productId!==scope.productId||row?.id!==scope.productId||!Number.isSafeInteger(row.revision)||row.revision<1||!(row.defaultVariantId==null||typeof row.defaultVariantId==='string'))return;
 return {request:{...request},productId:row.id,modelRevision:row.revision,defaultId:row.defaultVariantId??null};
}
function parentEvidenceMatches(request:DefaultReplacementParentRequest|undefined,readback:DefaultReplacementParentReadback|void):readback is DefaultReplacementParentReadback{
 return !!request&&!!readback&&!!readback.request&&readback.productId===request.productId&&readback.request.productId===request.productId&&readback.request.generation===request.generation&&readback.request.sequence===request.sequence&&readback.request.schemaRevision===request.schemaRevision&&Number.isSafeInteger(readback.modelRevision)&&readback.modelRevision>0;
}
function currentReadyDefault(readback:DefaultReplacementParentReadback,rows:readonly ReplacementRow[]):boolean{
 return typeof readback.defaultId==='string'&&!!readback.defaultId&&defaultReplacementOptions(rows,'').filter(row=>row.variant_id===readback.defaultId).length===1;
}
export function defaultReplacementParentConfirmed(intent:DefaultReplacementIntent,now:GenerationContext,reloadSequence:number,ackRevision:number,readback:DefaultReplacementParentReadback|void,rows:readonly ReplacementRow[]):boolean{
 const request=defaultReplacementParentRequest(intent.scope,now,reloadSequence,ackRevision);
 return parentEvidenceMatches(request,readback)&&currentReadyDefault(readback,rows)&&readback.defaultId===intent.payload.default_variant_id;
}
/** Neither cancel/reopen nor a child-only schema read resolves uncertainty.
 * A known ACK without its parent proof also remains unresolved. */
export type DefaultReplacementUncertainty={scope:DefaultReplacementScope;minimumRevision:number};
export function defaultReplacementUncertaintyBlocks(pending:DefaultReplacementUncertainty|null,now:GenerationContext,variantId:string):boolean{
 return !!pending&&generationVisitCurrent(pending.scope,now)&&pending.scope.variantId===variantId;
}
export function defaultReplacementRecoveryRequest(pending:DefaultReplacementUncertainty,now:GenerationContext,rereadSequence:number):DefaultReplacementParentRequest|undefined{
 const scope=pending.scope;
 if(!generationVisitCurrent(scope,now)||!now.readFresh||now.loading||now.disabled||now.sequence!==rereadSequence||rereadSequence<=scope.sequence||!Number.isSafeInteger(now.revision)||now.revision<pending.minimumRevision)return;
 return {productId:scope.productId,generation:scope.generation,sequence:rereadSequence,schemaRevision:now.revision};
}
export function defaultReplacementRecoveryConfirmed(pending:DefaultReplacementUncertainty,now:GenerationContext,rereadSequence:number,readback:DefaultReplacementParentReadback|void,rows:readonly ReplacementRow[]):boolean{
 const request=defaultReplacementRecoveryRequest(pending,now,rereadSequence);
 return parentEvidenceMatches(request,readback)&&currentReadyDefault(readback,rows);
}
