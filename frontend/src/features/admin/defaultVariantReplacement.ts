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
export function defaultReplacementParentConfirmed(intent:DefaultReplacementIntent,now:GenerationContext,reloadSequence:number,ackRevision:number,observedDefaultId:string,parentReadCompleted:boolean):boolean{
 return parentReadCompleted&&defaultReplacementPostReadCurrent(intent.scope,now,reloadSequence,ackRevision)&&observedDefaultId===intent.payload.default_variant_id;
}
