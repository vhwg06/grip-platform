<script lang="ts">
 import {kinds,type PublicItem} from './domain';
 import {editorialHref,firstEditorialImage} from './public-presentation';
 import EditorialMedia from './EditorialMedia.svelte';
 let {item,label,summary=true}:{item:PublicItem;label?:string;summary?:boolean}=$props();
 let image=$derived(firstEditorialImage(item));
</script>
<article class="editorial-card">
 {#if image}<div class="editorial-thumb"><EditorialMedia {image}/></div>{/if}
 <p class="card-label">{label??kinds[item.kind]}</p>
 <h3><a href={editorialHref(item)}>{item.title}</a></h3>
 {#if summary&&item.summary}<p class="card-summary">{item.summary}</p>{/if}
</article>
<style>
 .editorial-card{min-width:0;border:1px solid var(--line);border-radius:12px;background:var(--surface);padding:15px;overflow-wrap:anywhere}
 .editorial-thumb{height:78px;border-radius:8px;overflow:hidden;margin-bottom:12px}
 .card-label{font:var(--label);color:var(--accent);margin:0 0 6px}
 h3{font:600 16px/22px var(--font);margin:0}h3 a{text-decoration:none;color:var(--ink)}
 h3 a:hover{text-decoration:underline}.card-summary{font:400 13px/19px var(--font);color:var(--muted);margin:8px 0 0}
</style>
