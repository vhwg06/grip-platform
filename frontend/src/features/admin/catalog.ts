import { canonical,checkDimensions,limits,type Dimension,type Selection } from './variantEngine.ts';
// The browser catalog is a demo adapter, not a credential or authorization layer.
// Replace this adapter with an authenticated server implementation in production.
export type ProductStatus = 'draft' | 'published' | 'archived';
export type Variant = { id: string; sku: string; label: string; price: number; stock: number; active?:boolean; selection?:Selection; pack?:string;finish?:string;size?:string };
export type Product = {
  id: string; name: string; slug: string; category: string; description: string;
  status: ProductStatus; variants: Variant[]; revision: number; dimensions?:Dimension[]; defaultVariantId?:string; primaryImage?:string; warranty?:string; measurements?:string;
};
export type ProductDraft = Omit<Product, 'id' | 'revision'>;
export interface CatalogRepository {
  list(): Product[];
  get(id: string): Product | undefined;
  save(draft: ProductDraft, id?: string, expectedRevision?: number): Product;

}
type Store = Pick<Storage, 'getItem' | 'setItem'>;
const KEY = 'grip.demo.admin.catalog.v1';
export const statusLabel: Record<ProductStatus, string> = {draft: 'Bản nháp', published: 'Đang bán', archived: 'Ngừng kinh doanh'};
export const money = (n: number) => new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND', maximumFractionDigits: 0 }).format(n);
export const slugify = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g,'d').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g,'');
export const blankDraft = (): ProductDraft => ({ name: '', slug: '', category: '', description: '', status: 'draft', variants: [], measurements:'', warranty:'', defaultVariantId:'' });
export function newVariant(): Variant {return { id: crypto.randomUUID(), sku: '', label: '', price: 0, stock: 0, finish:'',size:'',pack:'' };}
function validOptions(p:ProductDraft,v:Variant){try{canonical(p.dimensions??[],v.selection??{});return true;}catch{return false;}}
export function missingForPublish(p: ProductDraft): string[] {
  const missing: string[]=[];
  if (!p.name.trim()) missing.push('tên sản phẩm');
  if (!p.category.trim()) missing.push('danh mục');
  if(!p.primaryImage)missing.push('ảnh chính');
  const ready=p.variants.filter(v=>v.active && v.price>0 && v.sku.trim() && v.label.trim() && validOptions(p,v));
  if (!ready.length) missing.push('một phiên bản hoạt động và sẵn sàng bán');
  if(!p.defaultVariantId || !ready.some(v=>v.id===p.defaultVariantId))missing.push('phiên bản mặc định sẵn sàng bán');

  return missing;
}
export class CatalogError extends Error {
  field: string;
  constructor(field: string,message:string){super(message);this.name='CatalogError';this.field=field;}
}
const seedProducts: Product[] = [
  {id:'kivik',name:'KIVIK Sofa',slug:'kivik',category:'Sofa',description:'',status:'draft',revision:1,dimensions:[{key:'color',label:'Màu sắc',options:[{code:'sage',label:'Sage'},{code:'than',label:'Than'}]},{key:'size',label:'Kích thước',options:[{code:'two',label:'2 chỗ'},{code:'three',label:'3 chỗ'}]}],defaultVariantId:'kivik-s2',
    variants:[{id:'kivik-s2',selection:{color:'sage',size:'two'},active:true,sku:'KIVIK-S2',label:'Sage / 2 chỗ',price:14900000,stock:4},{id:'kivik-s3',selection:{color:'sage',size:'three'},active:true,sku:'KIVIK-S3',label:'Sage / 3 chỗ',price:16900000,stock:2},
    {id:'kivik-t2',selection:{color:'than',size:'two'},active:true,sku:'KIVIK-T2',label:'Than / 2 chỗ',price:14900000,stock:0},{id:'kivik-t3',selection:{color:'than',size:'three'},active:true,sku:'KIVIK-T3',label:'Than / 3 chỗ',price:16900000,stock:3}]},
  {id:'noma',name:'Noma Table Lamp',slug:'noma-table-lamp',category:'Đèn bàn',description:'',status:'draft',revision:1,
    variants:[{id:'noma-1',sku:'NOMA-01',label:'Tiêu chuẩn',price:1290000,stock:3}]},
  {id:'cella',name:'Cella Pendant',slug:'cella-pendant',category:'Đèn thả',description:'',status:'archived',revision:1,
    variants:[{id:'cella-1',sku:'CELLA-01',label:'Tiêu chuẩn',price:2390000,stock:0}]},
];
const copy = <T>(x: T): T => structuredClone(x);
function validRecord(p:unknown): p is Product {
  if (!p || typeof p!=='object') return false;
  const q=p as Partial<Product>;
  return typeof q.id==='string' && typeof q.name==='string' && typeof q.slug==='string' && typeof q.category==='string' && typeof q.description==='string'
    && (q.status==='draft'||q.status==='published'||q.status==='archived') && Number.isSafeInteger(q.revision) && Array.isArray(q.variants)
    && q.variants.every(v=>v && typeof v.id==='string' && typeof v.sku==='string' && typeof v.label==='string' && Number.isSafeInteger(v.price) && Number.isSafeInteger(v.stock));
}
export function makeCatalogRepository(storage?: Store): CatalogRepository {
  let records=copy(seedProducts);
  function read(){
    const raw=storage?.getItem(KEY);
    if(raw!=null) {
      let parsed:unknown;
      try {parsed=JSON.parse(raw);} catch {throw new CatalogError('storage','Không thể đọc dữ liệu cục bộ. Chưa thay đổi dữ liệu.');}
      if (!Array.isArray(parsed) || !parsed.every(validRecord)) throw new CatalogError('storage','Dữ liệu cục bộ không hợp lệ. Chưa thay đổi dữ liệu.');
      records=copy(parsed);
    }
    return records;
  }
  function commit(next:Product[]){
    if(storage) try {storage.setItem(KEY,JSON.stringify(next));} catch {throw new CatalogError('storage','Không lưu được dữ liệu vào trình duyệt này.');}
    records=next;
  }
  return {
    list(){return copy(read());},
    get(id){const item=read().find(p=>p.id===id);return item && copy(item);},
    save(input,id,expected){
      const all=read(), current=all.find(p=>p.id===id);
      if(id && !current) throw new CatalogError('id','Không tìm thấy sản phẩm.');
      if(current && expected!==current.revision) throw new CatalogError('revision','Sản phẩm đã thay đổi. Tải lại trước khi sửa tiếp.');
      const draft=copy(input);
      draft.name=draft.name.trim(); draft.slug=slugify(draft.slug || draft.name); draft.category=draft.category.trim();draft.description=draft.description.trim();
      if(!draft.name || draft.name.length>160) throw new CatalogError('name','Nhập tên sản phẩm từ 1 đến 160 ký tự.');
      if(!draft.slug || draft.slug.length>160 || all.some(p=>p.id!==id && p.slug===draft.slug)) throw new CatalogError('slug','Đường dẫn phải hợp lệ và chưa được sử dụng.');
      if(!['draft','published','archived'].includes(draft.status)) throw new CatalogError('status','Trạng thái không hợp lệ.');
      if(!current && draft.status!=='draft')throw new CatalogError('status','Sản phẩm mới phải là bản nháp.');
      if(current && ((current.status==='published'&&draft.status==='draft')||(current.status==='archived'&&draft.status!=='archived')||(current.status==='draft'&&draft.status==='archived')))throw new CatalogError('status','Chuyển trạng thái không được phép.');
      if(current && current.status!=='draft' && draft.slug!==current.slug)throw new CatalogError('slug','Đường dẫn đã đăng bán không được thay đổi.');
      if(current?.status==='archived')throw new CatalogError('status','Sản phẩm đã ngừng kinh doanh chỉ được xem.');
      if(draft.variants.length>limits.persisted)throw new CatalogError('variants','Vượt giới hạn 500 phiên bản.');
      checkDimensions(draft.dimensions??[]);const combinations=new Set<string>();
      const skus=new Set(all.filter(p=>p.id!==id).flatMap(p=>p.variants.map(v=>v.sku.trim().toLowerCase())).filter(Boolean));
      const ids=new Set<string>();
      for(const variant of draft.variants){
        variant.sku=variant.sku.trim();variant.label=variant.label.trim();
        if(!variant.id || ids.has(variant.id))throw new CatalogError('variants','Mã định danh biến thể không hợp lệ.');
        ids.add(variant.id);
        const combination=canonical(draft.dimensions??[],variant.selection??{});
        if(combinations.has(combination))throw new CatalogError('variants','Tổ hợp phiên bản phải là duy nhất.');
        combinations.add(combination);
        const old=current?.variants.find(x=>x.id===variant.id);
        if(old && canonical(current?.dimensions??[],old.selection??{})!==combination)throw new CatalogError('variants','Không thể đổi tổ hợp của phiên bản đã tạo.');
        if(!variant.sku || !variant.label)throw new CatalogError('variants','Mỗi biến thể cần tên và mã SKU.');
        if(!Number.isSafeInteger(variant.price)||variant.price<0||!Number.isSafeInteger(variant.stock)||variant.stock<0)throw new CatalogError('variants','Giá và tồn kho phải là số nguyên không âm.');
        if(skus.has(variant.sku.toLowerCase()))throw new CatalogError('variants','Mã SKU phải là duy nhất.');
        skus.add(variant.sku.toLowerCase());
      }
      const missing=missingForPublish(draft);
      if(draft.status==='published' && missing.length)throw new CatalogError('status','Chưa thể đăng bán: cần '+missing.join(', ')+'.');
      const saved:Product={...draft,id:current?.id ?? crypto.randomUUID(),revision:(current?.revision ?? 0)+1};
      commit(current?all.map(p=>p.id===current.id?saved:p):[saved,...all]);return copy(saved);
    }
  };
}
export function filterProducts(rows:Product[],q:string,status:string) {
  const query=slugify(q);
  return rows.filter(p=>(!status || p.status===status) && (!query || [p.name,p.slug,p.category,...p.variants.map(v=>v.sku)].some(value=>slugify(value).includes(query))));
}
