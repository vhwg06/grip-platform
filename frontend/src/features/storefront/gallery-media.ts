type GalleryMedia={id:string;path:string;alt:string;primary_image?:boolean};
type VariantGallery={image?:string|null;gallery?:readonly GalleryMedia[]|null};

/** Keep distinct thumbnail identities even when multiple entries share an image URL. */
export function galleryMediaState(productName:string,gallery:readonly GalleryMedia[],selectedId:string,fallbackPath:string,primaryId?:string){
 let index=gallery.findIndex(g=>g.id===selectedId&&!!g.path);
 if(index<0&&primaryId)index=gallery.findIndex(g=>g.id===primaryId&&g.path===fallbackPath);
 const path=index>=0?gallery[index].path:fallbackPath;
 if(index<0&&path)index=gallery.findIndex(g=>g.path===path);
 const active=index>=0?gallery[index]:undefined;
 return {path,activeId:active?.id,alt:active?(active.alt.trim()||productName+' · Ảnh '+(index+1)):productName};
}

/** The button names an image and its position, even when authored alt text is absent or repeated. */
export function galleryThumbnailLabel(productName:string,media:GalleryMedia,index:number):string{
 return 'Xem ảnh '+(index+1)+': '+(media.alt.trim()||productName);
}

const safePath=(p?:string|null)=>p?.startsWith('/')&&!p.startsWith('//')&&!p.includes('\\')&&!p.split('/').includes('..')?p:'';
const usable=(items:readonly GalleryMedia[])=>items.filter(item=>!!safePath(item.path));
/** Explicit null means no Variant primary: inherit the complete ProductModel
 * gallery and primary. Undefined is an older projection with image only;
 * preserve its existing hero without inventing any Variant gallery. */
export function catalogGalleryProjection(modelGallery:readonly GalleryMedia[],modelImage?:string|null,variant?:VariantGallery|null){
 const modelItems=usable(modelGallery),modelPrimary=modelItems.find(m=>m.primary_image===true);
 const own=variant?.gallery;
 if(Array.isArray(own)&&own.filter((m:GalleryMedia)=>m.primary_image===true).length===1){
  const items=usable(own),primary=items.find(m=>m.primary_image===true);
  if(primary)return {items,fallbackPath:primary.path,primaryId:primary.id,source:'variant' as const};
 }
 const fallbackPath=safePath(modelImage)||modelPrimary?.path||'';
 // Do not reinterpret an explicit no-primary response or a malformed gallery
 // as a Variant gallery. Older image-only consumers keep their previous hero.
 const legacy=variant&&variant.gallery===undefined?safePath(variant.image):'';
 if(legacy&&legacy!==fallbackPath)return {items:modelItems,fallbackPath:legacy,primaryId:modelItems.find(m=>m.path===legacy)?.id,source:'legacy-variant' as const};
 return {items:modelItems,fallbackPath,primaryId:modelPrimary&&modelPrimary.path===fallbackPath?modelPrimary.id:undefined,source:'model' as const};
}
