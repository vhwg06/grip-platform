<script lang="ts">
  import Browse from './Browse.svelte'; import Detail from './Detail.svelte';
  import {parseSavedPdpHint} from './saved-pdp-selection';
  import CartPreview from './CartPreview.svelte';import {localCartPreview,closeCartPreview} from './pending-add';import {onDestroy} from 'svelte';
  import {products,type CatalogProduct} from './catalog';import {getCatalogDetail} from './repository';import {isLive} from '../../lib/api-config';
  let {path='/'}:{path?:string}=$props();
  let current=$derived(path.replace(/^#/,'')),url=$derived(new URL(current||'/','https://grip.invalid')),
    match=$derived(url.pathname.match(/^\/(?:products|catalog\/product)\/([^/]+)\/?$/)), id=$derived(match?safeId(match[1]):'');
  let savedHint=$derived(parseSavedPdpHint(url.searchParams));
  let previousRoute='';$effect(()=>{const route=current;if(previousRoute&&previousRoute!==route)closeCartPreview();previousRoute=route;});onDestroy(closeCartPreview);
  function safeId(v:string){try{return decodeURIComponent(v)}catch{return v}}
  let product=$state<CatalogProduct|undefined>(undefined),busy=$state(false),error=$state(''),retry=$state(0);
  $effect(()=>{const slug=id;void retry;if(!slug)return;const ctl=new AbortController();busy=true;error='';
    getCatalogDetail(slug,ctl.signal).then(p=>{if(!ctl.signal.aborted)product=p}).catch(e=>{if(!ctl.signal.aborted){product=undefined;error=e instanceof Error?e.message:'Không tải được sản phẩm.'}}).finally(()=>{if(!ctl.signal.aborted)busy=false;});return()=>ctl.abort();});
</script>
{#if match}
 {#if busy}<div class="system" aria-busy="true" role="status">Đang tải sản phẩm…</div>
 {:else if product}{#key JSON.stringify([product.id,savedHint])}<Detail {product} items={isLive?[]:products} live={isLive} {savedHint}/>{/key}
 {:else}<div class="system"><h1>{error||'Không tìm thấy sản phẩm'}</h1>{#if error}<button onclick={()=>retry++}>Thử lại</button>{/if}<a href="#/catalog">Trở về danh mục</a></div>{/if}
{:else}{#key current}<Browse all={products} page={url.pathname==='/search'?'search':url.pathname==='/collections'?'collections':'catalog'} initialQuery={url.searchParams.get('q')??''} initialCategory={url.searchParams.get('category')??''}/>{/key}{/if}
{#if $localCartPreview && $localCartPreview.route===current}<CartPreview live={isLive} preview={$localCartPreview} onClose={closeCartPreview}/>{/if}
<style>.system{padding:48px;min-height:50vh;background:var(--surface)}.system button,.system a{color:var(--accent);margin-right:12px}</style>
