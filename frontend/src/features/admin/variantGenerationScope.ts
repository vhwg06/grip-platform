/** Preview authority belongs to one ProductModel visit and fresh schema read.
 * A later visit to the same model is not the original visit. */
export type GenerationPreviewScope={productId:string;generation:number;sequence:number;revision:number};
export type GenerationContext=GenerationPreviewScope&{alive:boolean;readFresh:boolean;loading:boolean;disabled:boolean};
export function generationVisitCurrent(scope:GenerationPreviewScope,current:GenerationContext):boolean{
 return current.alive&&scope.productId===current.productId&&scope.generation===current.generation;
}
export function generationPreviewCurrent(scope:GenerationPreviewScope,current:GenerationContext,replyRevision:number):boolean{
 return generationVisitCurrent(scope,current)&&current.readFresh&&!current.loading&&!current.disabled&&
  scope.sequence===current.sequence&&scope.revision===current.revision&&scope.revision===replyRevision;
}
type DimensionSchemaInput={definition_id:string;role:string;values:unknown[]};
/** Freeze the exact ordered JSON schema supplied to the existing command. */
export function captureDimensionSchema(dimensions:readonly DimensionSchemaInput[]):DimensionSchemaInput[]{
 return JSON.parse(JSON.stringify(dimensions)) as DimensionSchemaInput[];
}
type DimensionSchemaAcknowledgement='ignore'|'install'|'read-required';
/** Only the original fresh editor context can install its acknowledged
 * next revision. Superseding local reads and visits own all later state. */
export function dimensionSchemaAcknowledgement(scope:GenerationPreviewScope,current:GenerationContext,replyRevision:unknown):DimensionSchemaAcknowledgement{
 if(!generationPreviewCurrent(scope,current,scope.revision))return 'ignore';
 if(!Number.isSafeInteger(scope.revision)||scope.revision<0||typeof replyRevision!=='number'||!Number.isSafeInteger(replyRevision)||replyRevision!==scope.revision+1)return 'read-required';
 return 'install';
}
type PreviewRow={canonical:string;status:string;selection:Record<string,unknown>};
type SubmittedRow=Pick<PreviewRow,'canonical'|'selection'>;
/** Freeze exactly the selected new preview rows, in operator order. The
 * empty canonical combination is a valid zero-dimension manual-first row. */
export function captureNewGenerationRows(rows:readonly PreviewRow[],selected:readonly string[]):SubmittedRow[]|undefined{
 if(!selected.length||new Set(selected).size!==selected.length)return;
 const result:SubmittedRow[]=[];
 for(const canonical of selected){
  const matches=rows.filter(row=>row.canonical===canonical);
  if(matches.length!==1||matches[0].status!=='new')return;
  // Selection values are JSON from the existing preview contract. Copy them
  // before awaiting any command acknowledgement, including nested values.
  const row=matches[0];
  result.push({canonical,selection:JSON.parse(JSON.stringify(row.selection)) as Record<string,unknown>});
 }
 return result;
}
