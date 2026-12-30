type ProposalPriceSource={quantity?:unknown;quoted_unit_price_vnd?:unknown};
export type ProposalLineReference={unitVnd:number;lineVnd:number};
export type ProposalCommercialReference={lines:(ProposalLineReference|null)[];merchandiseVnd:number|null};

/** Use each shared proposal version's captured selling-unit facts. This is
 * merchandise reference pricing, not a live Catalog lookup or a quotation. */
export function proposalCommercialReference(lines:readonly ProposalPriceSource[]):ProposalCommercialReference{
 const references=lines.map(({quantity,quoted_unit_price_vnd:unit}):ProposalLineReference|null=>{
  if(typeof quantity!=='number'||!Number.isSafeInteger(quantity)||quantity<=0||typeof unit!=='number'||!Number.isSafeInteger(unit)||unit<0)return null;
  const lineVnd=quantity*unit;
  return Number.isSafeInteger(lineVnd)?{unitVnd:unit,lineVnd}:null;
 });
 let merchandiseVnd:number|null=references.length?0:null;
 for(const line of references){
  if(merchandiseVnd===null||line===null||!Number.isSafeInteger(merchandiseVnd+line.lineVnd)){merchandiseVnd=null;break;}
  merchandiseVnd+=line.lineVnd;
 }
 return {lines:references,merchandiseVnd};
}
