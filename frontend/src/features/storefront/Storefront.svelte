<script lang="ts">
  import Browse from './Browse.svelte'; import Detail from './Detail.svelte';
  import {parseSavedPdpHint,productDetailRequestKey} from './saved-pdp-selection';
  import {listingRequestState} from './listing-request-state';
  import CartPreview from './CartPreview.svelte';import {localCartPreview,closeCartPreview} from './pending-add';import {onDestroy} from 'svelte';
  import {products,type CatalogProduct} from './catalog';import {getCatalogDetail} from './repository';import {isLive} from '../../lib/api-config';
  let {path='/'}:{path?:string}=$props();
  let current=$derived(path.replace(/^#/,'')),url=$derived(new URL(current||'/','https://grip.invalid')),
    match=$derived(url.pathname.match(/^\/(?:products|catalog\/product)\/([^/]+)\/?$/)), id=$derived(match?safeId(match[1]):'');
  let savedHint=$derived(parseSavedPdpHint(url.searchParams));
  let previousRoute='';$effect(()=>{const route=current;if(previousRoute&&previousRoute!==route)closeCartPreview();previousRoute=route;});onDestroy(closeCartPreview);
  function safeId(v:string){try{return decodeURIComponent(v)}catch{return v}}
  let product=$state<CatalogProduct|undefined>(undefined),retry=$state(0),loadedKey=$state(''),failedKey=$state(''),requestError=$state('');
  let requestKey=$derived(productDetailRequestKey(id,retry));
  let requestState=$derived(listingRequestState(requestKey,loadedKey,failedKey));
  let error=$derived(requestState==='failed'?requestError:'');
  $effect(()=>{const slug=id,key=requestKey;loadedKey='';failedKey='';product=undefined;requestError='';if(!slug)return;
    const ctl=new AbortController(),currentRequest=()=>!ctl.signal.aborted&&requestKey===key;
    getCatalogDetail(slug,ctl.signal).then(p=>{if(currentRequest()){product=p;loadedKey=key}})
      .catch(e=>{if(currentRequest()){requestError=(e instanceof Error?e.message:'')||'Không tải được sản phẩm.';failedKey=key}});return()=>ctl.abort();});
</script>
{#if match}
 {#if requestState==='pending'}<div class="system" aria-busy="true" role="status">Đang tải sản phẩm…</div>
 {:else if requestState==='ready'&&product}{#key JSON.stringify([product.id,savedHint])}<Detail {product} items={isLive?[]:products} live={isLive} {savedHint}/>{/key}
 {:else}<div class="system"><h1>{error||'Không tìm thấy sản phẩm'}</h1>{#if error}<button onclick={()=>retry++}>Thử lại</button>{/if}<a href="#/catalog">Trở về danh mục</a></div>{/if}
{:else}{#key current}<Browse all={products} page={url.pathname==='/search'?'search':url.pathname==='/collections'?'collections':'catalog'} initialQuery={url.searchParams.get('q')??''} initialCategory={url.searchParams.get('category')??''}/>{/key}{/if}
{#if $localCartPreview && $localCartPreview.route===current}<CartPreview live={isLive} preview={$localCartPreview} onClose={closeCartPreview}/>{/if}
<style>.system{padding:48px;min-height:50vh;background:var(--surface)}.system button,.system a{color:var(--accent);margin-right:12px}</style>
