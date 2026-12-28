<script lang="ts">
 import {contentApi} from './repository';
 import {findPublic,kinds,taxonomy,type CategoryOption,type PublicItem,type Kind} from './domain';
 import {listCatalog} from '../storefront/repository';
 import type {CatalogProduct} from '../storefront/catalog';
 import Reading from './Reading.svelte';
 import ContentAdmin from './ContentAdmin.svelte';
 let {path}:{path:string}=$props();
 let tags=$state<string[]>([...taxonomy]),items=$state<PublicItem[]>([]),products=$state<CatalogProduct[]>([]),categories=$state<CategoryOption[]>([]),busy=$state(true),error=$state(''),refresh=$state(0);
 let isAdmin=$derived(path.startsWith('/admin/content'));
 let u=$derived(new URL(path,'https://grip.invalid'));
 let slug=$derived(u.pathname.startsWith('/content/')?u.pathname.slice(9):'');
 let tag=$derived(u.searchParams.get('tag')??''),q=$derived(u.searchParams.get('q')??''),kind=$derived(u.pathname==='/guides'?'guide':u.searchParams.get('kind')??'');
 let filtered=$derived(findPublic(items,q,tag,kind));
 let featured=$derived([...items].filter(x=>x.featured_rank!==null&&x.featured_rank!==undefined).sort((a,b)=>(a.featured_rank??0)-(b.featured_rank??0)));
 let doc=$derived(items.find(i=>i.slug===slug));
 function filter(key:string,value:string){const params=new URLSearchParams(u.search);if(value)params.set(key,value);else params.delete(key);location.hash='/content'+(params.size?'?'+params.toString():'');}
 function search(e:SubmitEvent){e.preventDefault();filter('q',String(new FormData(e.currentTarget as HTMLFormElement).get('q')??''));}
 $effect(()=>{const staff=isAdmin;const _retry=refresh;const _currentSlug=slug;if(staff)return;const ac=new AbortController();busy=true;error='';
  Promise.all([contentApi.public(ac.signal),listCatalog(ac.signal).catch(()=>[] as CatalogProduct[]),contentApi.taxonomy(ac.signal),contentApi.categories(ac.signal).catch(()=>[] as CategoryOption[])]).then(([news,goods,terms,opts])=>{if(!ac.signal.aborted){items=news;products=goods;tags=terms;categories=opts;}})
  .catch(e=>{if(!ac.signal.aborted)error=e instanceof Error?e.message:'Không tải được nội dung.';}).finally(()=>{if(!ac.signal.aborted)busy=false;});
  return()=>ac.abort();});
</script>
<svelte:head>{#if !isAdmin}<meta name="description" content={doc?.seo_description||doc?.summary||'Khám phá ý tưởng và cẩm nang nội thất GRIP.'} />{/if}</svelte:head>
{#if isAdmin}<ContentAdmin {path} />
{:else if busy}<div class="hub"><p role="status">Đang tải nội dung…</p></div>
{:else if error}<div class="hub"><h1>Chưa tải được nội dung</h1><p role="alert">{error}</p><button onclick={()=>refresh++}>Thử lại</button></div>
{:else if slug}
 {#if doc}<div><Reading {doc} {items} {products} {categories}/></div>{:else}<div class="hub"><h1>Nội dung không khả dụng</h1><a href="#/content">Trở lại Ý tưởng</a></div>{/if}
{:else}
 <div class="hub">
 <h1>Ý tưởng và cẩm nang</h1>
 {#if !tag&&!q&&!kind&&featured[0]}<article class="lead"><div class="label">Nội dung nổi bật · {kinds[featured[0].kind]}</div><h2>{featured[0].title}</h2><p>{featured[0].summary}</p><a href={'#/content/'+featured[0].slug}>Đọc {kinds[featured[0].kind].toLowerCase()} →</a></article>{/if}
 <section class="discover" aria-label="Khám phá theo chủ đề"><h2>Khám phá theo phòng và chủ đề</h2><div class="tags">{#each tags as t}<button aria-pressed={tag===t} onclick={()=>filter('tag',tag===t?'':t)}>{t}</button>{/each}</div></section>
 <div class="toolbar">
  <form onsubmit={search}><label><span class="grip-sr">Tìm nội dung</span><input name="q" type="search" placeholder="Tìm ý tưởng hoặc cẩm nang" value={q} /></label><button>Tìm</button></form>
  <label><span class="grip-sr">Loại nội dung</span><select value={kind} onchange={e=>filter('kind',e.currentTarget.value)}><option value="">Tất cả loại nội dung</option>{#each Object.entries(kinds) as [key,label]}<option value={key}>{label}</option>{/each}</select></label>
 </div>
 {#if q||tag||kind}<p class="results" aria-live="polite">{filtered.length} kết quả {tag?'· '+tag:''} <a href="#/content">Xóa bộ lọc</a></p>{/if}
 {#if filtered.length}<div class="cards">{#each filtered as item}<article><div class="label">{kinds[item.kind as Kind]}</div><h3><a href={'#/content/'+item.slug}>{item.title}</a></h3><p>{item.summary}</p><small>{item.tags.join(' · ')}</small></article>{/each}</div>
 {:else}<p class="empty">Chưa có nội dung phù hợp. Thử một phòng hoặc chủ đề khác.</p>{/if}
 </div>
{/if}
<style>
 .hub{max-width:1440px;margin:auto;padding:40px clamp(20px,4.5vw,64px) 80px}.hub h1{font:var(--page-heading);margin:0 0 28px}.label{font:var(--label);letter-spacing:.2px;color:var(--accent)}
 .lead{background:var(--subtle);padding:clamp(24px,4.4vw,64px);border-radius:12px;max-width:100%}.lead h2{font:var(--display);margin:12px 0 16px;max-width:25ch}.lead p{max-width:65ch;color:var(--muted);margin:0 0 24px}.lead a,.results a{color:var(--accent);font-weight:600}
 .discover h2{font:var(--section-heading);margin:40px 0 16px}.tags,.toolbar,.toolbar form{display:flex;align-items:center;flex-wrap:wrap;gap:8px}
 .tags button,.toolbar button,.toolbar select,.toolbar input{background:var(--surface);border:1px solid var(--line);color:var(--ink);border-radius:6px;min-height:40px;font:var(--label);padding:8px 12px}.tags button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);background:var(--subtle)}
 .toolbar{margin:32px 0 20px;justify-content:space-between}.toolbar form{flex:1}.toolbar input{width:min(65vw,320px)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:20px}
 .cards article{background:var(--surface);border-radius:8px;padding:24px}.cards h3{font:600 20px/26px var(--font);margin:8px 0}.cards h3 a{text-decoration:none}.cards h3 a:hover{text-decoration:underline}
 .cards p,.cards small,.empty{color:var(--muted)}.cards small{font:var(--label)}.results{display:flex;gap:12px;color:var(--muted)}.empty{padding:24px 0}
 @media(max-width:640px){.hub{padding-top:24px}.lead h2{font:var(--page-heading)}.toolbar{align-items:stretch;flex-direction:column}}
</style>
