<script lang="ts">
  import Icon from './Icon.svelte';
  import {defaultSignInChrome} from '../default-sign-in-chrome';
  import badge from './assets/badge.svg';
  let { cartCount = 0, active = '/catalog' }: { cartCount?: number; active?: string } = $props();
  let menuOpen = $state(false);
  const signInChrome=$derived(defaultSignInChrome(active));
  const checkoutPath=$derived(active.split("?")[0].replace(/\/$/,""));
  const cartCheckout=$derived(/^\/(?:cart|checkout)(?:\/|$)/.test(checkoutPath));
  const checkoutCompleted=$derived(checkoutPath.startsWith("/checkout/success"));
  let menuButton=$state<HTMLButtonElement>();
  const primary = [
    { href: '#/catalog', label: 'Khám phá' },
    { href: '#/collections', label: 'Bộ sưu tập' },
    { href: '#/content', label: 'Về GRIP' },
  ];
  const mobileExtra = [
    { href: '#/account/saved', label: 'Đã lưu' }, { href: '#/account', label: 'Tài khoản' },
    { href: '#/orders', label: 'Đơn hàng' }, { href: '#/business', label: 'Business Solutions' }
  ];
  function currentOf(href: string):'page'|'location'|undefined {
    const route=href.slice(1),path=active.split('?')[0];
    // PDP belongs to Explore without falsely labeling the catalog list as the
    // exact current page. Preserve the source's highlighted section.
    if(route==='/catalog'&&/^\/products?(?:\/|$)/.test(path))return 'location';
    return (route==='/catalog'&&path==='/')||path.startsWith(route)?'page':undefined;
  }
  function closeMenu(focus = false) { if (!menuOpen) return; menuOpen = false; if (focus) menuButton?.focus(); }
  function handleKey(e: KeyboardEvent) { if (e.key === 'Escape') closeMenu(true); }
</script>
<svelte:window onhashchange={() => closeMenu()} onkeydown={handleKey} />
<header class={["grip-header",cartCheckout&&"focused-cart"]} data-figma-desktop="637:103" data-figma-mobile="637:104">
  {#if cartCheckout}
    <div class="checkout-bar">
      <a href="#/catalog" class="brand" aria-label="GRIP, trang chủ">GRIP</a>
      <span class="checkout-label">Checkout</span>
      {#if !checkoutCompleted}<a href="#/catalog" class="checkout-exit">Thoát</a>{/if}
    </div>
  {:else if signInChrome}
    <div class="sign-in-bar">
      <a href="#/catalog" class="brand" aria-label="GRIP, trang chủ">GRIP</a>
      <nav class="sign-in-primary" aria-label="Điều hướng chính">{#each primary as link}
        <a href={link.href} aria-current={currentOf(link.href)}>{link.label}</a>
      {/each}</nav>
      <a href={signInChrome.desktop.accountHref} class="sign-in-account">{signInChrome.desktop.accountLabel}</a>
      <a href={signInChrome.mobile.backHref} class="sign-in-back">{signInChrome.mobile.backLabel}</a>
    </div>
  {:else}
  <div class="bar">
    <a href="#/catalog" class="brand" aria-label="GRIP, trang chủ">GRIP</a>
    <nav class="primary" aria-label="Điều hướng chính">{#each primary as link}
      <a href={link.href} aria-current={currentOf(link.href)}>{link.label}</a>
    {/each}</nav>
    <a href="#/search" class="search" aria-label="Tìm kiếm"><Icon name="search" /><span>Tìm kiếm</span></a>
    <nav class="utility" aria-label="Tiện ích">
      <a class="saved" href="#/account/saved" aria-label="Đã lưu"><Icon name="saved" /></a>
      <a class="account" href="#/account" aria-label="Tài khoản"><Icon name="account" /></a>
      <a class="cart" href="#/cart" aria-label={'Giỏ hàng' + (cartCount > 0 ? ', ' + cartCount + ' sản phẩm' : '')}>
        <Icon name="cart" />{#if cartCount > 0}<span class="badge" style:background-image={`url("${badge}")`}>{cartCount > 9 ? '9+' : cartCount}</span>{/if}
      </a>
      <button bind:this={menuButton} class="toggle" type="button" aria-expanded={menuOpen} aria-controls="grip-menu" aria-label={menuOpen ? 'Đóng menu' : 'Mở menu'} onclick={() => menuOpen = !menuOpen}>
        <Icon name={menuOpen ? 'close' : 'menu'} />
      </button>
    </nav>
  </div>
  {#if menuOpen}
    <nav class="drawer" id="grip-menu" aria-label="Điều hướng di động">
      {#each [...primary,...mobileExtra] as link}
        <a href={link.href} onclick={() => closeMenu()} aria-current={currentOf(link.href)}>{link.label}</a>
      {/each}
    </nav>
  {/if}
  {/if}
</header>
<style>
  .grip-header { position: relative; z-index: 2; background: var(--surface); border-bottom: 1px solid var(--line); }
  .bar { width: min(100%, 1440px); margin: 0 auto; height: 71px; padding: 0 clamp(20px, 2.25vw,32px); display: grid; grid-template-columns: minmax(80px,148fr) minmax(275px,510fr) minmax(160px,360fr) minmax(128px,358fr); align-items: center; }
  a { text-decoration: none; }
  .brand { width: fit-content; font: 700 18px/24px var(--font); }
  .primary, .utility { display: flex; align-items: center; }
  .primary { gap: clamp(10px, 2.5vw, 38px); font: 500 14px/20px var(--font); }
  .primary a:nth-child(3) { margin-left: clamp(0px,1.8vw,24px); } .primary a, .drawer a { white-space: nowrap; } .primary a:hover, .drawer a:hover, a[aria-current] { color: var(--accent); }
  .search { display: flex; align-items: center; gap: 7px; border: 1px solid var(--line); border-radius: 4px; height: 40px; padding: 0 14px; font: 500 13px/18px var(--font); }
  .utility { justify-content: flex-end; gap: 4px; }
  .utility a,.toggle { position: relative; width: 40px; height: 40px; display: inline-flex; align-items: center; justify-content: center; }
  .utility a:hover,.toggle:hover { background: var(--subtle); border-radius: 4px; }
  .badge { position:absolute; right: 1px; top: 5px; width: 12px; height: 12px; text-align:center; font: 600 8px/12px var(--font); color: var(--surface); background-repeat:no-repeat; background-position:center; }
  .toggle { display:none; background: transparent; border:0; padding:0; } .drawer {display:none;}
  @media(min-width:1150px){
    .primary{display:grid;grid-template-columns:100px 130px auto;gap:0;justify-content:start;}
    .primary a:nth-child(3){margin-left:0;}
    .utility{gap:14px;padding-right:20px;}
  }
  /* Default Account sign-in, native frames 838:1442 and 840:2057. */
  .sign-in-bar{height:63px;max-width:1440px;margin:auto;padding:0 clamp(32px,9.45vw,136px) 0 32px;display:flex;align-items:center}
  .sign-in-bar .brand{flex:0 0 96px;margin:0}
  .sign-in-primary{display:grid;grid-template-columns:112px 130px auto;align-items:center;font:var(--label);color:var(--muted)}
  .sign-in-primary a,.sign-in-account{white-space:nowrap}
  .sign-in-primary a:hover,.sign-in-account:hover{color:var(--accent)}
  .sign-in-account{margin-left:auto;font:var(--label);padding:12px 0;color:var(--accent)}
  .sign-in-back{display:none}
  @media(max-width:800px){
    .sign-in-bar{padding:0 20px;justify-content:space-between}
    .sign-in-bar .brand{flex:0 1 auto}
    .sign-in-primary,.sign-in-account{display:none}
    .sign-in-back{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:82px;padding:0 12px;border:1px solid var(--line);border-radius:8px;background:var(--subtle);color:var(--accent);font:var(--label);text-decoration:none}
  }
  .checkout-bar{display:flex;align-items:center;height:63px;max-width:1440px;margin:auto;padding:0 32px;gap:54px;font:var(--label)}
  .checkout-label{color:var(--accent)}
  .checkout-exit{margin-left:auto;margin-right:clamp(24px,6.4vw,92px);color:var(--muted);padding:12px 0}
  @media(max-width:650px){.checkout-bar{padding:0 30px 0 20px;gap:48px}.checkout-bar .brand{margin-right:0}.checkout-bar:has(.checkout-exit) .checkout-label{display:none}.checkout-exit{margin-right:0}}
  @media(max-width: 800px) {
    .bar { height: 63px; display:flex; gap: 4px; padding: 0 clamp(16px,9.23077vw,36px) 0 20px; }
    .brand {margin-right:auto;} .primary,.search span,.utility .account,.utility .saved {display:none;}
    .search { border:0; width:40px; height:40px; justify-content:center; padding:0; } .utility {gap: 8px;} .toggle{display:inline-flex;}
    .drawer {display:grid; position:absolute; background:var(--surface); inset:100% 0 auto 0; border-bottom:1px solid var(--line); box-shadow:0 8px 16px #24211d0d; padding:8px 20px 12px;}
    .drawer a {padding:10px 4px; font:500 15px/24px var(--font);}
  }
</style>
