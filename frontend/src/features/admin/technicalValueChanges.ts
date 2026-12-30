type TechnicalDefinition={definition_id:string;kind:string;active:boolean};
/** Empty input has always meant no change. Emit null only for an explicit
 * clear intent on an existing active definition; the server rechecks scope
 * and revision. A stale/invalid clear intent fails before making a request. */
export function technicalValueChanges(defs:readonly TechnicalDefinition[],raw:Readonly<Record<string,string>>,units:Readonly<Record<string,string>>,clearIds:readonly string[],existingIds:readonly string[]):Record<string,unknown>{
 const clear=new Set(clearIds),existing=new Set(existingIds);
 for(const id of clear){
  if(!existing.has(id)||!defs.some(d=>d.definition_id===id&&d.active))throw Error('Không thể bỏ giá trị kỹ thuật không còn khả dụng. Tải lại trước khi tiếp tục.');
 }
 const changes:Record<string,unknown>={};
 for(const d of defs){
  const id=d.definition_id;
  if(clear.has(id)){changes[id]=null;continue;}
  const v=raw[id];if(v===undefined||v==='')continue;
  changes[id]=d.kind==='boolean'?v==='true':d.kind==='number'?{amount:Number(v),unit:units[id]||'mm'}:v;
 }
 return changes;
}

/** Each read is coherent on the server under the product lock. A variant
 * editor must also receive matching revisions across its two separate reads. */
export function technicalSnapshotRevision(definitionsRevision:number,valuesRevision:number|null):number{
 if(valuesRevision!==null&&valuesRevision!==definitionsRevision)throw Error('Định nghĩa hoặc giá trị kỹ thuật đã thay đổi trong khi tải. Tải lại để xem dữ liệu mới nhất.');
 return definitionsRevision;
}
