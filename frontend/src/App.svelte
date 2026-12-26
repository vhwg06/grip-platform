<script lang="ts">
  import type { Component } from 'svelte';
  import { Header, AdminHeader } from './lib/foundation';
  import { resolveRoute } from './lib/router.js';
  import { cartCount } from './features/commerce/cart';

  // Only load the active feature; one route renderer handles its own nested states.
  const files = import.meta.glob<{default: Component<{path: string}>}>([
    './features/storefront/Storefront.svelte', './features/commerce/Commerce.svelte',
    './features/accountbiz/AccountBiz.svelte', './features/admin/AdminApp.svelte',
    './features/content/Content.svelte'
  ]);
  const paths = {
    storefront: './features/storefront/Storefront.svelte', commerce: './features/commerce/Commerce.svelte',
    accountbiz: './features/accountbiz/AccountBiz.svelte', admin: './features/admin/AdminApp.svelte',
    content: './features/content/Content.svelte', notFound: '',
  };
  const names = { storefront: 'Khám phá', commerce: 'Mua sắm', accountbiz: 'Tài khoản & dịch vụ', admin: 'Quản trị', content: 'Nội dung', notFound: 'Không tìm thấy' };
  let hash = $state(window.location.hash);
  let route = $derived(resolveRoute(hash));
  let activeFeature = $derived(route.feature);
  let view = $derived(files[paths[activeFeature]]?.());
  function navigate() {hash = window.location.hash; window.scrollTo({ top:0, behavior:'instant' });}
</script>
<svelte:head><title>{names[route.feature]} · GRIP</title></svelte:head>
<svelte:window onhashchange={navigate} />
<a class="skip" href="#grip-main" onclick={(e) => {e.preventDefault(); document.getElementById('grip-main')?.focus();}}>Đến nội dung chính</a>
{#if route.admin}<AdminHeader active={route.path} />{:else}<Header active={route.path} cartCount={$cartCount} />{/if}
<div id="grip-main" tabindex="-1">
  {#if view}
    {#await view}
      <p class="status" role="status">Đang tải…</p>
    {:then mod}
      <mod.default path={route.path} />
    {:catch}
      <section class="notice"><h1>Không tải được màn hình</h1><p>Kiểm tra kết nối rồi tải lại trang.</p><a href="#/catalog">Về danh mục</a></section>
    {/await}
  {:else}
    <section class="notice"><h1>{route.feature === 'notFound' ? 'Không tìm thấy trang' : 'Nội dung chưa khả dụng'}</h1><p>Trang này chưa có nội dung để hiển thị.</p><a href="#/catalog">Về danh mục</a></section>
  {/if}
</div>
<style>
 .skip {position:absolute;left:16px;top:-100px;background:var(--surface);color:var(--ink);z-index:20;padding:12px;}
 .skip:focus-visible{top:8px;} #grip-main:focus{outline:none;} .notice,.status{max-width:760px;margin:64px auto;padding:0 24px;} .notice h1{font:var(--page-heading);}
</style>
