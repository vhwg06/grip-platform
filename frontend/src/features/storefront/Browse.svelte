<script lang="ts">
  import {contentApi} from '../content/repository';import {findPublic,type PublicItem} from '../content/domain';
  import { tick, onDestroy,untrack } from 'svelte';
  import {ASSETS, selectProducts, type CatalogProduct, type Category, type Sort} from './catalog';
  import Icon from '../../lib/foundation/Icon.svelte';
  import {categoryRailAvailability} from './rail-navigation';
  import {listingRequestState} from './listing-request-state';
  import { isLive } from '../../lib/api-config';
  import { curatedSuggestions,listCatalogPage,categoryOptions,categoryLabel,type CatalogPage } from './repository';
  import {appendCatalogPage,collectCatalogWindow} from './catalog-page-continuation';
  import {storeListingReturn,takeListingReturn} from './listing-return';import ProductCard from './ProductCard.svelte'; import Recommendations from './Recommendations.svelte'; import Filters from './Filters.svelte';
  let { all, page='catalog', initialQuery='',initialCategory='' }: {all:CatalogProduct[];page?:'catalog'|'search'|'collections';initialQuery?:string;initialCategory?:string}=$props();
  let defaultCategory=$derived(initialCategory||(page==='search'?'all':'bench'));
  const start=untrack(()=>{const restored=typeof location==='undefined'?undefined:takeListingReturn(location.hash.slice(1));return {filters:restored?.filters??{category:defaultCategory,material:'',maxPrice:null,sort:'relevant',q:initialQuery},pages:restored?.pages??1,limit:restored?.limit??6}});
  let category=$state<Category|'all'>(start.filters.category as Category|'all'), material=$state(start.filters.material), maxPrice=$state<number|null>(start.filters.maxPrice), sort=$state<Sort>(start.filters.sort as Sort), query=$state(start.filters.q), limit=$state(start.limit);
  let restorePages=start.pages;
  let filterDialog:HTMLDialogElement, resultsEl:HTMLElement;
  let remote=$state<CatalogProduct[]>([]), total=$state(0),more=$state(false),remotePage=$state(0),remoteRevision=$state<string|undefined>(),busy=$state(false),fault=$state(''),revision=$state(0),pageNotice=$state('');
  let controller:AbortController|undefined;
  let loadedKey=$state(''),failedKey=$state('');
  let filters=$derived({category,material,maxPrice,q:query,sort}), key=$derived(JSON.stringify(filters));
  function clearListing(){more=false;loadedKey='';failedKey='';remote=[];total=0;remotePage=0;remoteRevision=undefined}
  function applyListing(r:CatalogPage,requestedKey:string){remote=r.items;total=r.total;more=r.hasMore;remotePage=r.page;remoteRevision=r.revision;loadedKey=requestedKey}
  const refreshedListingNotice='Đã tải lại danh mục từ đầu để giữ kết quả hiện tại.';
  $effect(()=>{void revision;const requestedKey=key,f=JSON.parse(requestedKey);if(!isLive)return;controller?.abort();const ctl=new AbortController();controller=ctl;busy=true;fault='';pageNotice='';clearListing();
    const active=()=>!ctl.signal.aborted&&controller===ctl&&key===requestedKey;
    const pages=restorePages;restorePages=1;
    (async()=>{const read=(n:number)=>listCatalogPage(f,n,ctl.signal);let r=await collectCatalogWindow(read,pages);let reset=false;
      if(!r&&active()){reset=true;r=await collectCatalogWindow(read,1)}
      if(active()){if(!r)throw Error('Chưa thể xác nhận trang đầu danh mục. Vui lòng thử lại.');applyListing(r,requestedKey);if(reset)pageNotice=refreshedListingNotice}})()
    .catch(e=>{if(active()){failedKey=requestedKey;fault=e instanceof Error?e.message:'Không tải được sản phẩm.'}})
    .finally(()=>{if(active())busy=false});return()=>ctl.abort();});
  onDestroy(()=>controller?.abort());
  async function loadMore(){if(!isLive){limit+=6;return}if(busy||!more||loadedKey!==key)return;const ctl=controller;if(!ctl||ctl.signal.aborted)return;
   const requestedKey=key,f={...filters},active=()=>!ctl.signal.aborted&&controller===ctl&&key===requestedKey;
   const current:CatalogPage={items:remote,total,page:remotePage,hasMore:more,revision:remoteRevision};let reset=false;
   busy=true;fault='';pageNotice='';try{const next=await listCatalogPage(f,current.page+1,ctl.signal);if(!active())return;
    const combined=appendCatalogPage(current,next);if(combined){applyListing(combined,requestedKey);return}
    reset=true;clearListing();const first=await collectCatalogWindow(n=>listCatalogPage(f,n,ctl.signal),1);
    if(active()){if(!first)throw Error('Chưa thể xác nhận trang đầu danh mục. Vui lòng thử lại.');applyListing(first,requestedKey);pageNotice=refreshedListingNotice}
   }catch(e){if(active()){if(reset)failedKey=requestedKey;fault=e instanceof Error?e.message:'Không tải thêm được sản phẩm.'}}finally{if(active())busy=false}}
  let listingState=$derived(isLive?listingRequestState(key,loadedKey,failedKey):'ready');
  let result=$derived(isLive?(listingState==='ready'?remote:[]):selectProducts(all,filters));let visible=$derived(isLive?result:result.slice(0,limit));let count=$derived(isLive?(listingState==='ready'?total:0):result.length);
  let listingPending=$derived(listingState==='pending'),countUnknown=$derived(listingState!=='ready');
  let editorial=$state<PublicItem[]>([]);let editorialError=$state(false);$effect(()=>{const q=query;editorial=[];editorialError=false;if(page!=='search'||!q.trim())return;const ctl=new AbortController();contentApi.public(ctl.signal).then(items=>{if(!ctl.signal.aborted)editorial=findPublic(items,q,'','')}).catch(()=>{if(!ctl.signal.aborted)editorialError=true});return()=>ctl.abort()});
  let title=$derived(page==='search'?'Tìm kiếm':page==='collections'?'Bộ sưu tập':category==='all'?'Tất cả sản phẩm':categoryLabel(category));
  let categoryHelper=$derived(category==='bench'?'Ghế băng có thể chọn theo hoàn thiện, kích thước và quy cách.':category==='sofa'?'Chọn ghế sofa phù hợp không gian sống và nhu cầu thư giãn.':category==='all'?'Sản phẩm có thể chọn theo hoàn thiện, kích thước và quy cách.':'Khám phá '+categoryLabel(category)+' theo hoàn thiện, kích thước và quy cách.');
  let actualCategories=$state<{key:string;label:string}[]>([]);$effect(()=>{if(!isLive)return;const ctl=new AbortController();categoryOptions(ctl.signal).then(r=>{if(!ctl.signal.aborted)actualCategories=r}).catch(()=>{});return()=>ctl.abort()});
  let categoryRail=$state<HTMLDivElement>(),railNavigation=$state({back:false,forward:false});
  function updateCategoryRail(){const el=categoryRail;railNavigation=el?categoryRailAvailability(el.scrollLeft,el.clientWidth,el.scrollWidth):{back:false,forward:false}}
  $effect(()=>{void actualCategories;const el=categoryRail;if(!el)return;const observer=new ResizeObserver(updateCategoryRail);observer.observe(el);for(const child of el.children)observer.observe(child);updateCategoryRail();return()=>observer.disconnect()});
  function scrollCategoryRail(direction:-1|1){const el=categoryRail;if(!el)return;el.scrollBy({left:direction*el.clientWidth,behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})}
  function preserveListing(){storeListingReturn(location.hash.slice(1),{...filters},Math.max(1,remotePage),limit)}
  function reset(){category=defaultCategory;material='';maxPrice=null;sort='relevant';query='';limit=6}
  async function showResults(){await tick();resultsEl?.scrollIntoView({behavior:'smooth',block:'start'});}
  function applyReading(){category='bench';material='Vải dệt';showResults()}
  let liveSuggestions=$state<CatalogProduct[]>([]);
  $effect(()=>{const first=result[0]?.slug;liveSuggestions=[];if(!isLive||!first||category!=='bench'||material||query||maxPrice)return;const ctl=new AbortController();curatedSuggestions(first,ctl.signal).then(s=>{if(!ctl.signal.aborted)liveSuggestions=s}).catch(()=>{});return()=>ctl.abort()});
  let recommendations=$derived(isLive?liveSuggestions:all.filter(p=>p.id==='noma'||p.id==='cella'));
</script>
<div class="browse">
  <nav class="crumb" aria-label="Đường dẫn"><a href="#/catalog">Khám phá</a> / {title}</nav>
  <h1>{title}</h1>
  {#if page==='search'}
    <form class="search" onsubmit={(e)=>{e.preventDefault();window.location.hash='/search?q='+encodeURIComponent(query)}}><input type="search" placeholder="Tìm tên sản phẩm, chất liệu…" aria-label="Từ khóa" bind:value={query}/><button>Tìm kiếm</button></form>
  {:else}
    <p class="helper">{categoryHelper}</p>
    <div class="category-scroll-shell"><div id="browse-category-rail" class="category-rail" aria-label="Danh mục sản phẩm" bind:this={categoryRail} onscroll={updateCategoryRail}>
      {#each [{key:'bench',name:'Ghế băng',image:ASSETS.bench},{key:'sofa',name:'Ghế sofa',image:ASSETS.sofa},...actualCategories.filter(c=>c.key!=='bench'&&c.key!=='sofa').map(c=>({key:c.key,name:c.label,image:''}))] as c}
        <button class={{active:category===c.key}} aria-pressed={category===c.key} onclick={()=>{category=c.key as Category;limit=6}}>{#if c.image}<img src={c.image} alt=""/>{:else}<span class="category-placeholder">{c.name}</span>{/if}<span>{c.name}</span></button>
      {/each}
    </div>{#if railNavigation.back||railNavigation.forward}<button class="rail-arrow rail-previous" type="button" aria-label="Danh mục trước" aria-controls="browse-category-rail" disabled={!railNavigation.back} onclick={()=>scrollCategoryRail(-1)}><span class="arrow-icon"><Icon name="next" size={20}/></span></button><button class="rail-arrow rail-next" type="button" aria-label="Danh mục tiếp theo" aria-controls="browse-category-rail" disabled={!railNavigation.forward} onclick={()=>scrollCategoryRail(1)}><Icon name="next" size={20}/></button>{/if}</div>
    {#if category==='bench'||category==='all'}<section class="bridge"><div class="bridge-intro"><h2>Ghế băng cho góc đọc</h2><p>Chọn chất liệu và kích thước phù hợp.</p></div><button class="scene" onclick={applyReading}><img src={ASSETS.reading} alt="Góc đọc với ghế băng bọc vải"/><strong>Góc đọc</strong><span>Xem lựa chọn</span></button></section>{/if}
  {/if}
  <div class="toolbar" bind:this={resultsEl}><button class="filter-btn" onclick={()=>filterDialog.showModal()}>Lọc sản phẩm <img src={ASSETS.filter} alt=""/></button>
    <label class="sort"><span class="sr">Sắp xếp</span><select bind:value={sort}><option value="relevant">Sắp xếp</option><option value="price-asc">Giá: thấp đến cao</option><option value="price-desc">Giá: cao đến thấp</option><option value="name">Tên: A đến Z</option></select></label>
    <p aria-live="polite">{listingPending?'Đang tải sản phẩm…':countUnknown?'Chưa tải được số lượng sản phẩm':count+' sản phẩm'}</p>
  </div>
  <div class="catalog-results"><aside aria-label="Bộ lọc máy tính"><Filters bind:category bind:material bind:maxPrice categories={actualCategories} {defaultCategory} {reset}/></aside>
    <div>{#if listingPending}<p class="loading" role="status">Đang tải sản phẩm…</p>{:else if fault && !result.length}<div class="empty"><p role="alert">{fault}</p><button onclick={()=>revision++}>Thử lại</button></div>{:else if result.length}<div class="grid">{#each visible as p (p.id)}<ProductCard product={p} beforeAuthenticate={preserveListing}/>{/each}</div>
    <div class="continuation"><span>Hiển thị {visible.length} / {count}</span>{#if isLive?more:result.length>limit}<button disabled={busy} onclick={loadMore}>{busy?'Đang tải…':'Xem thêm'}</button>{/if}</div>
    {#if fault}<p role="alert">{fault}</p>{/if}
    {:else}<div class="empty"><h2>Chưa có sản phẩm phù hợp</h2><p>Thử chọn danh mục khác hoặc xóa bộ lọc để tiếp tục.</p><button onclick={reset}>Xóa bộ lọc</button></div>{/if}</div>
  </div>
  {#if pageNotice}<p role="status">{pageNotice}</p>{/if}
  {#if page==='search'&&(editorial.length||editorialError)}<section class="editorial"><h2>Ý tưởng và cẩm nang</h2>{#if editorialError}<p>Chưa tải được nội dung.</p>{:else}{#each editorial as doc (doc.id)}<a href={'#/content/'+encodeURIComponent(doc.slug)}><strong>{doc.title}</strong><span>{doc.summary}</span></a>{/each}{/if}</section>{/if}
  {#if !countUnknown && !query && !material && !maxPrice && category==='bench'}<Recommendations items={recommendations}/>{/if}
</div>
<dialog class="filter-modal" bind:this={filterDialog} aria-label="Lọc sản phẩm"><button class="close" onclick={()=>filterDialog.close()} aria-label="Đóng bộ lọc">Đóng</button><Filters heading="Lọc sản phẩm" bind:category bind:material bind:maxPrice categories={actualCategories} {defaultCategory} {reset}/><button class="apply" onclick={()=>{filterDialog.close();showResults()}}>{listingPending?'Đang tải sản phẩm…':countUnknown?'Xem kết quả':'Xem '+count+' sản phẩm'}</button></dialog>
<style>
.editorial{padding:24px 0;border-top:1px solid var(--line);margin-top:32px}.editorial h2{font-size:20px;margin-bottom:20px}.editorial a{display:block;margin:16px 0;color:var(--ink);text-decoration:none}.editorial span{display:block;color:var(--muted);font-size:13px;margin-top:4px}.browse{color:var(--ink,#24211d);background:var(--surface,#fffdf9);padding:32px 24px 56px;max-width:1440px;margin:auto;min-height:70vh;box-sizing:border-box}
.crumb{color:var(--muted,#6f675e);font-size:12px;font-weight:500;line-height:16px;display:block}.crumb a{color:inherit;text-decoration:none}.crumb a:hover{text-decoration:underline}
h1,h2,p{margin:0}h1{font-size:26px;line-height:34px;font-weight:600;letter-spacing:-.35px;margin:18px 0 10px}.helper{font-size:13px;line-height:17px;max-width:46ch;color:var(--muted,#6f675e)}
.category-scroll-shell{position:relative;margin-top:16px}.rail-arrow{display:none}.category-rail{display:flex;align-items:start;gap:12px;overflow-x:auto;min-height:136px}.category-rail button{border:1px solid transparent;box-sizing:border-box;overflow:hidden;border-radius:8px;background:var(--canvas,#f7f3ed);padding:0;cursor:pointer;width:min(148px,44%);flex:none;text-align:left}.category-rail button.active{background:#f2e5ce;border-color:#c9a75b}.category-rail button img{width:100%;height:84px;object-fit:cover;display:block}.category-placeholder{display:grid!important;height:84px;place-items:center;background:var(--subtle)}.category-rail span{font-size:13px;font-weight:500;display:block;padding:12px 2px 9px;line-height:17px}
.bridge{margin-top:24px;padding:16px 16px 22px;background:#f1ebe3;border-radius:8px}.bridge h2{font-size:16px;line-height:21px;font-weight:600}.bridge p{margin-top:6px;color:var(--muted,#6f675e);font-size:12px;line-height:17px}.scene{display:block;isolation:isolate;position:relative;width:100%;border:0;border-radius:8px;min-height:144px;overflow:hidden;margin-top:14px;text-align:left;background:var(--subtle);cursor:pointer}.scene img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-1}.scene strong{font-size:13px;position:absolute;left:16px;top:14px;color:var(--ink,#24211d)}.scene span{position:absolute;left:16px;bottom:10px;font-size:11px;color:var(--accent,#805f24);font-weight:500}
.toolbar{border:1px solid var(--line,#d9d0c5);display:grid;grid-template-columns:1fr 1fr;align-content:start;gap:18px 20px;min-height:104px;box-sizing:border-box}.toolbar p{font-size:13px;line-height:18px;color:var(--muted,#6f675e);grid-column:1/-1;margin-top:3px}.filter-btn,.sort select{width:100%;color:var(--ink,#24211d);background:var(--canvas,#f7f3ed);border:0;border-radius:8px;font:500 13px/18px inherit;padding:0 16px;min-height:40px;text-align:left;cursor:pointer}.filter-btn{display:flex;justify-content:space-between;align-items:center;font-size:13px}.filter-btn img{height:24px;width:24px}.sort{position:relative}.sort select{appearance:none;padding-right:32px;font-size:13px}.sort:after{content:'';width:24px;height:24px;position:absolute;right:12px;top:8px;background:url('/assets/storefront/af776cba04cfae94.png') center/24px no-repeat;pointer-events:none}.sr{position:absolute;height:1px;width:1px;overflow:hidden;clip-path:inset(50%)}
.catalog-results{margin-top:40px}.catalog-results aside{display:none}.grid{display:grid;grid-template-columns:minmax(0,1fr);gap:24px}.continuation{display:flex;justify-content:space-between;align-items:center;margin-top:32px;color:var(--muted,#6f675e);font-size:12px}.continuation button,.empty button{border:0;background:none;color:var(--accent,#805f24);cursor:pointer;font-weight:600}.empty{padding:30px 0}.empty h2{font-size:18px}.empty p{font-size:14px;margin:12px 0;color:var(--muted,#6f675e)}
/* The corroborated mobile state is an inset top overlay. Keep native dialog
   focus/close and live filter semantics; bound the actual content to viewport. */
.filter-modal{position:fixed;inset:96px 24px auto 24px;margin:0;padding:16px 15px 22px;border:1px solid var(--line);border-radius:12px;background:var(--surface,#fffdf9);width:auto;max-width:none;box-sizing:border-box;max-height:calc(100dvh - 112px);overflow:auto;overscroll-behavior:contain;color:var(--ink,#24211d);box-shadow:0 12px 24px #24211d24}
.filter-modal :global(.railhead h2){font-size:20px;line-height:26px}
.filter-modal .close{min-height:32px;min-width:40px}
.filter-modal .apply{background:var(--ink);min-height:48px;border-radius:0}
@media(max-height:500px){.filter-modal{top:16px;max-height:calc(100dvh - 32px)}}.filter-modal::backdrop{background:rgba(36,33,29,.35)}.close{float:right;position:relative;z-index:1;border:0;background:none;color:var(--muted);cursor:pointer;padding:4px 6px}.apply,.search button{border:0;border-radius:8px;background:var(--accent,#805f24);color:var(--surface,#fffdf9);padding:12px 18px;cursor:pointer}.apply{margin-top:24px;width:100%}.search{display:flex;gap:8px;margin:18px 0 24px}.search input{flex:1;min-width:0;border:1px solid var(--line);background:var(--surface);border-radius:8px;padding:12px;color:inherit;font:inherit}
@media(min-width:760px){.browse{padding:36px clamp(30px,3.333vw,48px) 60px}.crumb{font-size:13px;line-height:17px}h1{font-size:34px;line-height:42px;margin:17px 0 6px}.helper{font-size:15px;line-height:20px;max-width:none}.category-scroll-shell{margin-top:22px}.category-rail{min-height:160px;gap:20px}.rail-arrow{display:grid;place-items:center;position:absolute;z-index:1;top:52px;transform:translateY(-50%);width:40px;height:40px;border:1px solid var(--line);border-radius:50%;background:var(--surface);cursor:pointer}.rail-arrow:disabled{visibility:hidden;cursor:default}.rail-arrow:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.rail-previous{left:-20px}.rail-previous .arrow-icon{display:grid;place-items:center;transform:rotate(180deg)}.rail-next{right:-20px}.category-rail button{width:180px}.category-rail button img{height:104px}.category-placeholder{display:grid!important;height:84px;place-items:center;background:var(--subtle)}.category-rail span{padding:12px}.bridge{display:grid;grid-template-columns:minmax(240px,1fr) minmax(0,2fr);gap:32px;align-items:start;margin-top:24px;min-height:276px;box-sizing:border-box;padding:24px 32px}.bridge-intro{padding-top:12px}.bridge h2{font-size:18px}.bridge p{font-size:14px}.scene{height:224px;margin:0}.scene strong{font-size:16px;left:24px;top:20px}.scene span{bottom:18px;background:var(--surface);padding:7px 12px;border-radius:4px;font-size:12px}
.toolbar{display:flex;min-height:56px;align-items:center;justify-content:space-between;border-width:0 0 1px}.toolbar p{order:-1;font-size:14px;margin:0}.sort{width:auto;min-width:165px}.sort select{background:transparent}.toolbar .filter-btn{display:none}.catalog-results{display:grid;grid-template-columns:minmax(155px,16.37%) minmax(0,1fr);gap:clamp(18px,2vw,28px);margin-top:64px}.catalog-results aside{display:block;align-self:start;position:sticky;top:16px;max-height:calc(100dvh - 32px);overflow:auto}/* Keep the same responsive track rhythm for sparse and full results. Empty tracks are layout only, not product placeholders. */.grid{grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:24px}.continuation{border-top:1px solid var(--line);padding:18px 0;margin-top:28px}.filter-modal{inset:0;width:100%;max-width:420px;max-height:85dvh;margin:auto;border-radius:12px}.search{max-width:640px}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
</style>
