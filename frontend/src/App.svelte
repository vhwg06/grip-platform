<script lang="ts">
  import { onMount, tick, type Component } from 'svelte';
  import { Header, AdminHeader } from './lib/foundation';
  import { resolveRoute, routeTitle } from './lib/router.js';
  import { cartCount } from './features/commerce/cart';
  import PendingAddNotice from './features/storefront/PendingAddNotice.svelte';
  import {viewer} from './features/accountbiz/session';import {authContinuationNotice} from './features/accountbiz/auth-continuation-notice';import {continuationNoticeMatches,continuationIssueText} from './features/accountbiz/auth-continuation';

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
  let hash = $state(window.location.hash);
  let route = $derived(resolveRoute(hash));
  let activeFeature = $derived(route.feature);
  let view = $derived(files[paths[activeFeature]]?.());
  let main: HTMLElement;
  const cleanTitle = (title: string) => title.replace(/\s+/g,' ').trim();
  function updateTitle() {
    const heading = main?.querySelector<HTMLElement>('h1:not([hidden]), [role="heading"][aria-level="1"]:not([hidden])');
    const title = cleanTitle(heading?.dataset.gripTitle || heading?.textContent || routeTitle(route.path));
    document.title = (title || routeTitle(route.path)) + ' · GRIP';
  }
  onMount(() => {
    updateTitle();
    // The route renderer and asynchronous result/auth states own their heading.
    const observer = new MutationObserver(updateTitle);
    observer.observe(main, {childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['data-grip-title','hidden']});
    return () => observer.disconnect();
  });
  async function navigate() {
    const before = resolveRoute(hash).path;
    const after = resolveRoute(window.location.hash).path;
    hash = window.location.hash;
    if ($authContinuationNotice && after!==$authContinuationNotice.path)authContinuationNotice.set(null);
    if (before === after) return;
    document.title = routeTitle(after) + ' · GRIP';
    const pathChanged = before.split('?')[0] !== after.split('?')[0];
    if (pathChanged) window.scrollTo({top:0,behavior:'instant'});
    await tick();
    // The stable shell remains mounted while lazy modules and API results load.
    if (pathChanged && route.path === after) main?.focus({preventScroll:true});
    updateTitle();
  }
</script>
<svelte:window onhashchange={navigate} />
<a class="skip" href="#grip-main" onclick={(e) => {e.preventDefault(); main?.focus();}}>Đến nội dung chính</a>
{#if route.admin}<AdminHeader active={route.path} />{:else}<Header active={route.path} cartCount={$cartCount} />{/if}
<main id="grip-main" tabindex="-1" bind:this={main}>
  {#if !route.admin && !/^\/(?:cart|checkout)(?:[/?]|$)/.test(route.path)}<PendingAddNotice/>{/if}
  {#if $authContinuationNotice&&continuationNoticeMatches($authContinuationNotice,route.path,$viewer?.id)}<section class="status" role="alert"><p>Đăng nhập thành công. Một số thao tác hoặc dữ liệu chưa được xác nhận:</p><ul>{#each $authContinuationNotice.failed as kind}<li>{continuationIssueText[kind]}</li>{/each}</ul><p>Kiểm tra trạng thái trên trang này trước khi thử lại.</p><button type="button" onclick={()=>authContinuationNotice.set(null)}>Đóng</button></section>{/if}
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
</main>
<style>
 .skip {position:absolute;left:16px;top:-100px;background:var(--surface);color:var(--ink);z-index:20;padding:12px;}
 .skip:focus-visible{top:8px;} #grip-main:focus{outline:none;} .notice,.status{max-width:760px;margin:64px auto;padding:0 24px;} .notice h1{font:var(--page-heading);}
</style>
