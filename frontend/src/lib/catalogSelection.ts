type SelectionGroup={key:string};
type SelectionChoice={key:string};
type Picked=Readonly<Record<string,string>>;

/** A choice is projected only when at least one current ready Variant has it.
 * Metadata retirement alone cannot erase a retained historical selection. */
export function hasProjectedChoice<V,G extends SelectionGroup>(variants:readonly V[],group:G,key:string,keyFor:(variant:V,group:G)=>string):boolean{
 return variants.some(v=>keyFor(v,group)===key);
}

/** Option enablement follows the ordered prefix, not later choices. Private
 * preview can use configured options as input, projecting just those that
 * occur in the same sale-ready rows as a shopper would see. */
export function projectedSelectionChoices<V,G extends SelectionGroup,O extends SelectionChoice>(
 groups:readonly G[],variants:readonly V[],picked:Picked,group:G,options:readonly O[],keyFor:(variant:V,group:G)=>string,readyOnly=false
):Array<O&{compatible:boolean}>{
 const index=groups.findIndex(g=>g.key===group.key);
 if(index<0)return [];
 const before=groups.slice(0,index);
 return options.filter(o=>!readyOnly||hasProjectedChoice(variants,group,o.key,keyFor)).map(o=>({...o,compatible:variants.some(v=>keyFor(v,group)===o.key&&before.every(d=>!picked[d.key]||keyFor(v,d)===picked[d.key]))}));
}

/** Maintain exactly the still-compatible picked prefix; clear incompatible
 * downstream picks rather than silently substitute a different Variant. */
export function chooseSelectionPrefix<V,G extends SelectionGroup>(groups:readonly G[],variants:readonly V[],picked:Picked,key:string,value:string,keyFor:(variant:V,group:G)=>string):Record<string,string>{
 const next={...picked,[key]:value};
 const prefix:Array<{group:G;value:string}>=[];
 for(const group of groups){
  const selected=next[group.key];if(!selected)continue;
  if(variants.some(v=>prefix.every(p=>keyFor(v,p.group)===p.value)&&keyFor(v,group)===selected))prefix.push({group,value:selected});
  else next[group.key]='';
 }
 return next;
}
