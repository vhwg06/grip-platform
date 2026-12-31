type ContextBusiness={id:string;status:string};
export const businessContextKey=(accountId:string)=>'grip:business-context:'+accountId;

/** A remembered preference may select an existing active business, never
 * grant membership. With more than one active business, use only an explicit
 * current match; one active business remains an automatic default. */
export function activeBusinessContext<T extends ContextBusiness>(businesses:readonly T[],readRemembered:()=>string|null):T|null{
 const active=businesses.filter(b=>b.status==='active');
 if(active.length===1)return active[0];
 if(!active.length)return null;
 let id='';try{id=readRemembered()??''}catch{/* explicit selection required */}
 return active.find(b=>b.id===id)??null;
}
