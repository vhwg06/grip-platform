<script lang="ts">
  let { active = '/admin/products', operator = 'Linh Nguyễn' }: { active?: string; operator?: string } = $props();
  const links = [
    { label: 'Sản phẩm', href: '/admin/products' }, { label: 'Khuyến mãi', href: '/admin/promotions' },
    { label: 'Business Solutions', href: '/admin/business' },
  ];
</script>
<header class="admin-bar" data-figma="742:1207">
  <div class="inside">
    <a class="brand" href="#/admin/products" aria-label="GRIP, quản trị sản phẩm">GRIP</a>
    <nav aria-label="Quản trị">{#each links as link}<a href={'#' + link.href} aria-current={active.startsWith(link.href) ? 'page' : undefined}>{link.label}</a>{/each}</nav>
    <span class="operator">{operator}</span>
  </div>
</header>
<style>
 .admin-bar { background:var(--canvas); border-bottom:1px solid var(--line); }
 .inside {max-width:1440px;height:63px;margin:auto;padding:0 clamp(20px,2.2vw,32px);display:flex;align-items:center;gap:clamp(24px,3.6vw,52px);}
 a {text-decoration:none;} .brand {font:600 18px/24px var(--font);} nav{display:flex;gap:clamp(18px,2.8vw,40px);align-items:center;}
 nav a{font:500 13px/18px var(--font);color:var(--accent);white-space:nowrap;}nav a:hover{text-decoration:underline;text-underline-offset:4px;}
 .operator{margin-left:auto;font:500 13px/18px var(--font);color:var(--muted);padding-right:min(6vw,88px);}
 @media(max-width:700px){.inside{gap:16px;padding:0 16px;height:auto;min-height:64px;}nav{gap:12px;overflow:auto;min-width:0;}nav a{font-size:12px;} .operator{display:none;}}
</style>
