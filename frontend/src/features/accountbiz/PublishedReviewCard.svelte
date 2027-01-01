<script lang="ts">
 import type {PublishedReviewCardRow} from './public-review-preview';
 let {r,preview=false}:{r:PublishedReviewCardRow;preview?:boolean}=$props();
</script>
<article class={['panel published-review-card', {'preview-card':preview}]}>
  {#if Number.isInteger(r.rating)&&r.rating>=1&&r.rating<=5}
   <!-- Native full-review star glyphs from 1002:9856/9857. Keep the exact integer available to AT and as a tooltip. -->
   <span class="published-review-rating" role="img" aria-label={r.rating+' / 5 sao'} title={r.rating+' / 5 sao'}>
    <svg viewBox="48 322 73 16" aria-hidden="true" focusable="false">{#each [1,2,3,4,5] as n}
     <path fill="currentColor" data-filled={n<=r.rating} transform={'translate('+((n-1)*14.3994)+' 0)'} d={n<=r.rating?'M51.03 337.255L52.635 332.485L48.765 329.89H53.505L55.2 324.775L56.925 329.89H61.635L57.765 332.485L59.4 337.255L55.2 334.21L51.03 337.255Z':'M51.208 337.72L52.963 332.53L48.763 329.74H53.878L55.753 324.16L57.628 329.74H62.743L58.543 332.53L60.268 337.72L55.753 334.39L51.208 337.72ZM52.858 335.455L55.753 333.265L58.648 335.455L57.463 332.185L60.103 330.475H56.938L55.753 326.86L54.553 330.475H51.373L54.043 332.185L52.858 335.455Z'}/>
    {/each}</svg>
   </span>
  {:else}<span>{r.rating} / 5</span>{/if}
  <div class="published-review-copy">{#if r.title}<strong>{r.title}</strong>{/if}<p>{r.body}</p>
   <small class="published-review-meta">{r.verified_purchase?'Đã mua hàng · ':''}{r.author_display} · {new Date(r.published_at).toLocaleDateString('vi-VN')}</small>
  </div>
 </article>
<style>
.published-review-card.panel{display:grid;grid-template-columns:73px minmax(0,1fr);gap:7px;align-items:start;min-width:0;min-height:112px;background:var(--surface);padding:16px 24px;border-radius:8px;overflow-wrap:anywhere}
.published-review-rating{display:block;width:73px;height:16px;color:var(--accent)}
.published-review-rating svg{display:block;width:100%;height:100%}
.published-review-copy{display:grid;gap:4px;min-width:0;align-content:start}
.published-review-copy strong{font:600 14px/20px var(--font)}
.published-review-copy p{font:400 13px/20px var(--font);white-space:pre-wrap;margin:0}
.published-review-meta{font:400 12px/18px var(--font);margin-top:2px;color:var(--muted)}
@media(max-width:599px){.published-review-card.panel{min-height:126px}}
/* Preview cards use the same source glyph/content presentation without changing the full route. */
.published-review-card.panel.preview-card{min-height:92px;padding-bottom:8px}
@media(max-width:759px){.published-review-card.panel.preview-card{min-height:110px;padding-right:16px}}
</style>
