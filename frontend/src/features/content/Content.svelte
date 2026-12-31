<script lang="ts">
 import {tick,onDestroy} from 'svelte';
 import CartPreview from '../storefront/CartPreview.svelte';
 import {localCartPreview,closeCartPreviewForRoute} from '../storefront/pending-add';
 import {contentCartPreviewMatches} from '../storefront/purchase-confirmation';
 import {isLive} from '../../lib/api-config';
 import {contentApi} from './repository';
 import {findPublic,kinds,taxonomy,type CategoryOption,type PublicItem,type Kind} from './domain';
 import {listCatalog} from '../storefront/repository';
 import type {CatalogProduct} from '../storefront/catalog';
 import Reading from './Reading.svelte';
 import ContentAdmin from './ContentAdmin.svelte';
 import EditorialCard from './EditorialCard.svelte';
 import EditorialMedia from './EditorialMedia.svelte';
 import {discoveryGroups,editorialHref,firstEditorialImage,teaserForTag} from './public-presentation';
 import {readingCatalogDemand,readingCatalogVisitKey,currentReadingProjection,type ReadingProjectionSnapshot} from './reading-catalog-state';
 let {path}:{path:string}=$props();
 let tags=$state<string[]>([...taxonomy]),items=$state<PublicItem[]>([]),refresh=$state(0);
 let contentVisit=0;
 let contentOutcome=$state<{key:string;visit:number;status:'pending'|'ready'|'failed';message?:string}>({key:'',visit:0,status:'pending'});
 let isAdmin=$derived(path.startsWith('/admin/content'));
 let u=$derived(new URL(path,'https://grip.invalid'));
 let slug=$derived(u.pathname.startsWith('/content/')?u.pathname.slice(9):'');
 let tag=$derived(u.searchParams.get('tag')??''),q=$derived(u.searchParams.get('q')??''),kind=$derived(u.pathname==='/guides'?'guide':u.searchParams.get('kind')??'');
 let filtered=$derived(findPublic(items,q,tag,kind));
 let featured=$derived([...items].filter(x=>x.featured_rank!==null&&x.featured_rank!==undefined).sort((a,b)=>(a.featured_rank??0)-(b.featured_rank??0)));
 let publicKey=$derived(JSON.stringify([isAdmin,slug,refresh]));
 let busy=$derived(contentOutcome.key!==publicKey||contentOutcome.status==='pending');
 let error=$derived(contentOutcome.key===publicKey&&contentOutcome.status==='failed'?contentOutcome.message||'Không tải được nội dung.':'');
 let doc=$derived(contentOutcome.key===publicKey&&contentOutcome.status==='ready'?items.find(i=>i.slug===slug):undefined);
 let detailScope=$derived(!isAdmin&&slug&&doc?readingCatalogVisitKey(path,publicKey,contentOutcome.visit,doc.id):'');
 let previousPreviewScope='',previousPreviewRoute='';let readyPreviewScope=$state('');
 $effect(()=>{const scope=detailScope,route=path;if(previousPreviewScope!==scope){if(previousPreviewScope)closeCartPreviewForRoute(previousPreviewRoute);if(scope)closeCartPreviewForRoute(route)}readyPreviewScope=scope;previousPreviewScope=scope;previousPreviewRoute=route;});
 onDestroy(()=>{if(previousPreviewScope)closeCartPreviewForRoute(previousPreviewRoute)});
 let demand=$derived(readingCatalogDemand(detailScope?doc?.blocks??[]:[]));
 let productRetry=$state(0),categoryRetry=$state(0);
 let productKey=$derived(detailScope&&demand.productIds.length?JSON.stringify([detailScope,productRetry]):'');
 let categoryKey=$derived(detailScope&&demand.categories?JSON.stringify([detailScope,categoryRetry]):'');
 let productSnapshot=$state<ReadingProjectionSnapshot<CatalogProduct>>(),categorySnapshot=$state<ReadingProjectionSnapshot<CategoryOption>>();
 let productProjection=$derived(currentReadingProjection(productKey,productSnapshot)),categoryProjection=$derived(currentReadingProjection(categoryKey,categorySnapshot));
 function retryProducts(){if(productKey&&productProjection.status==='failed')productRetry++}
 function retryCategories(){if(categoryKey&&categoryProjection.status==='failed')categoryRetry++}
 let groups=$derived(discoveryGroups(tags));
 let chosenGuide=$derived(featured.find(x=>x.kind==='guide')??items.find(x=>x.kind==='guide'));
 let lead=$derived(featured[0]);
 let heroMedia=$derived(lead?firstEditorialImage(lead):undefined);
 let general=$derived(!tag&&!q&&!kind),limit=$state(3);
 let cardList:HTMLDivElement|undefined=$state();
 let title=$derived(tag|| (q?'Kết quả tìm kiếm':kind==='guide'?'Hướng dẫn mua sắm':kinds[kind as Kind]??'Ý tưởng & cảm hứng'));
 let shown=$derived(filtered.slice(0,limit));
 $effect(()=>{const _filter=[tag,q,kind];limit=3;});
 async function revealMore(){const previous=shown.length;limit+=3;await tick();cardList?.querySelectorAll<HTMLAnchorElement>('.editorial-card h3 a')[previous]?.focus();}
 function filter(key:string,value:string){const params=new URLSearchParams(u.search);if(u.pathname==='/guides')params.set('kind','guide');if(value)params.set(key,value);else params.delete(key);location.hash='/content'+(params.size?'?'+params.toString():'');}
 function search(e:SubmitEvent){e.preventDefault();filter('q',String(new FormData(e.currentTarget as HTMLFormElement).get('q')??''));}
 $effect(()=>{const key=publicKey,visit=++contentVisit;contentOutcome={key,visit,status:'pending'};if(isAdmin)return;
  const ac=new AbortController(),current=()=>!ac.signal.aborted&&publicKey===key&&contentVisit===visit;
  Promise.all([contentApi.public(ac.signal),contentApi.taxonomy(ac.signal)]).then(([news,terms])=>{if(current()){items=news;tags=terms;contentOutcome={key,visit,status:'ready'}}})
  .catch(e=>{if(current())contentOutcome={key,visit,status:'failed',message:e instanceof Error?e.message:'Không tải được nội dung.'}});
  return()=>ac.abort();});
 // Editorial prose and discovery are independent of current commerce projection.
 $effect(()=>{const key=productKey,ids=demand.productIds;if(!key){productSnapshot=undefined;return;}
  const ac=new AbortController(),current=()=>!ac.signal.aborted&&productKey===key;
  productSnapshot={key,status:'pending',rows:[]};
  listCatalog(ac.signal).then(goods=>{if(current())productSnapshot={key,status:'ready',rows:goods.filter(p=>ids.includes(p.id))}})
   .catch(()=>{if(current())productSnapshot={key,status:'failed',rows:[]}});
  return()=>ac.abort();});
 $effect(()=>{const key=categoryKey;if(!key){categorySnapshot=undefined;return;}
  const ac=new AbortController(),current=()=>!ac.signal.aborted&&categoryKey===key;
  categorySnapshot={key,status:'pending',rows:[]};
  contentApi.categories(ac.signal).then(opts=>{if(current())categorySnapshot={key,status:'ready',rows:opts}})
   .catch(()=>{if(current())categorySnapshot={key,status:'failed',rows:[]}});
  return()=>ac.abort();});
</script>
<svelte:head>{#if !isAdmin}<meta name="description" content={doc?.seo_description||doc?.summary||'Khám phá ý tưởng và cẩm nang nội thất GRIP.'} />{/if}</svelte:head>
{#if isAdmin}<ContentAdmin {path} />
{:else if busy}<div class="hub"><h1>Ý tưởng &amp; cảm hứng</h1><p role="status">Đang tải nội dung…</p></div>
{:else if error}<div class="hub"><h1>Chưa tải được nội dung</h1><p role="alert">{error}</p><button onclick={()=>refresh++}>Thử lại</button></div>
{:else if slug}
 {#if doc}<div><Reading {doc} {items} products={productProjection.rows} categories={categoryProjection.rows} productStatus={productProjection.status} categoryStatus={categoryProjection.status} {retryProducts} {retryCategories}/></div>{:else}<div class="hub"><h1>Nội dung không khả dụng</h1><a href="#/content">Trở lại Ý tưởng</a></div>{/if}
{:else}
 <div class="hub">
 {#if !general}<nav class="crumb" aria-label="Đường dẫn"><a href="#/content">Ý tưởng</a><span aria-hidden="true"> / </span>{title}</nav>{/if}
 <div class="page-intro"><h1>{title}</h1>{#if !general}<p class="result-count" aria-live="polite">{filtered.length} nội dung</p>{/if}</div>
 {#if !general}<p class="intro-desc">{q?'Kết quả cho “'+q+'”':tag?'Khám phá các ý tưởng và hướng dẫn theo '+tag:kind==='guide'?'Chọn hướng dẫn phù hợp với nhu cầu của bạn.':'Khám phá nội dung theo loại đã chọn.'}</p>{/if}
 {#if general}
  {#if lead}
   <article class={['lead',heroMedia&&'with-media']}>
    {#if heroMedia}<div class="lead-media"><EditorialMedia image={heroMedia} eager /></div>{/if}
    <div class="lead-copy"><p class="label">Nội dung nổi bật · {kinds[lead.kind]}</p><h2>{lead.title}</h2><p>{lead.summary}</p><a href={editorialHref(lead)}>Đọc {lead.kind==='guide'?'hướng dẫn':'câu chuyện'} →</a></div>
   </article>
  {/if}
  {#if groups.rooms.length}
   <section class="discovery" aria-labelledby="spaces-title"><h2 id="spaces-title">Khám phá theo không gian</h2><div class="room-tiles">{#each groups.rooms as t}<button onclick={()=>filter('tag',t)}>{t}</button>{/each}</div></section>
  {/if}
  {#if groups.needs.length}
   <section class="discovery" aria-labelledby="needs-title"><h2 id="needs-title">Giải pháp theo nhu cầu</h2><div class="need-grid">{#each groups.needs as t}
    {const item=$derived(teaserForTag(items,t,lead?.slug)??teaserForTag(items,t))}
    <div class="need-item">{#if item}<EditorialCard {item} label={t}/><button class="topic-link" onclick={()=>filter('tag',t)}>Xem nội dung về {t} →</button>
    {:else}<button class="empty-topic" onclick={()=>filter('tag',t)}>{t}</button>{/if}</div>
   {/each}</div></section>
  {/if}
  {#if chosenGuide}
   <section class="discovery" aria-labelledby="guide-title"><h2 id="guide-title">Hướng dẫn mua sắm</h2><p class="intro-desc">Chọn theo nhu cầu, rồi xem hướng dẫn phù hợp.</p>
    <div class="guide-band"><div><p class="label">Hướng dẫn mua sắm</p><h3>{chosenGuide.title}</h3><p>{chosenGuide.summary}</p></div><a class="guide-action" href={editorialHref(chosenGuide)}>Xem hướng dẫn</a></div>
   </section>
  {/if}
 {/if}
 <section class={['results-area',!general&&'filtered-results']} aria-label="Danh sách nội dung">
  {#if general}<h2>Ý tưởng và cẩm nang</h2>{/if}
  <div class="toolbar">
   <form onsubmit={search}><label><span class="grip-sr">Tìm nội dung</span><input name="q" type="search" placeholder="Tìm ý tưởng hoặc cẩm nang" value={q} /></label><button>Tìm</button></form>
   <label><span class="grip-sr">Loại nội dung</span><select aria-label="Loại nội dung" value={kind} onchange={e=>filter('kind',e.currentTarget.value)}><option value="">Tất cả loại nội dung</option>{#each Object.entries(kinds) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
   {#if !general&&shown.length}<a class="clear" href="#/content">Xóa bộ lọc</a>{/if}
  </div>
  {#if !general&&tags.length}<div class="refine" aria-label="Chủ đề">{#each tags as t}<button aria-pressed={tag===t} onclick={()=>filter('tag',tag===t?'':t)}>{t}</button>{/each}</div>{/if}
  {#if shown.length}
   <div class="cards" bind:this={cardList}>{#each shown as item (item.id)}<EditorialCard {item}/>{/each}</div>
   <div class="continuation"><p role="status">Hiển thị {shown.length} trong {filtered.length} nội dung</p>{#if shown.length<filtered.length}<button onclick={revealMore}>Xem thêm {Math.min(3,filtered.length-shown.length)} nội dung</button>{/if}</div>
  {:else}<div class="empty"><h2>{general?'Chưa có nội dung':'Chưa có nội dung phù hợp'}</h2><p>Thử chọn một không gian hoặc nhu cầu khác.</p>
   <div class="empty-message">Ý tưởng mới sẽ xuất hiện tại đây.</div>
   {#if !general}<a class="empty-clear" href="#/content">Xóa bộ lọc</a>{/if}
   <small>Bạn vẫn có thể mở Ý tưởng từ menu.</small>
  </div>{/if}
 </section>
 </div>
{/if}
{#if $localCartPreview&&contentCartPreviewMatches(path,detailScope,readyPreviewScope,$localCartPreview.route)}<CartPreview live={isLive} preview={$localCartPreview} onClose={()=>closeCartPreviewForRoute(path)}/>{/if}
<style>
 .hub{max-width:1440px;margin:auto;background:var(--surface);padding:20px 48px 64px;min-height:calc(100vh - 72px);overflow-wrap:anywhere}.hub h1{font:var(--page-heading);margin:0}.hub h2{font:600 22px/28px var(--font);margin:0 0 12px}.hub h3{font:600 18px/24px var(--font);margin:0 0 8px}.label{font:var(--label);color:var(--accent);margin:0 0 12px}
 .page-intro{display:flex;align-items:center;gap:24px;justify-content:space-between;margin:0 0 12px}.crumb{font:var(--label);color:var(--muted);margin:0 0 32px}.crumb a{color:inherit}.intro-desc,.result-count{font:400 14px/20px var(--font);color:var(--muted);margin:0 0 16px}.result-count{flex-shrink:0;margin:0}
 .lead{display:grid;grid-template-columns:1fr;align-items:start;margin:36px 0 40px;gap:48px}.lead.with-media{grid-template-columns:minmax(0,720fr) minmax(0,576fr)}.lead-media{height:280px;border-radius:14px;overflow:hidden}.lead-copy{min-width:0;padding:8px 0 20px}.lead-copy h2{font:600 28px/36px var(--font);max-width:34ch;margin:0 0 12px}.lead-copy>p:not(.label),.guide-band p:not(.label){font:400 14px/20px var(--font);color:var(--muted);margin:0 0 20px}.lead-copy>a,.clear,.topic-link{font:var(--label);color:var(--accent);font-weight:500;text-decoration:none}.lead-copy>a{display:inline-block;margin-top:24px}.lead-copy>a:hover,.clear:hover,.topic-link:hover{text-decoration:underline}
 .discovery{margin:0 0 40px}.room-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;max-width:1032px}.room-tiles button,.empty-topic{min-height:88px;text-align:left;border:0;border-radius:10px;color:var(--ink);font:600 14px/20px var(--font);background:#e4d9c9;padding:16px;cursor:pointer;overflow-wrap:anywhere}.room-tiles button:nth-child(2n){background:#e5ded2}.room-tiles button:nth-child(3n){background:var(--subtle)}.room-tiles button:hover,.empty-topic:hover{filter:brightness(.97)}
 .need-grid,.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.need-item{min-width:0;display:grid;align-content:start;gap:6px}.need-item:nth-child(3n+2) :global(.editorial-card),.cards :global(.editorial-card:nth-child(3n+2)){background:var(--subtle)}.need-item:nth-child(3n) :global(.editorial-card),.cards :global(.editorial-card:nth-child(3n)){background:#f0e9df}.topic-link{display:block;width:fit-content;min-height:36px;padding:6px 8px;background:transparent;cursor:pointer;border:0;text-align:left}
 .guide-band{background:var(--subtle);border:1px solid var(--line);border-radius:12px;min-height:152px;padding:24px;display:flex;gap:24px;align-items:center;justify-content:space-between}.guide-band .label{margin-bottom:8px}.guide-action,.continuation button{background:var(--accent);padding:12px 22px;border:0;border-radius:8px;color:var(--surface);font:var(--label);text-decoration:none;cursor:pointer;display:inline-block;flex-shrink:0;text-align:center}
 .results-area{margin-top:32px}.toolbar,.toolbar form,.refine{display:flex;align-items:center;flex-wrap:wrap;gap:8px}.toolbar{margin:20px 0;justify-content:space-between}.toolbar form{flex:1}.toolbar input{width:min(65vw,320px)}.refine{margin:0 0 24px}.toolbar button,.toolbar select,.toolbar input,.refine button{background:var(--surface);border:1px solid var(--line);color:var(--ink);border-radius:8px;min-height:40px;font:var(--label);padding:8px 12px;max-width:100%;cursor:pointer}.toolbar input{cursor:text}.refine button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);background:var(--subtle)}
 .cards{gap:28px}.cards :global(.editorial-card){min-height:224px}.filtered-results .cards :global(.editorial-card){min-height:310px}.continuation{margin:28px 0 0}.continuation p{font:var(--label);color:var(--muted);margin:0 0 12px}.continuation button{background:var(--ink)}.empty{box-sizing:border-box;display:flex;flex-direction:column;align-items:flex-start;padding:52px 31px 36px;background:var(--surface);border:1px solid var(--line);max-width:720px;min-height:520px;border-radius:12px}.empty h2{font:600 22px/28px var(--font);margin:0 0 8px}.empty p{font:400 14px/20px var(--font);color:var(--muted);margin:0}.empty-message{display:flex;align-items:center;width:100%;min-height:150px;padding:24px;box-sizing:border-box;background:var(--subtle);border-radius:12px;margin-top:40px;font:500 16px/22px var(--font)}.empty .empty-clear{display:inline-flex;align-items:center;justify-content:center;min-height:40px;min-width:128px;padding:8px 16px;margin-top:44px;background:var(--ink);color:var(--surface);border-radius:8px;text-decoration:none;font:var(--label)}.empty .empty-clear:hover{text-decoration:underline}.empty small{display:block;color:var(--muted);font:400 12px/18px var(--font);margin:30px 0 0}
 @media(max-width:760px){.hub{padding:16px 24px 32px;min-height:calc(100vh - 64px)}.hub h1{font:600 24px/32px var(--font)}.hub h2{font:600 19px/25px var(--font)}.page-intro{flex-wrap:wrap;gap:4px}.lead,.lead.with-media{grid-template-columns:1fr;gap:24px;margin:32px 0}.lead-media{height:180px}.lead-copy{padding:0}.lead-copy h2{font:600 22px/28px var(--font)}.lead-copy>a{margin-top:0}.discovery{margin-bottom:32px}.room-tiles{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 20px}.room-tiles button,.empty-topic{min-height:64px;padding:14px}.need-grid,.cards{grid-template-columns:1fr;gap:16px}.guide-band{display:block;padding:16px;min-height:0}.guide-action{padding:8px 16px;min-height:36px}.toolbar{align-items:stretch;flex-direction:column}.toolbar form{flex-wrap:nowrap}.toolbar form label{min-width:0;flex:1}.toolbar input{width:100%}.cards :global(.editorial-card),.filtered-results .cards :global(.editorial-card){min-height:192px}.continuation{margin-top:28px}}
 @media(max-width:480px){.empty{padding:48px 23px 32px;min-height:600px}.empty h2{font:600 22px/29px var(--font);max-width:220px}.empty-message{margin-top:36px;padding:16px}.empty .empty-clear{margin-top:34px;min-width:126px}.empty small{margin-top:28px}}
</style>
