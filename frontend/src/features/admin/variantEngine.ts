export type Choice={code:string;label:string};
export type Dimension={key:string;label:string;options:Choice[]};
export type Selection=Record<string,string>;
export type Combination={key:string;selection:Selection;label:string;exists:boolean};
export const limits={warning:100,cartesian:1000,persisted:500} as const;
const own=(o:object,k:string)=>Object.prototype.hasOwnProperty.call(o,k);
export function checkDimensions(dims:Dimension[]){
 const keys=new Set<string>();for(const d of dims){
   if(!/^[a-z][a-z0-9_-]{0,39}$/i.test(d.key)||keys.has(d.key)||!d.options.length||!d.label.trim())throw Error('Cấu trúc nhóm tùy chọn chưa hợp lệ.');
   keys.add(d.key);const codes=new Set<string>();for(const o of d.options){if(!o.code.trim()||!o.label.trim()||codes.has(o.code))throw Error('Giá trị tùy chọn bị trùng hoặc thiếu.');codes.add(o.code);}
 }
}
export function canonical(dims:Dimension[],pick:Selection):string{
 if(Object.keys(pick).length!==dims.length)throw Error('Cần chọn đúng một giá trị cho mỗi nhóm.');
 const pairs=dims.map(d=>{if(!own(pick,d.key)||!d.options.some(o=>o.code===pick[d.key]))throw Error('Tổ hợp tùy chọn không hợp lệ.');return [d.key,pick[d.key]] as const;});
 return pairs.sort(([a],[b])=>a<b?-1:a>b?1:0).map(([k,v])=>encodeURIComponent(k)+'='+encodeURIComponent(v)).join('|');
}
export function previewCombinations(dims:Dimension[],existing:Selection[]){
 checkDimensions(dims);let total=1;for(const d of dims){total*=d.options.length;if(total>limits.cartesian)throw Error('Vượt giới hạn 1.000 tổ hợp xem trước.');}
 const prior=new Set(existing.map(s=>canonical(dims,s)));const rows:Combination[]=[];
 function expand(i:number,s:Selection,labels:string[]){if(i===dims.length){const key=canonical(dims,s);rows.push({key,selection:{...s},label:labels.join(' / ')||'Tiêu chuẩn',exists:prior.has(key)});return;}const d=dims[i];for(const o of d.options)expand(i+1,{...s,[d.key]:o.code},[...labels,o.label]);}
 expand(0,{},[]);return {rows,total,warning:total>limits.warning};
}
export function selectedCombinations(dims:Dimension[],existing:Selection[],selected:string[]){
 const {rows}=previewCombinations(dims,existing),keys=new Set(selected),added=rows.filter(r=>keys.has(r.key)&&!r.exists);
 if(added.length+existing.length>limits.persisted)throw Error('Tối đa 500 phiên bản cho một sản phẩm.');
 return {added,existing:rows.filter(r=>r.exists&&keys.has(r.key)),invalid:[...keys].filter(k=>!rows.some(r=>r.key===k))};
}
