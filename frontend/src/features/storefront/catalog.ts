import type {CatalogOffer} from './catalog-offer';
import type {PackDetails} from '../commerce/domain';
import type {ProductMeasurements} from '../../lib/catalogMeasurements';
/** Catalog fixtures from the GRIP browse sample (Figma 864:4562).
 * Prices are integer VND, never cents. Keep unreleased inventory out of this list. */
export const ASSETS = {
  bench: '/assets/storefront/21a9cbcb40e42432.webp',
  sofa: '/assets/storefront/a81868cecbf82b71.webp',
  reading: '/assets/storefront/6039d518e979b1df.webp',
  cella: '/assets/storefront/d17bb3947f042c85.webp',
  filter: '/assets/storefront/9c2001bf1f5d6469.png',
  chevron: '/assets/storefront/af776cba04cfae94.png',
  arrow: '/assets/storefront/48b6f259137e7f6e.png'
} as const;
export type Category = string;
export type Sort = 'relevant' | 'price-asc' | 'price-desc' | 'name';
export type SourceValue=string|boolean|{amount:number;unit:string};
export type TypedDim={definition_id:string;code:string;label:string;role:string;values:{value:SourceValue;key:string;label:string;active:boolean}[]};
export type CatalogVariant = {typed_selection?:Record<string,SourceValue>|null;technical?:{definition_id:string;label:string;value:unknown;reference_name?:string|null}[];id:string;sku:string;label:string;price_vnd:number; finish:string;size:string;pack:string;pack_details?:PackDetails|null;image?:string|null;gallery?:GalleryImage[]|null; available?:boolean};
export type Offer = {base:number;effective:number;name:string;validUntil?:string|null};
export type GalleryImage = {id:string;path:string;alt:string;primary_image:boolean};
export type Info = {key:string;title:string;summary:string;body:string};
export interface CatalogProduct {
  id: string; name: string; price: number; description: string; image: string;
  category: string; fixedValues?:{definition_id:string;label:string;value:unknown;reference_name?:string|null}[];typedDimensions?:TypedDim[];merchandising?:'new'|'hot'|'bestseller'|null;categoryLabel?:string;reason?:string;variantCount?:number;startingPrice?:number; options: string; materials: string[]; finishes: string[]; slug?:string;defaultVariantId?:string;variants?:CatalogVariant[];offer?:CatalogOffer;
  gallery?:GalleryImage[];information?:Info[];measurements?:ProductMeasurements;warrantySummary?:string|null;related?:{slug:string;name:string;reason:string}[];
}
export const products: CatalogProduct[] = [
  {id:'moc', name:'Ghế băng Mộc', price:3190000, description:'Sage · chân gỗ', image:ASSETS.bench, category:'bench', options:'3 màu · 2 kích thước',materials:['Gỗ','Vải dệt'], finishes:['Sage','Than','Đất nung']},
  {id:'noma',name:'Ghế băng Noma',price:2480000,description:'Vải dệt · bề mặt mờ',image:ASSETS.bench,category:'bench',options:'3 màu · 2 kích thước',materials:['Vải dệt'],finishes:['Sage','Than','Đất nung']},
  {id:'cella',name:'Ghế băng Cella',price:3190000,description:'Vải dệt · chân gỗ',image:ASSETS.cella,category:'bench',options:'2 chất liệu · 2 kích thước',materials:['Gỗ','Vải dệt'],finishes:['Vải dệt','Gỗ']}
];
// Deterministic demo combinations; sellable quantity never means pieces per pack.
// Published production models must supply their own explicit default and matching configuration.
for(const p of products){
  p.slug=p.id; p.variants=[];
  for(const [fi,finish] of p.finishes.entries()) for(const size of ['2 chỗ','3 chỗ']) for(const pack of ['2 chiếc','4 chiếc','6 chiếc']){
    const id=[p.id,fi,size[0],pack[0]].join('-');p.variants.push({id,finish,size,pack,sku:id.toUpperCase(),label:[finish,size,pack].join(' · '),price_vnd:p.price,image:p.image});
  }
  p.defaultVariantId=[p.id,0,2,2].join('-');
  p.gallery=[{id:'front',path:p.image,alt:p.name,primary_image:true}];
  p.information=[{key:'material',title:'Chất liệu và hoàn thiện',summary:p.description,body:''}];
}
export const findProduct = (id: string): CatalogProduct | undefined => products.find(p=>p.id===id);
export const formatPrice = (vnd: number) => new Intl.NumberFormat('vi-VN',{maximumFractionDigits:0}).format(vnd)+'₫';
export const normalizeText = (s:string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/gi,'d').toLocaleLowerCase('vi').trim();
export interface Filters { category: Category|'all'; material: string; maxPrice: number | null; q:string; sort:Sort; }
export function selectProducts(all: readonly CatalogProduct[],f: Filters) {
  const words=normalizeText(f.q).split(/\s+/).filter(Boolean);
  const arr=all.filter(p=>(f.category==='all'||p.category===f.category)
     && (!f.material||p.materials.includes(f.material)) && (f.maxPrice==null||p.price<=f.maxPrice)
     && words.every(w=>normalizeText([p.name,p.description,...p.materials].join(' ')).includes(w)));
  return f.sort==='price-asc' ? arr.sort((a,b)=>a.price-b.price) : f.sort==='price-desc' ? arr.sort((a,b)=>b.price-a.price) : f.sort==='name' ? arr.sort((a,b)=>a.name.localeCompare(b.name,'vi')) : arr;
}
