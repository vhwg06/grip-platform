import type {Ref} from './refs';
import {ApiError} from './adminApi.ts';
const NEW_REFERENCE_ID=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

export type ReferenceScope={key:string;visit:number;read:number};
export type ReferenceContext=ReferenceScope&{alive:boolean};
type Target=Pick<Ref,'id'|'kind'|'revision'>;
export type ReferenceRead={scope:ReferenceScope;target:Target|null;knownIds:readonly string[]};
export type ReferenceSaveIntent={scope:ReferenceScope;record:Ref;knownIds:readonly string[]};

export function referenceVisitCurrent(scope:ReferenceScope|null,current:ReferenceContext):boolean {
 return !!scope&&current.alive&&scope.key===current.key&&scope.visit===current.visit;
}
export function referenceScopeCurrent(scope:ReferenceScope|null,current:ReferenceContext):boolean {
 return referenceVisitCurrent(scope,current)&&scope!.read===current.read;
}
export function referenceCanSave(read:ReferenceRead|null,current:ReferenceContext,record:Ref,busy:boolean,uncertain:boolean):boolean {
 if(!read||busy||uncertain||!referenceScopeCurrent(read.scope,current))return false;
 if(current.key==='new')return read.target===null&&record.id===''&&record.revision===0;
 const t=read.target;
 return !!current.key&&!!t&&t.id===current.key&&record.id===t.id&&record.kind===t.kind&&record.revision===t.revision&&Number.isSafeInteger(t.revision)&&t.revision>0;
}
export function captureReferenceSave(read:ReferenceRead|null,current:ReferenceContext,record:Ref,busy:boolean,uncertain:boolean):ReferenceSaveIntent|null {
 if(!referenceCanSave(read,current,record,busy,uncertain))return null;
 return {scope:{...read!.scope},record:structuredClone(record),knownIds:current.key==='new'?[...read!.knownIds]:[]};
}
export function referenceAcknowledged(intent:ReferenceSaveIntent,reply:unknown):boolean {
 if(!reply||typeof reply!=='object')return false;
 const r=reply as Partial<Ref>,v=intent.record;
 if(typeof r.name!=='string'||!r.name.trim()||r.kind!==v.kind||!Number.isSafeInteger(r.revision)||r.revision!==v.revision+1)return false;
 return intent.scope.key==='new'?typeof r.id==='string'&&r.id.length===36&&NEW_REFERENCE_ID.test(r.id)&&!intent.knownIds.includes(r.id):r.id===v.id&&r.id===intent.scope.key;
}

// Category acknowledgement and independent reread must agree on the exact
// saved metadata, not merely an incremented revision or a returned name.
function categoryMetadataMatches(expected:Ref,actual:unknown):boolean{
 if(!actual||typeof actual!=='object')return false;
 const r=actual as Partial<Ref>;
 return expected.kind==='category'&&r.kind==='category'&&r.id===expected.id&&
  typeof r.code==='string'&&r.code===expected.code.trim()&&
  typeof r.name==='string'&&r.name===expected.name.trim()&&
  typeof r.description==='string'&&r.description===expected.description.trim()&&
  r.position===expected.position&&r.parent_id===(expected.parent_id||null)&&r.active===expected.active&&
  typeof r.ever_used==='boolean'&&r.value_kind===null&&r.unit===null&&r.target_kind===null&&
  r.swatch===null&&r.selling_unit===null&&r.quantity===null&&r.base_unit===null;
}
export function categorySaveAcknowledged(intent:ReferenceSaveIntent,reply:unknown):boolean{
 return categoryMetadataMatches(intent.record,reply)&&referenceAcknowledged(intent,reply);
}
export function categorySaveReadback(intent:ReferenceSaveIntent,reply:unknown,fresh:unknown):boolean{
 return categorySaveAcknowledged(intent,reply)&&categorySaveAcknowledged(intent,fresh);
}

// Only actual local pre-request validation proves no command was attempted.
export class ReferenceInputError extends Error {}
// These exact Reference route domain errors occur before transaction commit.
// The duplicate response is the common SQL unique-violation rollback mapping.
const VALIDATION_REJECTIONS=new Set(['INVALID_REFERENCE_METADATA','INVALID_VALUE_KIND','INVALID_LENGTH_UNIT','MASTER_KIND_MISMATCH','INVALID_REFERENCE_PARENT','INVALID_PACK_SELLING_UNIT','INVALID_SWATCH','CATEGORY_HIERARCHY_CYCLE']);
export function referenceFailureNeedsRead(error:unknown):boolean {
 if(error instanceof ReferenceInputError)return false;
 if(!(error instanceof ApiError))return true;
 return !((error.status===422&&VALIDATION_REJECTIONS.has(error.message))||(error.status===409&&error.message==='Bản ghi đã tồn tại.'));
}
export function retainUncertainNewReference(key:string,uncertain:boolean):boolean {return key==='new'&&uncertain;}
