import {apiBase} from '../../lib/api-config';
import {uploadedMedia,type Block,type Doc,type PublicItem} from './domain';
export type EditorialImage = {value:string;alt:string};
export function editorialImage(block:Block):EditorialImage|undefined {
 if(block.kind!=='media'||!block.alt?.trim())return;
 if(!uploadedMedia(block.value)&&!/^\/assets\/[a-zA-Z0-9/_-]+\.(?:png|jpe?g|webp|avif)$/.test(block.value))return;
 return {value:block.value,alt:block.alt};
}
export function firstEditorialImage(doc:Doc):EditorialImage|undefined {
 for(const block of doc.blocks){const image=editorialImage(block);if(image)return image;}
}
export function editorialUrl(image:EditorialImage,preview=false){
 return uploadedMedia(image.value)?apiBase+(preview?'/admin/editorial-media/':'/content-media/')+image.value.slice(6):image.value;
}
export function editorialHref(item:Doc){return '#/content/'+encodeURIComponent(item.slug);}
const roomOrder=['Phòng khách','Phòng ngủ','Phòng bếp','Bếp','Làm việc tại nhà'];
const rooms=new Set(roomOrder);
const needOrder=['Không gian nhỏ','Sắp xếp & lưu trữ','Làm việc tại nhà'];
export function discoveryGroups(tags:readonly string[]){
 const names=[...new Set(tags)];
 const needs=names.filter(t=>!rooms.has(t)||t==='Làm việc tại nhà');
 return {rooms:roomOrder.filter(t=>names.includes(t)),needs:[...needOrder.filter(t=>needs.includes(t)),...needs.filter(t=>!needOrder.includes(t))]};
}
/** Only published data passed to this function may supply a taxonomy teaser. */
export function teaserForTag(items:PublicItem[],tag:string,excludeSlug?:string){
 const matches=items.filter(i=>i.tags.includes(tag)&&i.slug!==excludeSlug);
 return matches.find(i=>i.kind==='article'&&firstEditorialImage(i))
  ??matches.find(i=>i.kind!=='guide'&&firstEditorialImage(i))
  ??matches.find(i=>i.kind!=='guide')??matches[0];
}
