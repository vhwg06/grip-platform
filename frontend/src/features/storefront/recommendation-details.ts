/** Keep the curation reason and the public product evidence independently visible. */
export function recommendationDetails(product:{reason?:string;description:string}):string[]{
 const reason=product.reason?.trim()||'',description=product.description.trim();
 return [reason,description&&description!==reason?description:''].filter(Boolean);
}
