import type {CartLine} from '../commerce/domain';
import type {ContinuationGuard} from './auth-continuation';

function selectionIdentity(line:CartLine):string {
 const pack=line.packDetails===undefined?'unknown':line.packDetails===null?'none':
  [line.packDetails.reference_id,line.packDetails.name,line.packDetails.selling_unit,line.packDetails.base_unit,line.packDetails.quantity];
 // Save-for-later carries selection and quantity, not a frozen price.
 return JSON.stringify([line.key,line.id,line.variantId??'',line.variant,line.configuration??'',line.pack??'',pack,line.quantity]);
}

/** Once the originating visit is left or the owning line changes, this
 * attempt cannot be revived by navigation back or a restored quantity. */
export function createCartSaveContext(origin:string,line:CartLine){
 const key=line.key,identity=selectionIdentity(line);
 let sameVisit=true,sameLine=true;
 return {
  observeRoute(route:string){if(route!==origin)sameVisit=false;},
  observeLines(lines:readonly CartLine[]){
   if(!sameLine)return;
   const matches=lines.filter(item=>item.key===key);
   if(matches.length!==1||selectionIdentity(matches[0])!==identity)sameLine=false;
  },
  invalidateVisit(){sameVisit=false;},
  visitCurrent:()=>sameVisit&&sameLine,
  lineCurrent:()=>sameLine
 };
}

/** Sticky observation of account identity. Only our immediately following,
 * guarded authoritative publication may establish a previously unknown owner
 * or report that the known session expired. Independent actor transitions
 * invalidate this attempt even when the same actor is restored later. */
export function createCartSaveOwnerContext(initial:string|null|undefined){
 let owner=initial??null,valid=true;
 let publication:{owner:string|null}|null=null;
 return {
  observeOwner(value:string|null|undefined){
   if(!valid)return;
   const next=value??null;
   if(publication&&publication.owner===next){owner=next;publication=null;return;}
   if(next!==owner){valid=false;publication=null;}
  },
  acceptViewer(person:{id:string}|null):boolean{
   if(!valid)return false;
   const next=person===null?null:person?.id;
   if((next!==null&&(typeof next!=='string'||!next.trim()))||
    (owner!==null&&next!==null&&next!==owner)){
    valid=false;publication=null;return false;
   }
   // The existing helper publishes synchronously only after this predicate.
   // Same-owner refreshes need no allowance for a future independent event.
   publication=next!==owner?{owner:next}:null;
   return true;
  },
  current:()=>valid
 };
}

type DirectSaveContext={visitCurrent:ContinuationGuard;lineCurrent:ContinuationGuard};
type DirectSavePorts={
 refresh:(current:ContinuationGuard)=>Promise<{id:string}|null|undefined>;
 ensureEditable:()=>void;
 owner:()=>string|undefined;
 redirect:()=>void;
 save:(current:ContinuationGuard)=>Promise<void>;
 fail:(error:unknown,mayRedirect:boolean)=>void;
};

/** Read/redirect/write initiation belongs to the originating cart visit.
 * A Save already intentionally started can finish after navigation if its
 * exact owning line and owner remain current. A 401 cannot redirect a later
 * visit, and no ambiguous or failed write is replayed automatically. */
export async function runDirectCartSave(context:DirectSaveContext,ports:DirectSavePorts):Promise<void>{
 let current=context.visitCurrent;
 if(!current())return;
 try{
  const person=await ports.refresh(current);
  if(!current())return;
  ports.ensureEditable();
  if(!person){ports.redirect();return;}
  const owningCurrent=()=>context.lineCurrent()&&ports.owner()===person.id;
  if(!context.visitCurrent()||!owningCurrent())return;
  current=owningCurrent;
  await ports.save(owningCurrent);
 }catch(error){if(current())ports.fail(error,context.visitCurrent());}
}
