<script lang="ts">
  import {onMount,untrack} from 'svelte';import {isLive,apiBase} from '../api-config';
  let {active='/admin/products'}:{active?:string}=$props();
  let identity=$state<{display_name:string;role:string}|null>(null);let seq=0;
  async function refresh(){const n=++seq;identity=null;if(!isLive)return;try{const r=await fetch(apiBase+'/admin/session',{credentials:'include',cache:'no-store',headers:{Accept:'application/json'}});if(!r.ok)return;const s=await r.json();if(n===seq&&typeof s.display_name==='string'&&s.display_name.trim()&&['admin','support'].includes(s.role))identity={display_name:s.display_name,role:s.role};}catch{}}
  onMount(()=>{const update=()=>{void refresh();};window.addEventListener('grip-staff-session-changed',update);return()=>{++seq;window.removeEventListener('grip-staff-session-changed',update);}});
  $effect(()=>{const route=active;untrack(()=>{if(route.startsWith('/admin'))void refresh();});});
  const links=[{label:'Sản phẩm',href:'/admin/products'},{label:'Khuyến mãi',href:'/admin/promotions'},{label:'Business Solutions',href:'/admin/business'}];
</script>
<header class={["admin-bar",{"business-shell":active.startsWith('/admin/business'),"catalog-shell":active.startsWith('/admin/products'),"catalog-workspace-shell":/^\/admin\/products\/[^/?]+/.test(active)}]} data-figma="742:1207">
  <div class="inside">
    <a class="brand" href="#/admin/products" aria-label="GRIP, quản trị sản phẩm">{active.startsWith('/admin/business')?'GRIP Admin':'GRIP'}</a>
    <nav aria-label="Quản trị">{#each (identity?.role==='support'?[{label:'Khách hàng',href:'/admin/customers'}]:links) as link}<a href={'#' + link.href} aria-current={active.startsWith(link.href) ? 'page' : undefined}>{link.label}</a>{/each}</nav>
    {#if active.startsWith('/admin/business')}<span class="business-module" aria-label="Business Solutions">BS</span>{/if}
    {#if identity}<span class="operator" aria-label="Người vận hành hiện tại"><b>{identity.display_name}</b><small>{identity.role==='admin'?'Quản trị':'Hỗ trợ'}</small></span>{/if}
  </div>
</header>
<style>
 .admin-bar { background:var(--canvas); border-bottom:1px solid var(--line); }
 .inside {max-width:1440px;height:63px;margin:auto;padding:0 clamp(20px,2.2vw,32px);display:flex;align-items:center;gap:clamp(24px,3.6vw,52px);}
 a {text-decoration:none;} .brand {font:600 18px/24px var(--font);} nav{display:flex;gap:clamp(18px,2.8vw,40px);align-items:center;}
 nav a{font:500 13px/18px var(--font);color:var(--accent);white-space:nowrap;}nav a:hover{text-decoration:underline;text-underline-offset:4px;}
 .operator b,.operator small{display:block}.operator small{font-size:11px}.operator{margin-left:auto;font:500 13px/18px var(--font);color:var(--muted);padding-right:min(6vw,88px);}
 /* Keep the complete general-admin shortcut row visible at mobile widths.
    The Catalog and Business workspace shells keep their dedicated menus below. */
 @media(max-width:700px){
  .inside{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 12px;padding:8px 16px;height:auto;min-height:64px;}
  .brand{grid-row:1;grid-column:1}
  .operator{grid-row:1;grid-column:2;min-width:0;max-width:120px;margin-left:0;padding-right:0;text-align:right;overflow-wrap:anywhere;font-size:11px;}
  nav{grid-row:2;grid-column:1/-1;flex-wrap:wrap;gap:6px 12px;overflow:visible;min-width:0;}
  nav a{white-space:normal;overflow-wrap:anywhere;font-size:12px;}
 }
 /* Preserve the Catalog list/workspace operator spacing and alignment. */
 @media(min-width:360px) and (max-width:700px){.catalog-shell .operator{min-width:64px;text-align:left}}

 .business-shell{background:var(--surface)}
 .business-shell .inside{gap:18px;height:63px}
 .business-shell nav{gap:36px}
 .business-shell nav a:not([aria-current=page]){color:var(--muted)}
 .business-shell .operator{padding-right:min(5vw,72px);color:var(--accent)}
 .business-module{display:none}
 @media(max-width:700px){.business-shell .inside{display:flex;min-height:63px;height:auto;gap:12px;padding:12px 20px}.business-shell nav{display:none}.business-module{display:block;margin-left:auto;color:var(--accent);font:var(--label)}.business-shell .operator{padding:0;margin-left:0;max-width:96px;min-width:0;text-align:right}.business-shell .brand{white-space:nowrap;font-size:18px}}
 .catalog-workspace-shell .inside{height:44px;gap:14px;justify-content:space-between}.catalog-workspace-shell nav{display:none}
 @media(max-width:700px){.catalog-shell .inside{display:flex;height:54px;min-height:54px;padding:8px 24px;gap:12px;justify-content:space-between}.catalog-shell nav{display:none}.catalog-shell .operator{padding:0;margin-left:auto}}
</style>
