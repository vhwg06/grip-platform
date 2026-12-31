import {editorialMediaProjection as editorialImage,resolveCategory,type Block,type CategoryOption,type Kind,type PublicItem} from './domain.ts';
export type Step = {heading:Block;body:Block[];number:string;title:string};
export type ReadingGroup =
 | {kind:'prose';blocks:Block[]}
 | {kind:'paired';blocks:Block[];mediaFirst:boolean}
 | {kind:'steps';steps:Step[]}
 | {kind:'commerce';blocks:Block[];actions:Block[]}
 | {kind:'actions';blocks:Block[]}
 | {kind:'related';blocks:Block[]}
 | {kind:'media';block:Block};
const text=(b:Block|undefined):boolean=>!!b&&['heading','paragraph','callout'].includes(b.kind);
const body=(b:Block|undefined):boolean=>!!b&&['paragraph','callout'].includes(b.kind);
const product=(b:Block|undefined):boolean=>!!b&&(b.kind==='product'||b.kind==='products');
const action=(b:Block|undefined):boolean=>!!b&&(b.kind==='category'||b.kind==='business');
const related=(b:Block|undefined):boolean=>!!b&&b.kind==='related';
/** Use only a leading authored image as the reading hero; adjacent leading
 * paragraphs remain in their original editorial order before that image. */
export function readingHero(blocks:Block[],preview=false){
 let i=0;
 while(blocks[i]?.kind==='paragraph')i++;
 const image=blocks[i]&&editorialImage(blocks[i],preview);
 return image?{image,paragraphs:blocks.slice(0,i),rest:blocks.slice(i+1)}:{image:undefined,paragraphs:[],rest:blocks};
}
/** Group contiguous blocks without sorting or inventing their content.
 * Presentation can place adjacent text/media side by side, while preserving
 * underlying reading order and all semantic destinations. */
export function readingGroups(blocks:Block[],kind:Kind,preview=false):ReadingGroup[]{
 const out:ReadingGroup[]=[];let i=0,stepCount=0;
 while(i<blocks.length){
  const current=blocks[i];
  if(kind==='guide'&&current.kind==='heading'){
   let j=i;const steps:Step[]=[];
   while(blocks[j]?.kind==='heading'){
    const heading=blocks[j++],content:Block[]=[];
    while(body(blocks[j]))content.push(blocks[j++]);
    const prefix=heading.value.match(/^\s*(\d+)[.)]\s+(.+)$/s);
    steps.push({heading,body:content,number:prefix?.[1]??String(stepCount+steps.length+1),title:prefix?.[2]??heading.value});
   }
   // Only an actual sequence of authored headings becomes a step grid.
   if(steps.length>1){out.push({kind:'steps',steps});stepCount+=steps.length;i=j;continue;}
  }
  if(product(current)){
   const refs:Block[]=[],actions:Block[]=[];
   while(product(blocks[i]))refs.push(blocks[i++]);
   while(action(blocks[i]))actions.push(blocks[i++]);
   out.push({kind:'commerce',blocks:refs,actions});continue;
  }
  if(action(current)){const group:Block[]=[];while(action(blocks[i]))group.push(blocks[i++]);out.push({kind:'actions',blocks:group});continue;}
  if(related(current)){const group:Block[]=[];while(related(blocks[i]))group.push(blocks[i++]);out.push({kind:'related',blocks:group});continue;}
  if(current.kind==='media'){
   if(editorialImage(current,preview)&&text(blocks[i+1])){
    const group=[blocks[i++]];if(blocks[i]?.kind==='heading')group.push(blocks[i++]);
    while(body(blocks[i]))group.push(blocks[i++]);
    out.push({kind:'paired',blocks:group,mediaFirst:true});continue;
   }
   out.push({kind:'media',block:current});i++;continue;
  }
  if(text(current)){
   const group:Block[]=[];if(current.kind==='heading')group.push(blocks[i++]);
   while(body(blocks[i]))group.push(blocks[i++]);
   if(blocks[i]&&editorialImage(blocks[i],preview)){
    group.push(blocks[i++]);out.push({kind:'paired',blocks:group,mediaFirst:false});
   }else out.push({kind:'prose',blocks:group});
   continue;
  }
  i++;
 }
 return out;
}

/** Preserve authored reference order and distinguish unavailable IDs instead
 * of manufacturing a product or retaining copied commerce data. */
export function readingProductReferences<T extends {id:string}>(blocks:readonly Block[],products:readonly T[]){
 const ids=[...new Set(blocks.flatMap(b=>b.value.split(',').map(id=>id.trim()).filter(Boolean)))];
 return ids.map(id=>({id,product:products.find(p=>p.id===id)}));
}
/** Input items are the current public projection. Unknown/withdrawn
 * references and self-links stay outside the rendered related section. */
export function readingRelatedReferences(blocks:readonly Block[],items:readonly PublicItem[],currentSlug:string):PublicItem[]{
 return [...new Set(blocks.map(b=>items.find(i=>(i.slug===b.value||i.id===b.value)&&i.slug!==currentSlug)).filter((i):i is PublicItem=>!!i))];
}

/** An authored all-products CTA must not inherit the default Catalog landing category. */
export function readingCategoryDestination(value:string,categories:readonly CategoryOption[]){
 if(value==='all')return {label:'Khám phá danh mục sản phẩm',href:'#/catalog?category=all',business:false};
 const category=resolveCategory(value,categories);
 if(!category)return;
 return {label:'Khám phá '+(category.key==='bench'?'ghế băng':category.key==='sofa'?'ghế sofa':category.label),href:'#/catalog?category='+encodeURIComponent(category.key),business:false};
}
