<script lang="ts">
  import { formatPrice, type CatalogProduct } from './catalog';
  import {recommendationDetails} from './recommendation-details';
  let { items }: { items:CatalogProduct[] }=$props();
</script>
{#if items.length}<section class="rec"><h2>Gợi ý theo lựa chọn của bạn</h2><p>{items[0]?.reason??'Cùng chất liệu vải dệt để so sánh.'}</p>
  <div class="tiles">{#each items as p (p.id)}<a href={'#/products/'+encodeURIComponent(p.slug??p.id)}>{#if p.image}<img src={p.image} alt={p.name} loading="lazy"/>{/if}<div><strong>{p.name}</strong>{#each recommendationDetails(p) as detail}<small>{detail}</small>{/each}<b>{formatPrice(p.price)}</b></div></a>{/each}</div>
</section>{/if}
<style>
.rec{border-top:1px solid var(--line,#d9d0c5);padding-top:20px;margin-top:60px}.rec h2{font:600 17px/24px Geist,Arial,sans-serif;margin:0}.rec p{font-size:12px;color:var(--muted,#6f675e);margin:8px 0 44px}.tiles{display:grid;gap:16px}.tiles a{display:flex;align-items:flex-start;gap:16px;text-decoration:none;color:inherit}.tiles img{width:112px;height:112px;border-radius:8px;object-fit:cover}.tiles a div{padding-top:10px;display:grid;gap:8px}.tiles strong{font-size:13px}.tiles small{font-size:11px;color:var(--muted,#6f675e)}.tiles b{margin-top:6px;color:var(--accent,#805f24);font-size:12px}.tiles a:hover strong{text-decoration:underline}
@media(max-width:759px){
  .rec p{line-height:16px;margin-bottom:31px}
  /* Keep name, intent, evidence and price readable beside the 112px image.
     Longer translations or buyer font settings may naturally grow the row. */
  .tiles a div{min-width:0}
  .tiles strong,.tiles b{line-height:1.4}
  .tiles small{line-height:1.45}
  .tiles img{flex-shrink:0}
}
@media(min-width:760px){.rec{padding-top:24px}.tiles{grid-template-columns:repeat(auto-fill,minmax(200px,256px));gap:36px}.tiles a{display:block}.tiles img{width:100%;height:112px}.rec h2{font-size:20px}}
</style>
