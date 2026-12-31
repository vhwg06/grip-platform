import type {Block} from './domain.ts';
export type ReadingProjectionStatus='pending'|'ready'|'failed';
export type ReadingProjectionSnapshot<T>={key:string;status:ReadingProjectionStatus;rows:T[]};

export const requiresCategoryProjection=(block:Block):boolean=>block.kind==='category'&&block.value!=='all'&&!!block.value.trim();
/** Only real authored commerce references require current Catalog data. */
export function readingCatalogDemand(blocks:readonly Block[]):{productIds:string[];categories:boolean}{
 return {productIds:[...new Set(blocks.filter(b=>b.kind==='product'||b.kind==='products').flatMap(b=>b.value.split(',').map(id=>id.trim()).filter(Boolean)))],categories:blocks.some(requiresCategoryProjection)};
}
/** Same route revisited after another editorial load is a new projection visit. */
export function readingCatalogVisitKey(path:string,editorialKey:string,visit:number,id:string):string{
 return JSON.stringify([path,editorialKey,visit,id]);
}
/** Failed/unknown/stale projections never masquerade as a successfully empty catalog
 * or expose old cards/actions before the current visit finishes. */
export function currentReadingProjection<T>(key:string,snapshot:ReadingProjectionSnapshot<T>|undefined):{status:ReadingProjectionStatus;rows:T[]}{
 if(!key)return {status:'ready',rows:[]};
 if(snapshot?.key!==key)return {status:'pending',rows:[]};
 return {status:snapshot.status,rows:snapshot.status==='ready'?snapshot.rows:[]};
}
