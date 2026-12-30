type PublicProductReference={id:string;slug:string};
type ProposalProjectionReader=(ids:string[],withGallery:boolean)=>Promise<readonly PublicProductReference[]>;
export type ProposalDestination={status:'available';href:string}|{status:'unavailable'}|{status:'stale'};

/** Proposal facts are historical. Resolve only the selected exact ProductModel
 * through the canonical public detail projection when the customer asks. */
export async function resolveProposalDestination(productId:string,read:ProposalProjectionReader,current:()=>boolean):Promise<ProposalDestination>{
 if(!current())return {status:'stale'};
 if(!productId)return {status:'unavailable'};
 try{
  const rows=await read([productId],true);
  if(!current())return {status:'stale'};
  const exact=rows.filter(p=>p.id===productId);
  const slug=exact.length===1?exact[0].slug:'';
  return slug&&slug.trim()===slug?{status:'available',href:'#/products/'+encodeURIComponent(slug)}:{status:'unavailable'};
 }catch(error){
  if(!current())return {status:'stale'};
  throw error;
 }
}
