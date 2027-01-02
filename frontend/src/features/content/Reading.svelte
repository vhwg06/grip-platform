<script lang="ts">
 import {MediaQuery} from 'svelte/reactivity';
 import {kinds,type Block,type CategoryOption,type Doc,type PublicItem} from './domain';
 import type {CatalogProduct} from '../storefront/catalog';
 import ProductCard from '../storefront/ProductCard.svelte';
 import EditorialMedia from './EditorialMedia.svelte';
 import EditorialCard from './EditorialCard.svelte';
 import {editorialImage} from './public-presentation';
 import {readingGroups,readingHero,readingProductReferences,readingRelatedReferences,readingCategoryDestination} from './reading-presentation';
 import {requiresCategoryProjection,type ReadingProjectionStatus} from './reading-catalog-state';
 let {doc,items,products,categories,preview=false,productStatus='ready',categoryStatus='ready',retryProducts,retryCategories}:{doc:Doc;items:PublicItem[];products:CatalogProduct[];categories:CategoryOption[];preview?:boolean;productStatus?:ReadingProjectionStatus;categoryStatus?:ReadingProjectionStatus;retryProducts?:()=>void;retryCategories?:()=>void}=$props();
 const readingId=$props.id();const desktopArticleWarning=new MediaQuery('min-width: 1024px');
 let hero=$derived(readingHero(doc.blocks,preview)),groups=$derived(readingGroups(hero.rest,doc.kind,preview));
 let outline=$derived(groups.flatMap(g=>g.kind==='steps'?g.steps:[]));
 let isGuide=$derived(doc.kind==='guide'),isLanding=$derived(doc.kind==='landing');
 // Reassurance is factual only when an authored narrative body actually follows.
 const hasLaterNarrative=(groupIndex:number)=>groups.slice(groupIndex+1).some(g=>(g.kind==='prose'||g.kind==='paired')&&g.blocks.some(b=>(b.kind==='paragraph'||b.kind==='callout')&&b.value.trim().length>0));
 const productRefs=(blocks:Block[])=>readingProductReferences(blocks,preview||productStatus==='ready'?products:[]);
 const relatedRefs=(blocks:Block[])=>readingRelatedReferences(blocks,items,doc.slug);
 type ActionTarget={label:string;href:string;business:boolean;description?:string};
 function target(block:Block):ActionTarget|undefined{
  if(block.kind==='business'){
   const intake=!preview&&doc.kind==='guide';
   return {label:block.value,href:intake?'#/business/new?source=guide&slug='+encodeURIComponent(doc.slug):'#/business',business:true,
    description:intake?'Mở yêu cầu tư vấn Giải pháp doanh nghiệp':'Tìm hiểu Giải pháp doanh nghiệp'};
  }
  if(!preview&&requiresCategoryProjection(block)&&categoryStatus!=='ready')return;
  return readingCategoryDestination(block.value,categories);
 }
 const categoryUnresolved=(blocks:Block[])=>!preview&&categoryStatus!=='ready'&&blocks.some(requiresCategoryProjection);
 const actionBandVisible=(blocks:Block[])=>preview||categoryUnresolved(blocks)||blocks.some(b=>target(b));
</script>
{#snippet textBlock(b:Block)}
 {#if b.kind==='heading'}<h2>{b.value}</h2>
 {:else if b.kind==='paragraph'}<p class="paragraph">{b.value}</p>
 {:else if b.kind==='callout'}<aside class="callout">{b.value}</aside>{/if}
{/snippet}
{#snippet mediaBlock(b:Block)}
 {const image=$derived(editorialImage(b,preview))}
 {#if image}<figure><EditorialMedia {image} {preview}/></figure>{/if}
{/snippet}
{#snippet actionLinks(blocks:Block[],groupIndex:number)}
 <div class="action-links">{#each blocks as b,blockIndex}
  {const link=$derived(target(b))}
  {#if link?.business}
   {const descriptionId=$derived(readingId+'-business-'+groupIndex+'-'+blockIndex)}
   <!-- Author text remains intact; every Business link communicates its
        actual route/action even when the author supplies a generic label. -->
   <div class="business-action"><a class="cta business-cta" href={link.href} aria-describedby={descriptionId}>{link.label} →</a><span class="business-destination" id={descriptionId}>{link.description}</span></div>
  {:else if link}<a class="cta" href={link.href}>{link.label} →</a>
  {:else if preview}<span class="warning">Danh mục không khả dụng.</span>{/if}
 {/each}</div>
{/snippet}
{#snippet actionBand(blocks:Block[],groupIndex:number)}
 {#if actionBandVisible(blocks)}
 <aside class={['action-band',categoryUnresolved(blocks)&&'catalog-unresolved']}><h2>{categoryUnresolved(blocks)||blocks.some(b=>b.kind==='category'&&target(b))?'Tiếp tục chọn sản phẩm':'Tiếp tục với GRIP'}</h2>
  {#if categoryUnresolved(blocks)}
   {#if categoryStatus==='pending'}<p class="degraded" role="status">Đang tải danh mục…</p>{:else}<p class="degraded" role="alert">Chưa tải được danh mục.</p>{#if retryCategories}<button type="button" class="catalog-retry" onclick={retryCategories}>Thử lại danh mục</button>{/if}{/if}
  {/if}
  {@render actionLinks(blocks,groupIndex)}
 </aside>
 {/if}
{/snippet}
<article class="content-reading">
 {#if preview}
  <p class="mode">Bản xem trước riêng tư · Chưa thay đổi trang công khai</p>
  {#each doc.blocks as block,i}
   {#if block.kind==='media'&&!block.alt?.trim()&&editorialImage(block,true)}
    <p class="warning">Khối {i+1}: Hình ảnh chưa có mô tả thay thế. Thêm mô tả trong bản nháp trước khi xuất bản.</p>
   {/if}
  {/each}
 {/if}
 <div class={['reading-hero',isLanding&&'landing',isGuide&&'guide',(hero.image||outline.length)&&'split']}>
  <div class="hero-copy">
   <nav class="crumb" aria-label="Đường dẫn"><a href={isGuide?'#/guides':'#/content'}>{isGuide?'Hướng dẫn':'Ý tưởng'}</a>{#each doc.tags.slice(0,2) as tag}<span aria-hidden="true"> / </span><a href={'#/content?tag='+encodeURIComponent(tag)}>{tag}</a>{/each}</nav>
   {#if isLanding}<p class="eyebrow">Trang biên tập</p>{/if}
   <h1 data-grip-title={preview?undefined:doc.seo_title||undefined}>{doc.title}</h1><p class="intro">{doc.summary}</p>
   {#if doc.tags.length&&!isGuide}<div class="tags">{#each doc.tags as tag}<a href={'#/content?tag='+encodeURIComponent(tag)}>{tag}</a>{/each}</div>{/if}
   {#each hero.paragraphs as b}{@render textBlock(b)}{/each}
  </div>
  {#if hero.image||outline.length}
   <div class={['hero-secondary',isGuide&&outline.length&&'with-outline']}>
    {#if hero.image}<figure class="hero-image"><EditorialMedia image={hero.image} {preview} eager /></figure>{/if}
    {#if outline.length}<aside class="guide-outline"><h2>Bạn sẽ làm được gì</h2><ul>{#each outline as step}<li>{step.title}</li>{/each}</ul></aside>{/if}
   </div>
  {/if}
 </div>
 <div class="story">
 {#each groups as group,groupIndex}
  {#if group.kind==='prose'}
   <section class="narrative">{#each group.blocks as b}{@render textBlock(b)}{/each}</section>
  {:else if group.kind==='paired'}
   <section class={['paired',group.mediaFirst&&'image-first']}>
    {#if group.mediaFirst}{@render mediaBlock(group.blocks[0])}{/if}
    <div class="paired-copy">{#each group.blocks.filter(b=>b.kind!=='media') as b}{@render textBlock(b)}{/each}</div>
    {#if !group.mediaFirst}{@render mediaBlock(group.blocks[group.blocks.length-1])}{/if}
   </section>
  {:else if group.kind==='media'}<div class="standalone">{@render mediaBlock(group.block)}</div>
  {:else if group.kind==='steps'}
   <section class="steps-section"><h2>Các bước</h2><ol class="steps">{#each group.steps as step}<li><span class="step-number" aria-hidden="true">{step.number}</span><div><h3>{step.title}</h3>{#each step.body as b}{@render textBlock(b)}{/each}</div></li>{/each}</ol></section>
  {:else if group.kind==='commerce'}
   {const refs=$derived(productRefs(group.blocks))}
   {const available=$derived(refs.filter(r=>!!r.product))}
   {const actionVisible=$derived(group.actions.length>0&&actionBandVisible(group.actions))}
   {#if available.length||preview||refs.length}
    <section class="commerce-section">
     {#if available.length}<h2>{isLanding?'Sản phẩm được chọn trong câu chuyện':'Sản phẩm trong câu chuyện'}</h2><p class="commerce-note">Giá và tình trạng hiện tại từ Catalog; ưu đãi hiển thị khi khả dụng.</p>{/if}
     <div class={['commerce-layout',available.length>0&&actionVisible&&'has-side']}>
      {#if available.length}<div class="refs">{#each available as row (row.id)}<div class="ref-card"><ProductCard product={row.product!}/></div>{/each}</div>
      {:else if refs.length&&!preview}
       {#if productStatus==='pending'}<p class="degraded" role="status">Đang tải gợi ý sản phẩm…</p>
       {:else if productStatus==='failed'}<p class="degraded" role="alert">Chưa tải được gợi ý sản phẩm.</p>{#if retryProducts}<button type="button" class="catalog-retry" onclick={retryProducts}>Thử lại sản phẩm</button>{/if}
       {:else if doc.kind==='article'&&desktopArticleWarning.current}
        {const continues=$derived(hasLaterNarrative(groupIndex))}
        <div class={'degraded article-product-unavailable'+(continues?' continues':'')}>
         <p class="article-product-unavailable-title">Gợi ý sản phẩm hiện không khả dụng.</p>
         {#if continues}<p class="article-product-unavailable-note">Nội dung chính vẫn tiếp tục bên dưới.</p>{/if}
        </div>
       {:else}<p class="degraded">Gợi ý sản phẩm hiện không khả dụng.</p>{/if}
      {/if}
      {#if preview}{#each refs.filter(r=>!r.product) as r}<p class="warning">Sản phẩm tham chiếu không khả dụng: {r.id}</p>{/each}{/if}
      {#if actionVisible}{@render actionBand(group.actions,groupIndex)}{/if}
     </div>
    </section>
   {:else if actionVisible}{@render actionBand(group.actions,groupIndex)}{/if}
  {:else if group.kind==='actions'}{@render actionBand(group.blocks,groupIndex)}
  {:else if group.kind==='related'}
   {const entries=$derived(relatedRefs(group.blocks))}
   {#if entries.length}<section class="related"><h2>{isLanding?'Câu chuyện liên quan':'Ý tưởng liên quan'}</h2><div class="related-grid">{#each entries as item (item.id)}<EditorialCard {item} summary={false}/>{/each}</div></section>{/if}
  {/if}
 {/each}
 </div>
</article>
<style>
 .content-reading{margin:0 auto;max-width:1440px;padding:32px 64px 64px;background:var(--surface);min-height:calc(100vh - 72px);overflow-wrap:anywhere}
 .reading-hero{display:grid;grid-template-columns:minmax(0,1fr);gap:40px;align-items:start;margin-bottom:56px}.reading-hero.split{grid-template-columns:minmax(0,1.42fr) minmax(0,1fr);gap:64px}.reading-hero.landing.split{grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:60px;grid-template-areas:"visual text"}.landing.split .hero-copy{grid-area:text;padding-top:16px}.landing.split .hero-secondary{grid-area:visual}
 .crumb{font:var(--label);color:var(--muted);margin:0 0 28px}.crumb a{color:inherit;text-decoration:none}.crumb a:hover{text-decoration:underline}.eyebrow{font:var(--label);color:var(--accent);margin:0 0 18px}
 h1{font:var(--page-heading);letter-spacing:-.55px;margin:0 0 12px;max-width:26ch}.intro{max-width:65ch;font:400 15px/22px var(--font);color:var(--muted);margin:0}.tags{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0 0}.tags a{font:var(--label);color:var(--accent);text-decoration:none}.tags a:hover{text-decoration:underline}
 figure{margin:0;border-radius:14px;overflow:hidden;min-width:0}.hero-image{height:274px}.landing .hero-image{height:320px}.hero-secondary{min-width:0}.hero-secondary.with-outline{display:grid;grid-template-columns:1fr;gap:0;overflow:hidden;border-radius:12px}.hero-secondary.with-outline:has(.hero-image){grid-template-columns: minmax(0,1.2fr) minmax(0,1fr)}.with-outline .hero-image{height:230px;border-radius:12px 0 0 12px}.guide-outline{border-radius:12px;background:var(--subtle);padding:32px 24px;min-height:180px}.guide-outline h2{font:600 18px/24px var(--font);margin:0 0 14px}.guide-outline ul{font:400 14px/20px var(--font);padding-left:18px;margin:0}
 .story{display:grid;gap:44px;min-width:0}.story h2{font:600 22px/28px var(--font);margin:0 0 14px}.narrative{max-width:76ch}.paragraph{white-space:pre-line;color:var(--muted);font:400 14px/21px var(--font);margin:0 0 12px}.hero-copy .paragraph{margin-top:16px}.paragraph:last-child{margin-bottom:0}
 .paired{display:grid;grid-template-columns:minmax(0,1.42fr) minmax(0,1fr);gap:48px;align-items:start}.paired.image-first{grid-template-columns:minmax(0,1fr) minmax(0,1.42fr)}.paired figure{height:220px}.paired-copy{min-width:0}.landing~.story .paired-copy{background:var(--subtle);border-radius:12px;padding:32px}.standalone figure{max-width:760px;min-height:180px}.standalone figure :global(img){height:auto;max-height:480px}
 .callout,.mode,.degraded{background:var(--subtle);padding:20px;border-radius:12px;margin:0 0 16px;color:var(--muted);font:400 14px/21px var(--font)}.mode{color:var(--ink);margin:0 0 24px}.warning{color:var(--danger)}
 .steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px;list-style:none;margin:28px 0 0;padding:0}.steps li{border:1px solid var(--line);border-radius:12px;min-height:226px;padding:20px;background:var(--surface);display:grid;align-content:start;gap:14px}.steps li:nth-child(2n){background:var(--subtle)}.step-number{display:block;font:600 22px/26px var(--font);color:var(--accent)}.steps h3{font:600 16px/22px var(--font);margin:0 0 16px}
 .action-band{min-width:0;background:#e5d9c8;border-radius:12px;padding:28px;min-height:164px;display:flex;align-items:center;justify-content:space-between;gap:24px}.action-band h2{margin:0}.action-links{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.cta{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:10px 16px;border-radius:8px;background:var(--ink);color:var(--surface);text-decoration:none;font:var(--label);overflow-wrap:anywhere;text-align:center}.cta.business-cta{background:var(--surface);color:var(--accent);border:1px solid var(--line)}.business-action{display:grid;justify-items:start;gap:6px;min-width:0;max-width:100%}.business-action .cta{box-sizing:border-box;max-width:100%;min-width:0}.business-destination{font:400 12px/16px var(--font);color:var(--ink);overflow-wrap:anywhere}.cta:hover{text-decoration:underline}
 .action-band.catalog-unresolved{display:grid;grid-template-columns:minmax(0,1fr);align-content:center}.catalog-retry{min-height:44px;max-width:100%;width:fit-content;justify-self:start;padding:8px 14px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--accent);font:var(--label);cursor:pointer;overflow-wrap:anywhere}.catalog-retry:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
 /* A standalone unavailable product in an Article is a bounded reading
    component, not an entire-column error. Keep other degraded states intact. */
 .article-product-unavailable{box-sizing:border-box;width:min(100%,580px);justify-self:start;border-radius:10px;display:grid;align-content:center;gap:6px}
 .article-product-unavailable.continues{min-height:96px}
 .article-product-unavailable p{margin:0}
 .article-product-unavailable-title{font:600 16px/24px var(--font);color:var(--ink)}
 .article-product-unavailable-note{font:400 14px/21px var(--font);color:var(--muted)}
 .commerce-note{color:var(--muted);font:400 13px/18px var(--font);margin:0 0 24px}.commerce-layout{display:grid;grid-template-columns:minmax(0,1fr);gap:24px}.commerce-layout.has-side{grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:48px;align-items:start}.commerce-layout.has-side .action-band{display:grid;align-content:center;min-height:250px;background:var(--subtle)}.refs{display:grid;gap:24px;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));min-width:0;max-width:100%}.ref-card{min-width:0;border:1px solid var(--line);border-radius:12px;background:var(--surface);padding:15px}.ref-card:nth-child(2n){background:var(--subtle)}.ref-card :global(.catalog-card .photo img){aspect-ratio:298/110}.ref-card :global(.catalog-card .copy){padding:12px 0 4px}
 .related-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),300px));gap:24px}.related-grid :global(.editorial-card:nth-child(2n)){background:var(--subtle)}
 @media(max-width:760px){.content-reading{padding:28px 24px 40px;min-height:calc(100vh - 64px)}.reading-hero,.reading-hero.split,.reading-hero.landing.split{grid-template-columns:1fr;gap:28px;margin-bottom:40px}.reading-hero.landing.split{grid-template-areas:"visual" "text"}.landing.split .hero-copy{padding:0}.hero-image,.landing .hero-image{height:190px}.crumb{margin-bottom:22px}h1{font:600 27px/34px var(--font);max-width:none}.intro{font:400 13px/19px var(--font)}.story{gap:32px}.story h2{font:600 19px/25px var(--font);margin-bottom:12px}.paired,.paired.image-first{grid-template-columns:1fr;gap:24px}.paired figure{height:152px}.landing~.story .paired-copy{padding:18px}.standalone figure{min-height:0}.with-outline .hero-image{height:132px;border-radius:12px 0 0 12px}.hero-secondary.with-outline:has(.hero-image){grid-template-columns:1fr}.with-outline .hero-image,.with-outline .guide-outline{grid-area:1/1}.with-outline .hero-image{min-height:132px;height:100%;border-radius:12px;opacity:.35}.with-outline .guide-outline{position:relative;background:rgba(241,236,228,.78)}.guide-outline{padding:18px 20px;min-height:132px}.guide-outline h2{font:600 16px/22px var(--font)}.guide-outline ul{font:400 12px/17px var(--font)}.steps{grid-template-columns:1fr;gap:24px;margin-top:18px}.steps li{min-height:138px;padding:20px 16px;display:grid;grid-template-columns:26px minmax(0,1fr);gap:12px}.steps h3{margin-bottom:12px}.paragraph{font:400 13px/19px var(--font)}.action-band{display:grid;align-content:center;min-height:150px;padding:20px;gap:20px}.action-links{gap:8px}.cta{padding:10px 12px}.commerce-layout.has-side{grid-template-columns:1fr;gap:24px}.commerce-layout.has-side .action-band{min-height:150px}.refs{grid-template-columns:1fr;gap:18px}.related-grid{grid-template-columns:1fr;gap:16px}}
</style>
