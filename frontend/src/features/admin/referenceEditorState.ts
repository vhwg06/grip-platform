import type {Ref} from './refs';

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
 return intent.scope.key==='new'?typeof r.id==='string'&&!!r.id.trim()&&r.id===r.id.trim()&&r.id!=='new'&&!intent.knownIds.includes(r.id):r.id===v.id&&r.id===intent.scope.key;
}

// Only actual local pre-request validation proves no command was attempted.
export class ReferenceInputError extends Error {}
export function referenceFailureNeedsRead(error:unknown):boolean {return !(error instanceof ReferenceInputError);}
export function retainUncertainNewReference(key:string,uncertain:boolean):boolean {return key==='new'&&uncertain;}
