// Pure editorial discovery projection. Input items must already be the
// published Content projection; this helper is not an authorization check.
import {editorialMediaProjection,type Doc,type PublicItem} from './domain.ts';
export function firstEditorialImage(doc:Doc){
 for(const block of doc.blocks){const image=editorialMediaProjection(block);if(image)return image;}
}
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
