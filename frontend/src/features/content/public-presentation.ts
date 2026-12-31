import {apiBase} from '../../lib/api-config';
import {editorialMediaProjection,uploadedMedia,type Block,type Doc} from './domain';
export type EditorialImage = {value:string;alt:string};
export function editorialImage(block:Block,preview=false):EditorialImage|undefined {
 return editorialMediaProjection(block,preview);
}
export function editorialUrl(image:EditorialImage,preview=false){
 return uploadedMedia(image.value)?apiBase+(preview?'/admin/editorial-media/':'/content-media/')+image.value.slice(6):image.value;
}
export function editorialHref(item:Doc){return '#/content/'+encodeURIComponent(item.slug);}
export {firstEditorialImage,discoveryGroups,teaserForTag} from './discovery-presentation';
