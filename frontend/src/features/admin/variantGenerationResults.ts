/** Keep the operator's requested combination identity attached to the
 * authoritative indexed outcome, even after the selection preview closes. */
export type VariantResult={index:number;status:string;variant_id?:string;error?:string;combinationLabel?:string};
export function labelGenerationResults(results:readonly VariantResult[],labels:readonly string[]):VariantResult[]{
 return results.map(result=>{
  const label=Number.isInteger(result.index)&&result.index>=0&&result.index<labels.length?labels[result.index]:undefined;
  return label===undefined?{...result}:{...result,combinationLabel:label};
 });
}
