<script lang="ts">
  import type { Category } from './catalog';
  import Icon from '../../lib/foundation/Icon.svelte';
  const radioId=$props.id();
  let { category=$bindable(), material=$bindable(), maxPrice=$bindable(), reset,categories=[],heading='Bộ lọc',defaultCategory='bench' }:{heading?:string;defaultCategory?:Category|'all';categories?:{key:string;label:string}[];category:Category|'all';material:string;maxPrice:number|null;reset:()=>void}=$props();
  let categoryFiltered=$derived(category!==defaultCategory);
</script>
<div class="filterset"><div class="railhead"><h2>{heading}</h2>{#if material || maxPrice!==null || categoryFiltered}<button onclick={reset}>Xóa bộ lọc</button>{/if}</div>
<details><summary>Danh mục{categoryFiltered?' · 1':''}<span class="facet-chevron" aria-hidden="true"><Icon name="down"/></span></summary><div class="options">{#each [['all','Tất cả'],['bench','Ghế băng'],['sofa','Ghế sofa'],...categories.filter(c=>!['bench','sofa'].includes(c.key)).map(c=>[c.key,c.label])] as c}<label class="filter-option"><input type="radio" name={radioId+'-category'} value={c[0]} bind:group={category}/><span class="option-label">{c[1]}</span><span class="option-check" aria-hidden="true"><Icon name="check"/></span></label>{/each}</div></details>
<details><summary>Chất liệu{material?' · 1':''}<span class="facet-chevron" aria-hidden="true"><Icon name="down"/></span></summary><div class="options">{#each ['','Gỗ','Vải dệt'] as v}<label class="filter-option"><input type="radio" name={radioId+'-material'} value={v} bind:group={material}/><span class="option-label">{v||'Tất cả'}</span><span class="option-check" aria-hidden="true"><Icon name="check"/></span></label>{/each}</div></details>
<details><summary>Giá{maxPrice!==null?' · 1':''}<span class="facet-chevron" aria-hidden="true"><Icon name="down"/></span></summary><div class="options">{#each [[null,'Tất cả'],[2500000,'Đến 2.500.000₫'],[3200000,'Đến 3.200.000₫']] as v}<label class="filter-option"><input type="radio" name={radioId+'-price'} value={v[0]} bind:group={maxPrice}/><span class="option-label">{v[1]}</span><span class="option-check" aria-hidden="true"><Icon name="check"/></span></label>{/each}</div></details>
</div>
<style>
.filterset{color:var(--ink,#24211d)}.railhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px}.railhead h2{font:600 17px/24px inherit;margin:0;font-size:17px}.railhead button{border:0;background:none;color:var(--accent,#805f24);font-size:12px;cursor:pointer}
details{border-top:1px solid var(--line,#d9d0c5)}details:last-child{border-bottom:1px solid var(--line,#d9d0c5)}
/* 924:112/243: native disclosure chevron, 36px mobile/32px desktop
   selected option strip. Real native radios keep the immediate filter contract. */
summary{font-size:14px;font-weight:500;cursor:pointer;min-height:44px;padding:10px 8px 10px 0;box-sizing:border-box;display:flex;justify-content:space-between;align-items:center;gap:8px;list-style:none}
summary::-webkit-details-marker{display:none}
.facet-chevron{display:inline-flex;width:24px;height:24px;flex:none}
details[open]>summary .facet-chevron{transform:rotate(180deg)}
.options{display:grid;gap:8px;padding-bottom:18px;font-size:13px}
.filter-option{position:relative;display:flex;align-items:center;gap:8px;min-height:36px;box-sizing:border-box;padding:4px 12px 4px 16px;cursor:pointer;line-height:18px}
.filter-option input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer;z-index:1}
.option-label{flex:1;min-width:0;overflow-wrap:anywhere}
.option-check{visibility:hidden;display:inline-flex;width:24px;height:24px;flex:none}
.filter-option:has(input:checked){background:#f2e5ce}
.filter-option input:checked~.option-check{visibility:visible}
.filter-option:has(input:focus-visible){outline:2px solid var(--ink,#24211d);outline-offset:-2px}
summary:focus-visible{outline:2px solid var(--ink,#24211d);outline-offset:-2px}
@media(min-width:760px){summary{min-height:52px;padding:14px 0}.options{gap:4px}.filter-option{min-height:32px}}
@media(forced-colors:active){.filter-option{padding-left:32px}.filter-option input{opacity:1;width:16px;height:16px;inset:auto auto auto 8px}.filter-option:has(input:checked){outline:2px solid Highlight;outline-offset:-2px}.filter-option:has(input:focus-visible),summary:focus-visible{outline:2px solid ButtonText;outline-offset:-2px}}
</style>
