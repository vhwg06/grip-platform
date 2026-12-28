<script lang="ts">
 import {onMount,untrack} from 'svelte';import {staff} from './request';
 type SavedVariant={variant_id:string;label:string;pack?:string|null;pack_reference_id?:string|null};
 type Fixed={definition_id:string;label:string;value:unknown;reference_name:string|null};
 type Group={definition_id:string;label:string};
 type Snapshot={variants:SavedVariant[];groups:Group[];images:number;fixed:Fixed[];technical:Group[]};
 let {id,productRevision,typedRevision,legacyVariants,defaultId}:{id:string;productRevision:number;typedRevision:number;legacyVariants:{id:string;label:string;pack?:string}[];defaultId:string}=$props();
 let snapshot=$state<Snapshot|null>(null),pending=$state(false),error=$state(''),scopeOpen=$state(false);let seq=0;
 onMount(()=>{const mq=window.matchMedia('(min-width:761px)');scopeOpen=mq.matches;const change=(e:MediaQueryListEvent)=>{scopeOpen=e.matches;};mq.addEventListener('change',change);return()=>{mq.removeEventListener('change',change);seq++;};});
 async function load(key:string,legacy:typeof legacyVariants){const n=++seq;snapshot=null;pending=true;error='';const root='products/'+encodeURIComponent(key)+'/';try{
  const schema=await staff<{revision:number;dimensions:Group[]}>(root+'dimensions');
  const [gallery,fixed,variantData,technicalData]=await Promise.all([staff<{media:{id:string}[]}>(root+'gallery'),staff<Fixed[]>(root+'fixed-values'),
   schema.revision>0?staff<{variants:SavedVariant[]}>(root+'typed-variants'):Promise.resolve({variants:legacy.map(v=>({variant_id:v.id,label:v.label,pack:v.pack}))}),
   schema.revision>0?staff<{definitions:Group[]}>(root+'technical-definitions'):Promise.resolve({definitions:[]})
  ]);
  if(n===seq)snapshot={variants:variantData.variants,groups:schema.dimensions,images:gallery.media.length,fixed,technical:technicalData.definitions};
 }catch(e){if(n===seq)error=(e as Error).message;}finally{if(n===seq)pending=false;}}
 $effect(()=>{const k=id,revision=productRevision,typed=typedRevision,legacy=legacyVariants;void revision;void typed;untrack(()=>{void load(k,legacy);});});
 let packed=$derived(new Set(snapshot?.variants.filter(v=>v.pack).map(v=>v.pack_reference_id||v.pack)||[]).size);
 let defaultLabel=$derived(snapshot?.variants.find(v=>v.variant_id===defaultId)?.label);
 function valueText(v:Fixed){const x=v.value;if(v.reference_name)return v.reference_name;if(typeof x==='boolean')return x?'Có':'Không';if(x&&typeof x==='object'&&'millimetres_scaled' in x&&'scale' in x)return Number(x.millimetres_scaled)/Number(x.scale)+' mm';if(x&&typeof x==='object'&&'mm' in x)return String(x.mm)+' mm';if(x===null||x===undefined)return 'Chưa nhập';return String(x);}
</script>
<details class="catalog-scope" bind:open={scopeOpen} data-design-reference="743:1257 744:1386">
 <summary>Thông tin nhanh và phạm vi dữ liệu</summary>
 {#if pending}<p role="status">Đang tải thông tin đã lưu…</p>{:else if error}<p role="alert" class="scope-error">{error}</p><button type="button" class="textlink" onclick={()=>load(id,legacyVariants)}>Thử lại</button>{:else if snapshot}
 <section class="scope-card" aria-label="Thông tin nhanh"><h2>Thông tin nhanh</h2>
 <dl class="scope-counts"><dt>Phiên bản</dt><dd>{snapshot.variants.length}</dd><dt>Nhóm lựa chọn</dt><dd>{snapshot.groups.length}</dd><dt>Ảnh thư viện</dt><dd>{snapshot.images}</dd><dt>Quy cách bán khác nhau</dt><dd>{packed}</dd></dl>
 <p class="scope-default"><small>Phiên bản hiển thị đầu tiên</small><strong>{defaultLabel||'Chưa chọn phiên bản mặc định'}</strong></p>
 <p class="scope-muted">Dữ liệu đã lưu, không gồm tồn kho hay khuyến mãi.</p></section>
 <section class="scope-card" aria-label="Phạm vi dữ liệu"><h2>Phạm vi dữ liệu</h2><p class="scope-muted">Giá trị chung và giá trị theo phiên bản.</p>
 <h3>Dùng chung</h3>{#each snapshot.fixed as entry (entry.definition_id)}<p class="scope-field">{entry.label}: <strong>{valueText(entry)}</strong></p>{:else}<p class="scope-muted">Chưa thiết lập thuộc tính cố định.</p>{/each}
 <h3>Nhóm lựa chọn</h3><p>{snapshot.groups.map(g=>g.label).join(' · ')||'Chưa thiết lập nhóm lựa chọn.'}</p>
 <h3>Theo phiên bản</h3><p>Giá · SKU · Quy cách bán · Ảnh</p><p>Kỹ thuật: {snapshot.technical.map(g=>g.label).join(' · ')||'Chưa thiết lập định nghĩa kỹ thuật.'}</p>
 <h3>Không bao gồm</h3><p>Tồn kho · Khuyến mãi</p></section>
 {/if}
</details>
<style>
 .catalog-scope{margin-top:16px;min-width:0;border:1px solid var(--line);border-radius:10px;padding:12px;background:var(--canvas);overflow-wrap:anywhere}.catalog-scope summary{cursor:pointer;color:var(--accent);font:var(--label);padding:4px 0}.scope-card{border:1px solid var(--line);background:var(--surface);padding:16px;border-radius:8px;margin-top:12px;min-width:0}.scope-card h2{font:600 18px/24px var(--font);margin:0 0 12px!important}.scope-card h3{font:600 13px/18px var(--font);margin:16px 0 4px}.scope-card p{font-size:13px;line-height:18px;margin:6px 0!important}.scope-card small{font:var(--label);color:var(--muted);margin-bottom:4px}.scope-counts{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 8px;font-size:14px;margin:0}.scope-counts dt{color:var(--muted)}.scope-counts dd{margin:0;font-weight:600;text-align:right}.scope-default{border-top:1px solid var(--line);padding-top:12px;margin-top:14px!important}.scope-default strong{display:block}.scope-muted{color:var(--muted)}.scope-error{color:var(--danger);font-size:13px}.scope-field strong{font-weight:500}
 @media(max-width:760px){.catalog-scope{padding:12px;margin:12px 0}.scope-card{padding:12px}.scope-card h2{font-size:16px;line-height:22px}}
</style>
