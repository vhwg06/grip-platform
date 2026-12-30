<script lang="ts">
 import {editorialUrl,type EditorialImage} from './public-presentation';
 let {image,preview=false,eager=false}:{image:EditorialImage;preview?:boolean;eager?:boolean}=$props();
 let failed=$state(false);
 let src=$derived(editorialUrl(image,preview));
 $effect(()=>{const _src=src;failed=false;});
</script>
{#if failed}<div class="media-unavailable" role="img" aria-label={image.alt}>Hình ảnh chưa khả dụng</div>
{:else}<img {src} alt={image.alt} loading={eager?'eager':'lazy'} onerror={()=>failed=true}/>{/if}
<style>
 img,.media-unavailable{display:block;width:100%;height:100%;min-width:0;object-fit:cover;border-radius:inherit}
 .media-unavailable{display:grid;place-items:center;min-height:80px;background:var(--subtle);color:var(--muted);font:var(--label);padding:12px;text-align:center}
</style>
