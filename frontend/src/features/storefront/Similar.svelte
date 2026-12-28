<script lang="ts">
 import {formatPrice,type CatalogProduct} from './catalog';let {items}:{items:CatalogProduct[]}=$props();
</script>
{#if items.length}<section class="similar"><h2>Sản phẩm tương tự</h2><p>Các lựa chọn khác trong danh mục.</p><div class="strip">{#each items as p (p.id)}<a href={'#/products/'+encodeURIComponent(p.slug??p.id)}>{#if p.image}<img src={p.image} alt="" loading="lazy"/>{:else}<div class="missing-image">Chưa có ảnh</div>{/if}<div class="copy"><strong>{p.name}</strong>{#if p.reason}<small>{p.reason}</small>{/if}<b>{formatPrice(p.price)}</b></div></a>{/each}</div></section>{/if}
<style>
.similar{margin-top:64px;padding-top:24px}.similar h2{font-size:22px;line-height:28px;margin:0}.similar>p{font-size:13px;color:var(--muted);margin:6px 0 0}.strip{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:18px}.strip a{display:block;min-width:0;text-decoration:none;color:var(--ink);overflow-wrap:anywhere}.strip img,.missing-image{display:block;width:100%;height:120px;object-fit:cover;border-radius:8px;background:var(--subtle)}.missing-image{display:grid;place-items:center;color:var(--muted);font-size:12px}.copy{display:grid;gap:6px;padding:12px 0}.strip strong{font-size:14px;font-weight:600}.strip small{font-size:12px;color:var(--muted)}.strip b{color:var(--accent);font-size:14px}.strip a:hover strong{text-decoration:underline}
@media(min-width:760px){.similar{margin-top:82px}.strip{grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}.strip img,.missing-image{height:170px}.strip strong{font-size:15px}}
</style>
