<script lang="ts">
  import type { Category } from './catalog';
  let { category=$bindable(), material=$bindable(), maxPrice=$bindable(), reset,categories=[],heading='Bộ lọc',defaultCategory='bench' }:{heading?:string;defaultCategory?:Category|'all';categories?:{key:string;label:string}[];category:Category|'all';material:string;maxPrice:number|null;reset:()=>void}=$props();
  let categoryFiltered=$derived(category!==defaultCategory);
</script>
<div class="filterset"><div class="railhead"><h2>{heading}</h2>{#if material || maxPrice!==null || categoryFiltered}<button onclick={reset}>Xóa bộ lọc</button>{/if}</div>
<details><summary>Danh mục{categoryFiltered?' · 1':''}</summary><div class="options">{#each [['all','Tất cả'],['bench','Ghế băng'],['sofa','Ghế sofa'],...categories.filter(c=>!['bench','sofa'].includes(c.key)).map(c=>[c.key,c.label])] as c}<label><input type="radio" value={c[0]} bind:group={category}/>{c[1]}</label>{/each}</div></details>
<details><summary>Chất liệu{material?' · 1':''}</summary><div class="options">{#each ['','Gỗ','Vải dệt'] as v}<label><input type="radio" value={v} bind:group={material}/>{v||'Tất cả'}</label>{/each}</div></details>
<details><summary>Giá{maxPrice!==null?' · 1':''}</summary><div class="options">{#each [[null,'Tất cả'],[2500000,'Đến 2.500.000₫'],[3200000,'Đến 3.200.000₫']] as v}<label><input type="radio" value={v[0]} bind:group={maxPrice}/>{v[1]}</label>{/each}</div></details>
</div>
<style>
.filterset{color:var(--ink,#24211d)}.railhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px}.railhead h2{font:600 17px/24px inherit;margin:0;font-size:17px}.railhead button{border:0;background:none;color:var(--accent,#805f24);font-size:12px;cursor:pointer}
details{border-top:1px solid var(--line,#d9d0c5)}details:last-child{border-bottom:1px solid var(--line,#d9d0c5)}summary{font-size:14px;font-weight:500;cursor:pointer;padding:15px 2px;display:flex;justify-content:space-between;align-items:center}summary::after{content:'+';font-size:18px;font-weight:400}details[open] summary::after{content:'−'}.options{display:grid;gap:12px;padding-bottom:18px;font-size:13px}label{display:flex;align-items:center;gap:8px;cursor:pointer}input{accent-color:var(--accent,#805f24)}
</style>
