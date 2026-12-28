<script lang="ts">
 import {kinds,uploadedMedia,resolveCategory,type CategoryOption,type Doc,type PublicItem} from './domain';
 import type {CatalogProduct} from '../storefront/catalog';
 import {apiBase} from '../../lib/api-config';
 import ProductCard from '../storefront/ProductCard.svelte';
 let {doc,items,products,categories,preview=false}:{doc:Doc;items:PublicItem[];products:CatalogProduct[];categories:CategoryOption[];preview?:boolean}=$props();
 const getProduct=(id:string)=>products.find(p=>p.id===id);
 const mediaUrl=(s:string)=>uploadedMedia(s)?apiBase+(preview?'/admin/editorial-media/':'/content-media/')+s.slice(6):s;
 const safeMedia=(s:string)=>uploadedMedia(s)||/^\/assets\/[a-zA-Z0-9/_-]+\.(?:png|jpe?g|webp|avif)$/.test(s);
</script>
<article class="content-reading">
 <nav class="crumb" aria-label="Đường dẫn"><a href="#/content">Ý tưởng</a><span aria-hidden="true"> / </span>{kinds[doc.kind]}</nav>
 {#if preview}<p class="mode">Bản xem trước riêng tư · Chưa thay đổi trang công khai</p>{/if}
 <p class="eyebrow">{kinds[doc.kind]}</p><h1 data-grip-title={preview?undefined:doc.seo_title||undefined}>{doc.title}</h1><p class="intro">{doc.summary}</p>
 {#if doc.tags.length}<div class="tags">{#each doc.tags as tag}<a href={'#/content?tag='+encodeURIComponent(tag)}>{tag}</a>{/each}</div>{/if}
 <div class="story">
 {#each doc.blocks as b}
  {#if b.kind==='heading'}<h2>{b.value}</h2>
  {:else if b.kind==='paragraph'}<p>{b.value}</p>
  {:else if b.kind==='callout'}<aside class="callout">{b.value}</aside>
  {:else if b.kind==='media' && safeMedia(b.value) && b.alt}<figure><img src={mediaUrl(b.value)} alt={b.alt} loading="lazy" /></figure>
  {:else if b.kind==='product'||b.kind==='products'}
    <div class="refs">{#each [...new Set(b.value.split(',').map(x=>x.trim()))] as id}
      {const product = $derived(getProduct(id))}
      {#if product}<ProductCard {product} />{:else if preview}<span class="warning">Sản phẩm tham chiếu không khả dụng: {id}</span>{/if}
    {/each}</div>
  {:else if b.kind==='category'}
    {const category = $derived(resolveCategory(b.value,categories))}
    {#if b.value==='all'||category}<a class="cta" href={b.value==='all'?'#/catalog':'#/catalog?category='+encodeURIComponent(category!.key)}>Khám phá {b.value==='all'?'danh mục sản phẩm':category!.key==='bench'?'ghế băng':category!.key==='sofa'?'ghế sofa':category!.label} →</a>{:else if preview}<span class="warning">Danh mục không khả dụng.</span>{/if}
  {:else if b.kind==='business'}<a class="cta" href={!preview&&doc.kind==='guide'?'#/business/new?source=guide&slug='+encodeURIComponent(doc.slug):'#/business'}>{b.value} →</a>
  {:else if b.kind==='related'}
    {const related = $derived(items.find(i=>(i.id===b.value||i.slug===b.value)&&i.slug!==doc.slug))}
    {#if related}<section class="related"><p class="eyebrow">Đọc tiếp</p><a href={'#/content/'+encodeURIComponent(related.slug)}>{related.title} →</a></section>{/if}
  {/if}
 {/each}</div>
</article>
<style>
 .content-reading{margin:0 auto;max-width:1040px;padding:40px clamp(20px,5vw,72px) 80px}.crumb{color:var(--muted);font:var(--label);margin-bottom:40px}
 .eyebrow{font:var(--label);letter-spacing:.2px;color:var(--accent);margin:0 0 12px}
 h1{font:var(--display);max-width:24ch;letter-spacing:-1.4px;margin:0 0 16px}.intro{max-width:65ch;font-size:18px;line-height:1.6;color:var(--muted);margin:0}
 .tags{display:flex;flex-wrap:wrap;gap:8px;margin:24px 0 32px}.tags a{padding:4px 10px;color:var(--muted);font:var(--label);border:1px solid var(--line);border-radius:4px;text-decoration:none}
 .story{max-width:76ch}.story h2{font:var(--section-heading);margin:40px 0 12px}.story>p{white-space:pre-line;line-height:1.7}
 .refs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:16px;margin:24px 0;} .refs>:global(*){max-width:350px}
 figure{margin:24px 0}figure img{max-width:100%;height:auto}.related,.callout,.mode{background:var(--subtle);padding:20px;border-radius:8px;margin:24px 0}.related a,.cta{color:var(--accent);font-weight:600}.cta{display:block;margin:20px 0}.warning{color:var(--danger)}
 @media(max-width:640px){.content-reading{padding-top:24px}h1{font:var(--page-heading);letter-spacing:-.5px}.crumb{margin-bottom:24px}}
</style>
