export interface CatalogPageWindow<T>{items:T[];total:number;page:number;hasMore:boolean;revision?:string}
const idsOf=<T extends {id:string}>(items:readonly T[])=>new Set(items.map(item=>item.id));

/** Public-set revision is a change detector, not proof of all card fields or live freshness. */
function canContinue<T extends {id:string}>(current:CatalogPageWindow<T>,next:CatalogPageWindow<T>,loaded:number,seen:Set<string>):boolean{
 if(!current.hasMore||!loaded||!current.revision||current.revision!==next.revision||current.total!==next.total||next.page!==current.page+1)return false;
 const incoming=idsOf(next.items),length=loaded+next.items.length;
 if(!next.items.length||incoming.size!==next.items.length||[...incoming].some(id=>seen.has(id)))return false;
 return length<=next.total&&(next.hasMore?length<next.total:length===next.total);
}
export function appendCatalogPage<T extends {id:string}>(current:CatalogPageWindow<T>,next:CatalogPageWindow<T>):CatalogPageWindow<T>|undefined{
 const seen=idsOf(current.items);
 if(seen.size!==current.items.length||!canContinue(current,next,current.items.length,seen))return;
 return {...next,items:[...current.items,...next.items]};
}

/** Read a coherent window from page one; maintain a linear accumulator for full Catalog pickers. */
export async function collectCatalogWindow<T extends {id:string}>(read:(page:number)=>Promise<CatalogPageWindow<T>>,maxPages:number):Promise<CatalogPageWindow<T>|undefined>{
 let current=await read(1);const items=[...current.items],seen=idsOf(items);
 if(current.page!==1||seen.size!==items.length||(current.hasMore?!items.length||items.length>=current.total:items.length!==current.total))return;
 for(let page=2;page<=maxPages&&current.hasMore;page++){
  const next=await read(page);if(!canContinue(current,next,items.length,seen))return;
  for(const item of next.items){seen.add(item.id);items.push(item)}
  current=next;
 }
 return {...current,items};
}
