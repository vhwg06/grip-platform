import type {CatalogProduct,CatalogVariant,SourceValue} from './catalog';
type LegacyKey='finish'|'size'|'pack';
export type Group={key:string;label:string;role:string;legacy?:LegacyKey;options:{key:string;label:string;value:SourceValue}[]};
const legacy=[{key:'finish',label:'Hoàn thiện'},{key:'size',label:'Kích thước'},{key:'pack',label:'Quy cách'}] as const;
function sameValue(a:SourceValue|undefined,b:SourceValue){
 if(typeof a==='object'&&typeof b==='object')return a.amount*(a.unit==='cm'?10:1)===b.amount*(b.unit==='cm'?10:1);
 return a===b;
}
export function allDimensions(p:CatalogProduct):Group[]{
 if(p.typedDimensions)return p.typedDimensions.map(d=>({key:d.definition_id,role:d.role,label:d.label,options:d.values}));
 const vs=p.variants??[],initial=vs.find(v=>v.id===p.defaultVariantId);
 return legacy.filter(d=>!!initial?.[d.key]).map(d=>({...d,legacy:d.key,role:d.key,options:[...new Set(vs.map(v=>v[d.key]).filter(Boolean))].map(value=>({key:value,label:value,value}))}));
}
export function chosenKey(v:CatalogVariant,g:Group):string{
 if(g.legacy)return v[g.legacy];const value=v.typed_selection?.[g.key];return g.options.find(o=>sameValue(value,o.value))?.key??'';
}
export const chosenLabel=(g:Group,k:string)=>g.options.find(o=>o.key===k)?.label??'';
export function payloadFor(groups:Group[],picked:Record<string,string>):Record<string,SourceValue>{
 const pairs:[string,SourceValue][]=[];for(const g of groups){const o=g.options.find(o=>o.key===picked[g.key]);if(o)pairs.push([g.key,o.value]);}return Object.fromEntries(pairs);
}
