/** Local clipboard affordance only. The caller supplies the owner-authorized
 * opaque share reference after an explicit click; no fetch, network or send. */
export async function copyShareLink(pageHref:string,shareRef:string,write?:((text:string)=>Promise<void>)):Promise<boolean>{
 if(!shareRef||!write)return false;
 try{
  const link=new URL(pageHref);
  if(link.protocol!=='https:'&&link.protocol!=='http:')return false;
  // Preserve app mount path, never incidental query parameters or prior hashes.
  link.search='';link.hash='/saved?share='+encodeURIComponent(shareRef);
  await write(link.href);return true;
 }catch{return false;}
}
