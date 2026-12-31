import {isLive} from '../../lib/api-config';import {staff} from './request';import {referenceWriteBody} from './referenceWriteBody';import {ReferenceInputError} from './referenceEditorState';
export type Kind='category'|'definition'|'option'|'material'|'finish'|'pack';
export type ValueKind='text'|'number'|'boolean'|'enum'|'master_reference';
export type Ref={id:string;kind:Kind;code:string;name:string;description:string;position:number;active:boolean;parent_id:string|null;value_kind:ValueKind|null;unit:string|null;unit_family?:'length'|null;target_kind:string|null;swatch:string|null;selling_unit:string|null;quantity:number|null;base_unit:string|null;ever_used:boolean;revision:number};
export const kinds:Record<Kind,string>={category:'Danh mục',definition:'Định nghĩa thuộc tính',option:'Giá trị lựa chọn',material:'Vật liệu',finish:'Hoàn thiện',pack:'Quy cách bán'};
export const types:Record<ValueKind,string>={text:'Văn bản',number:'Độ dài',boolean:'Đúng / sai',enum:'Danh sách lựa chọn',master_reference:'Tham chiếu dữ liệu dùng chung'};
export const emptyRef=(kind:Kind='category'):Ref=>({id:'',kind,code:'',name:'',description:'',position:0,active:true,parent_id:null,value_kind:kind==='definition'?'text':null,unit:null,target_kind:null,swatch:null,selling_unit:null,quantity:null,base_unit:null,ever_used:false,revision:0});
const KEY='grip.demo.catalog.references.v2';
const seeds:Ref[]=(['category','finish','material','pack','definition'] as Kind[]).map((kind,i)=>({...emptyRef(kind),id:'r'+i,code:['sofa','go-soi','go','chiec','mau-sac'][i],name:['Sofa','Gỗ sồi','Gỗ','Chiếc','Màu sắc'][i],position:i,revision:1,...(kind==='pack'?{selling_unit:'Chiếc',quantity:1,base_unit:'Chiếc'}:{}),...(kind==='definition'?{value_kind:'enum' as ValueKind}:{})}));
export async function refs():Promise<Ref[]>{if(isLive)return staff('references');const data=localStorage.getItem(KEY);return data?JSON.parse(data):structuredClone(seeds);}
export async function storeRef(v:Ref):Promise<Ref>{
 const body={...v,name:v.name.trim(),code:v.code.trim(),parent_id:v.parent_id||null,swatch:v.swatch||null};
 if(!body.name||!/^[-_a-z\d]+$/i.test(body.code))throw new ReferenceInputError('Nhập tên và mã hợp lệ.');
 if(v.kind==='pack'&&(!v.selling_unit?.trim()||!Number.isSafeInteger(v.quantity)||(v.quantity??0)<1||!v.base_unit?.trim()))throw new ReferenceInputError('Nhập đủ quy cách bán, số lượng và đơn vị cơ sở.');
 if(v.kind==='option'&&!v.parent_id)throw new ReferenceInputError('Chọn thuộc tính kiểu danh sách.');
 if(isLive)return staff('references'+(v.id?'/'+encodeURIComponent(v.id):''),v.id?'PUT':'POST',referenceWriteBody(body));
 const all=await refs(),old=all.find(x=>x.id===v.id);if(old&&old.revision!==v.revision)throw Error('Dữ liệu đã thay đổi, hãy tải lại.');
 if(all.some(x=>x.id!==v.id&&x.kind===v.kind&&((x.parent_id===body.parent_id&&x.code.toLowerCase()===body.code.toLowerCase())||(['material','finish','pack','category'].includes(x.kind)&&x.name.toLowerCase()===body.name.toLowerCase()))))throw new ReferenceInputError('Mã hoặc tên đã tồn tại.');
 if(v.kind==='category'){let parent=body.parent_id;const seen=new Set<string>();while(parent){if(parent===v.id||seen.has(parent))throw new ReferenceInputError('Danh mục không được chứa chính nó.');seen.add(parent);parent=all.find(x=>x.id===parent)?.parent_id||null;}}
 const saved={...body,id:v.id||crypto.randomUUID(),revision:(old?.revision||0)+1};localStorage.setItem(KEY,JSON.stringify([...all.filter(x=>x.id!==saved.id),saved]));return saved;
}
