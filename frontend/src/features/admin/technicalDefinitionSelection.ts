type AttachedDefinition={definition_id:string;label:string;active:boolean;has_values?:boolean};
type DefinitionReference={id:string;name:string;kind:string;active:boolean};
export type TechnicalDefinitionChoice={id:string;name:string;active:boolean;retiredAttached:boolean;hasValues:boolean|undefined};
/** Retained declarations are the initial staff read, not the staged checkboxes.
 * In particular a deselected retired declaration remains visible until saved. */
export function technicalDefinitionChoices(refs:readonly DefinitionReference[],attached:readonly AttachedDefinition[]):TechnicalDefinitionChoice[]{
 const byId=new Map(attached.map(d=>[d.definition_id,d]));
 const visible:TechnicalDefinitionChoice[]=refs.filter(r=>r.kind==='definition'&&(r.active||byId.has(r.id))).map(r=>{
  const current=byId.get(r.id);
  return {id:r.id,name:r.name,active:r.active===true&&(!current||current.active===true),retiredAttached:current?.active===false,hasValues:current?.has_values};
 });
 // A retained declaration is still readable if its reference did not occur
 // in the independent list. It must not become a newly active choice.
 for(const d of attached)if(!visible.some(r=>r.id===d.definition_id)){
  visible.push({id:d.definition_id,name:d.label,active:false,retiredAttached:d.active===false,hasValues:d.has_values});
 }
 return visible;
}
export function canToggleTechnicalDefinition(choice:TechnicalDefinitionChoice,status:unknown):boolean{
 return choice.active===true||choice.retiredAttached===true&&status==='draft'&&choice.hasValues===false;
}
/** Retained declarations keep their initial server order, including a
 * reselected retired attachment. Newly active choices follow visible order. */
export function toggleTechnicalDefinition(choices:readonly TechnicalDefinitionChoice[],attached:readonly AttachedDefinition[],assigned:readonly string[],status:unknown,id:string,selected:boolean):string[]|undefined{
 const choice=choices.find(d=>d.id===id);
 if(!choice||!canToggleTechnicalDefinition(choice,status))return;
 const selectedIds=new Set(assigned);if(selected)selectedIds.add(id);else selectedIds.delete(id);
 const initial=attached.map(d=>d.definition_id),known=new Set(initial);
 const ordered=[...initial.filter(id=>selectedIds.has(id)),...choices.filter(d=>!known.has(d.id)&&selectedIds.has(d.id)).map(d=>d.id)];
 // Do not silently drop an unknown staged identity.
 if(ordered.length!==selectedIds.size)return;
 return ordered;
}
/** Capture the complete explicitly chosen declaration list for the existing
 * optimistic command; only an originally attached unused retired definition
 * on Draft may be omitted. Existing retained inactive definitions remain
 * legal, but no previously unattached inactive definition can be added. */
export function captureTechnicalDefinitionIds(choices:readonly TechnicalDefinitionChoice[],attached:readonly AttachedDefinition[],assigned:readonly string[],status:unknown):string[]|undefined{
 const initial=new Map(attached.map(d=>[d.definition_id,d]));
 if(new Set(assigned).size!==assigned.length)return;
 for(const id of assigned)if(!initial.has(id)&&!choices.some(d=>d.id===id&&d.active===true))return;
 for(const d of attached){
  if(!assigned.includes(d.definition_id)&&d.active!==true&&(d.active!==false||status!=='draft'||d.has_values!==false))return;
 }
 return [...assigned];
}
export function retiredTechnicalDefinitionNote(choice:TechnicalDefinitionChoice,status:unknown,selected:boolean):string{
 if(choice.hasValues===true)return 'Ngừng dùng · đã có giá trị kỹ thuật, giữ tham chiếu';
 if(status!=='draft')return 'Ngừng dùng · giữ tham chiếu ngoài bản nháp';
 if(choice.hasValues!==false)return 'Ngừng dùng · chưa xác nhận việc sử dụng';
 return selected?'Ngừng dùng · không có giá trị hiện tại; có thể bỏ khai báo':'Ngừng dùng · sẽ bỏ khai báo khi lưu';
}

export type TechnicalDefinitionReadScope={productId:string;sequence:number;revision:number};
type ReadContext=TechnicalDefinitionReadScope&{variantId:string;loaded:boolean;loading:boolean;disabled:boolean};
/** Declaration editing must use the exact completed staff read for this
 * model, not a previous route or a variant-only scope. */
export function technicalDefinitionReadCurrent(scope:TechnicalDefinitionReadScope|null,now:ReadContext):boolean{
 return !!scope&&scope.productId===now.productId&&scope.sequence===now.sequence&&scope.revision===now.revision&&Number.isSafeInteger(scope.revision)&&scope.revision>0&&!now.variantId&&now.loaded&&!now.loading&&!now.disabled;
}
