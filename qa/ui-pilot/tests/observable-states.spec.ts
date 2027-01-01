import { test, expect, type Locator, type Request, type Response } from '@playwright/test';
import { runPilot,type PilotCase,type PilotContext } from '../helpers/evidence';

test.describe.configure({timeout:180000});
const origin='http://127.0.0.1:4173';
const firstVisible=(l:Locator)=>l.filter({visible:true}).first();
const pageCase=(id:string,lane:PilotCase['lane'],node:string,width:number,height:number,srs:string,fixture:string):PilotCase=>({
  id,lane,node,native:{width,height},viewport:{width,height:width===390?844:900},scope:'page',srs,fixture
});
const panelCase=(id:string,lane:PilotCase['lane'],node:string,width:number,height:number,parentWidth:number,srs:string,fixture:string):PilotCase=>({
  id,lane,node,native:{width,height},viewport:{width:parentWidth,height:parentWidth===390?844:900},scope:'panel',srs,fixture
});
async function required(ctx:PilotContext,name:string,locator:Locator){
  if(!await ctx.visible(name,locator))throw Error('Expected rendered control missing');
  return locator;
}
async function publicGet(ctx:PilotContext,path:string,name:string){
  // Only the explicitly named public product URLs below, never a customer/staff record.
  const response=await ctx.page.request.get(origin+'/api/v1'+path,{timeout:12000,failOnStatusCode:false,maxRedirects:0});
  ctx.checkApi(name,response.status()===200,response.status());
  if(response.status()!==200)throw Error('Expected public response unavailable');
  try{
    const body=await response.json();ctx.checkApi(name+'-json',true,true);return body;
  }catch{ctx.checkApi(name+'-json',false,false);throw Error('Expected public JSON unavailable');}
}
const forbidden=['stock','inventory','warehouse','order_id','purchase_limit','warranty_claim','owner_id','email','phone'];
function shopperSafe(value:unknown):boolean{
  if(Array.isArray(value))return value.every(shopperSafe);
  if(value&&typeof value==='object')return Object.entries(value).every(([key,item])=>!forbidden.includes(key)&&shopperSafe(item));
  return true;
}
type PublicModel={id:string;slug:string;name:string;price_vnd:number;default_variant_id:string};
type CatalogPage={items:PublicModel[];total:number};
const seedModels=['moc','noma','cella'];
const browseQuery='/catalog/products?page=1&limit=12&sort=relevant&category='+encodeURIComponent('Ghế băng');
const countLabel=(count:number)=>new RegExp('^\\s*'+count+'\\s+sản phẩm\\s*$','i');
const resultsGrid=(page:PilotContext['page'])=>firstVisible(page.locator('.catalog-results .grid'));
const resultCount=(page:PilotContext['page'],n:number)=>firstVisible(page.locator('.toolbar [aria-live="polite"]').filter({hasText:countLabel(n)}));
async function catalogSeed(ctx:PilotContext):Promise<CatalogPage>{
  const result=await publicGet(ctx,browseQuery,'catalog-read-http-200') as CatalogPage;
  if(!ctx.checkApi('catalog-page-has-items-and-total',Array.isArray(result.items)&&Number.isInteger(result.total)))throw Error('Invalid public Catalog response');
  ctx.checkApi('catalog-page-shopper-fields',shopperSafe(result));
  const ids=result.items.map(m=>m.id);
  ctx.checkApi('catalog-model-identities-distinct',new Set(ids).size===ids.length,ids.length);
  if(result.total!==seedModels.length||ids.length!==seedModels.length||!seedModels.every(id=>ids.includes(id)))ctx.block('PUBLIC_CATALOG_SEED_UNAVAILABLE');
  for(const model of result.items){
    if(!ctx.checkApi('synthetic-default-reference-registered',ctx.allowSelection(model.id,model.default_variant_id)))throw Error('Synthetic default reference missing');
  }
  return result;
}
async function browse(ctx:PilotContext){
  const result=await catalogSeed(ctx);
  await ctx.page.goto('/#/catalog',{waitUntil:'domcontentloaded'});
  const grid=await required(ctx,'browse-result-grid-visible',resultsGrid(ctx.page));
  for(const model of result.items){
    await required(ctx,'seed-product-visible-in-grid',firstVisible(grid.getByText(model.name,{exact:true})));
  }
  await required(ctx,'browse-result-count-visible',resultCount(ctx.page,result.total));
  return result;
}
async function pdp(ctx:PilotContext){
  await catalogSeed(ctx); // Authorize only the actual seed defaults for ordinary related-card offer reads.
  const result=await publicGet(ctx,'/catalog/products/moc','product-detail-http-200');
  if(!ctx.checkApi('product-detail-shape',!!result?.model&&Array.isArray(result.variants)))throw Error('Invalid public detail');
  if(result.model.id!=='moc')ctx.block('PUBLIC_PDP_SEED_UNAVAILABLE');
  ctx.checkApi('product-detail-shopper-fields',shopperSafe(result));
  const defaults=result.variants.filter((v:{id:string})=>v.id===result.model.default_variant_id);
  if(!ctx.checkApi('explicit-current-default-variant',defaults.length===1,defaults.length))throw Error('Current default unavailable');
  for(const variant of result.variants){
    if(!ctx.checkApi('synthetic-pdp-variant-registered',ctx.allowSelection('moc',variant.id)))throw Error('Synthetic variant reference missing');
  }
  const variant=defaults[0];
  const selection=variant.typed_selection??Object.fromEntries(['finish','size','pack'].filter(k=>typeof variant[k]==='string'&&variant[k]).map(k=>[k,variant[k]]));
  if(!ctx.allowResolveDimensions(selection))ctx.block('SEED_RESOLVE_SHAPE_UNSUPPORTED');
  await ctx.page.goto('/#/products/moc',{waitUntil:'domcontentloaded'});
  await required(ctx,'product-title-visible',firstVisible(ctx.page.getByRole('heading',{name:result.model.name,exact:true})));
  const price=Number(result.model.price_vnd);
  if(Number.isSafeInteger(price)&&price>0){
    const formatted=new Intl.NumberFormat('vi-VN').format(price);
    // A visible exact current regular price, possibly including the currency suffix.
    await required(ctx,'product-price-visible',firstVisible(ctx.page.getByText(new RegExp(formatted.replace(/[.*+?^$(){}|[\]\\]/g,'\\$&')+'\\s*(?:₫|đ|VND)','i'))));
  }else ctx.checkApi('product-price-positive-safe',false);
}
function nearestSection(text:Locator):Locator{return text.locator('xpath=ancestor::section[1]');}

const catalogFixture='compose-public-seed-differs-from-rich-design';
const guestFixture='anonymous-no-authentication';
const contentFixture='public-content-seed-or-natural-empty';
const ownerFixture='owned-list-auth-fixture-not-provisioned';
const draftFixture='authorized-existing-admin-draft-not-provisioned';

for(const [label,width,height,node] of [['desktop',1440,2360,'864:4561'],['mobile',390,2220,'864:4562']] as const){
  const c=pageCase('browse-loaded-'+label,'storefront',node,width,height,'Catalog PUBLIC-001/008; Browse 12–24',catalogFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{await browse(ctx);}));
}

{
  const c=pageCase('browse-filter-desktop','storefront','924:112',1440,2360,'Catalog PUBLIC-008; Browse 18–23',catalogFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{
    const unfiltered=await browse(ctx);
    const filtered=await publicGet(ctx,browseQuery+'&material='+encodeURIComponent('Gỗ'),'material-filter-http-200') as CatalogPage;
    if(!ctx.checkApi('material-filter-response-shape',Array.isArray(filtered.items)&&Number.isInteger(filtered.total)))throw Error('Public filter response unavailable');
    ctx.checkApi('material-filter-shopper-fields',shopperSafe(filtered));
    if(filtered.total===0||filtered.total>=unfiltered.total||filtered.items.length!==filtered.total||!filtered.items.every(m=>seedModels.includes(m.id)))ctx.block('WOOD_FILTER_VARIATION_NOT_IN_SEED');
    const side=page.getByRole('complementary',{name:'Bộ lọc máy tính',exact:true});
    const group=await required(ctx,'material-group-visible',firstVisible(side.getByText('Chất liệu',{exact:true})));
    const wood=firstVisible(side.getByRole('radio',{name:'Gỗ',exact:true}));
    if(!await wood.isVisible())await group.click();
    await required(ctx,'wood-filter-choice-visible',firstVisible(side.getByText('Gỗ',{exact:true})));
    await required(ctx,'wood-filter-radio-visible',wood);
    await expect(wood).not.toBeChecked();await wood.check();await expect(wood).toBeChecked();
    await required(ctx,'material-filter-count-visible',resultCount(page,filtered.total));
    const grid=await required(ctx,'filtered-result-grid-visible',resultsGrid(page));
    for(const model of filtered.items)await required(ctx,'filtered-product-visible-in-grid',firstVisible(grid.getByText(model.name,{exact:true})));
    for(const excluded of unfiltered.items.filter(m=>!filtered.items.some(f=>f.id===m.id))){
      ctx.check('excluded-product-absent-from-result-grid',await grid.getByText(excluded.name,{exact:true}).count()===0);
    }
  }));
}
{
  const c=pageCase('browse-filter-mobile','storefront','924:243',390,2220,'Catalog Browse 18–23; keyboard open/close',catalogFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{
    await browse(ctx);
    const opener=await required(ctx,'mobile-filter-button-visible',firstVisible(page.getByRole('button',{name:/Lọc sản phẩm/i})));
    await opener.click();
    const dialog=await required(ctx,'mobile-filter-dialog-visible',firstVisible(page.getByRole('dialog')));
    ctx.check('dialog-contains-keyboard-focus',await dialog.evaluate(el=>el.contains(document.activeElement)));
    return {afterCapture:async()=>{
      await page.keyboard.press('Escape');
      try{await dialog.waitFor({state:'hidden',timeout:5000});ctx.check('escape-closes-filter',true);}
      catch{ctx.check('escape-closes-filter',false);}
      ctx.check('filter-opener-focus-restored',await opener.evaluate(el=>el===document.activeElement));
    }};
  }));
}

for(const [label,width,height,node] of [['desktop',1440,1800,'864:4563'],['mobile',390,2600,'864:4564']] as const){
  const c=pageCase('pdp-default-'+label,'storefront',node,width,height,'Catalog PUBLIC-002/003/007; PDP 27–34',catalogFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{await pdp(ctx);}));
}
for(const [label,width,height,parent,node] of [['desktop',720,480,720,'1002:9844'],['mobile',390,600,390,'1002:9845']] as const){
  const c=panelCase('pdp-no-reviews-'+label,'storefront',node,width,height,parent,'ENG-PUB-REV-001/002; ENG-CAT-001/002',catalogFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{
    const summary=await publicGet(ctx,'/engagement/products/moc/reviews','public-reviews-http-200');
    if(summary?.count!==0)ctx.block('EMPTY_REVIEW_FIXTURE_UNAVAILABLE');
    ctx.checkApi('empty-review-null-average',summary.average===null);
    ctx.checkApi('empty-review-list',Array.isArray(summary.reviews)&&summary.reviews.length===0);
    ctx.checkApi('empty-review-no-next-page',summary.next_offset===null);
    await pdp(ctx);
    const empty=await required(ctx,'honest-no-review-copy',firstVisible(page.getByText('Chưa có đánh giá được hiển thị.',{exact:true})));
    const panel=nearestSection(empty);
    if(await panel.isVisible()){
      ctx.check('empty-review-no-observed-zero-rating-pattern',await panel.getByText(/(?:^|\D)0(?:[.,]0+)?\s*(?:\/\s*5|sao|★|[·•]\s*0\s+đánh giá)/i).count()===0);
      await required(ctx,'public-review-navigation',firstVisible(panel.getByRole('link',{name:/Xem tất cả đánh giá/i})));
      return {panel};
    }
    ctx.check('review-section-panel-found',false);
    return {};
  }));
}

// Guest default sign-in is a focused shell on both approved viewports.
// These checks observe the existing rendered links only; they never follow them.
async function checkGuestSignInChrome(ctx:PilotContext,label:'desktop'|'mobile'){
  const page=ctx.page;
  if(!ctx.check('guest-default-sign-in-route',page.url()===origin+'/#/account/sign-in'))return;
  const headers=page.getByRole('banner').filter({visible:true});
  const headerCount=await headers.count();
  ctx.check('guest-visible-banner-count',headerCount===1,headerCount);
  if(headerCount!==1)return;
  const header=headers.first();
  const visibleLink=(root:Locator,name:string|RegExp)=>root.getByRole('link',{name,exact:typeof name==='string'}).filter({visible:true});
  async function checkLink(root:Locator,name:string|RegExp,key:string,href:string,text?:string){
    const links=visibleLink(root,name), count=await links.count();
    ctx.check(key+'-visible-count',count===1,count);
    if(count!==1)return;
    const link=links.first();
    ctx.check(key+'-destination',await link.getAttribute('href')===href);
    // Observe only equality, never record raw page text or URLs.
    if(text!==undefined)ctx.check(key+'-visible-label',(await link.innerText()).trim()===text);
  }
  await checkLink(header,'GRIP, trang chủ','guest-header-brand','#/catalog');
  for(const [key,name] of [['search','Tìm kiếm'],['saved','Đã lưu'],['cart',/^Giỏ hàng(?:,.*)?$/i]] as const){
    const count=await visibleLink(header,name).count();
    ctx.check('guest-header-no-'+key,count===0,count);
  }
  const menuCount=await header.getByRole('button',{name:/^(?:Mở|Đóng) menu$/i}).filter({visible:true}).count();
  ctx.check('guest-header-no-menu-toggle',menuCount===0,menuCount);
  const nav=header.getByRole('navigation',{name:'Điều hướng chính',exact:true}).filter({visible:true});
  const navCount=await nav.count();
  const main=page.getByRole('main').filter({visible:true});
  const mainCount=await main.count();
  ctx.check('guest-main-visible-count',mainCount===1,mainCount);
  const backName=/^(?:←\s*)?Quay lại$/i;
  if(label==='desktop'){
    ctx.check('guest-desktop-primary-navigation-visible',navCount===1,navCount);
    if(navCount===1){
      await checkLink(nav.first(),'Khám phá','guest-desktop-explore','#/catalog');
      await checkLink(nav.first(),'Bộ sưu tập','guest-desktop-collections','#/collections');
      await checkLink(nav.first(),'Về GRIP','guest-desktop-about','#/content');
    }
    // Existing Account utility is now a text link, not the old icon-only link.
    await checkLink(header,'Tài khoản','guest-desktop-account','#/account','Tài khoản');
    const topBackCount=await visibleLink(header,backName).count();
    ctx.check('guest-desktop-no-mobile-header-back',topBackCount===0,topBackCount);
    // Check existing Catalog escape behavior, not the ambiguous Figma back label.
    if(mainCount===1)await checkLink(main.first(),backName,'guest-desktop-card-back','#/catalog');
  }else{
    ctx.check('guest-mobile-no-desktop-navigation',navCount===0,navCount);
    const accountCount=await visibleLink(header,'Tài khoản').count();
    ctx.check('guest-mobile-no-desktop-account',accountCount===0,accountCount);
    await checkLink(header,'Quay lại','guest-mobile-header-back','#/catalog','Quay lại');
    const allBackCount=await page.getByRole('link',{name:backName}).filter({visible:true}).count();
    ctx.check('guest-mobile-only-one-visible-back',allBackCount===1,allBackCount);
    if(mainCount===1){
      const count=await visibleLink(main.first(),backName).count();
      ctx.check('guest-mobile-no-visible-card-back',count===0,count);
    }
  }
}

for(const [label,width,node] of [['desktop',1440,'838:1442'],['mobile',390,'840:2057']] as const){
  const c=pageCase('guest-sign-in-'+label,'account',node,width,760,'ACC-PUB-001/002; account guest entry',guestFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{
    await catalogSeed(ctx); // Fresh guest shell may load read-only seed Catalog offers.
    await page.goto('/#/account/sign-in',{waitUntil:'domcontentloaded'});
    await required(ctx,'sign-in-heading-visible',firstVisible(page.getByRole('heading',{name:/Đăng nhập/i})));
    const email=await required(ctx,'email-field-visible',firstVisible(page.locator('input[type="email"]')));
    const pass=await required(ctx,'password-field-visible',firstVisible(page.locator('input[type="password"]')));
    ctx.check('guest-fields-empty',await email.inputValue()===''&&await pass.inputValue()==='');
    ctx.check('email-required',await email.evaluate(el=>(el as HTMLInputElement).required));
    ctx.check('password-required',await pass.evaluate(el=>(el as HTMLInputElement).required));
    await checkGuestSignInChrome(ctx,label);
    return {afterCapture:async()=>{
      await email.focus();
      let reached=false;
      for(let i=0;i<4;i++){await page.keyboard.press('Tab');if(await pass.evaluate(el=>el===document.activeElement)){reached=true;break;}}
      ctx.check('password-reachable-by-keyboard-from-email',reached);
    }};
  }));
}
for(const [label,width,height,node] of [['desktop',1440,980,'1001:9456'],['mobile',390,1120,'1001:9457']] as const){
  const c=pageCase('owned-saved-hub-'+label,'account',node,width,height,'ENG-SAV-001/002/006',ownerFixture);
  test(c.id,async({page})=>{
    const login=await page.request.post(origin+'/api/v1/auth/login',{data:{
      email:process.env.QA_CUSTOMER_EMAIL,password:process.env.QA_CUSTOMER_PASSWORD,
    }});
    expect(login.ok()).toBe(true);
    const saved=await page.request.put(origin+'/api/v1/engagement/lists/default/items/moc?variant_id=natural');
    expect(saved.ok()).toBe(true);
    await page.setViewportSize(c.viewport);
    await page.goto('/#/saved');
    await expect(page.getByRole('heading',{level:1,name:'Đã lưu'})).toBeVisible();
    await expect(page.getByRole('link',{name:'Xem Ghế băng Mộc'})).toBeVisible();
  });
}

const emptyContent=/Chưa có nội dung phù hợp/i;
for(const [label,width,height,node] of [['desktop',1440,1140,'864:3790'],['mobile',390,1540,'864:3830']] as const){
  const c=pageCase('public-ideas-loaded-'+label,'content-admin',node,width,height,'Content public discovery; visible public article link',contentFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{
    await catalogSeed(ctx); // Permit only known seed default offers if public Content renders product references.
    // Observe only the existing public list request; do not send a new request.
    // Fail closed on duplicates, pending/failed responses or any uncertain body.
    const listUrl=origin+'/api/v1/content', bareUrl=origin+'/#/content';
    const matches=(r:Request)=>r.url()===listUrl&&r.method()==='GET';
    let count=0,received=0,finished=false,failed=false;
    let observed:Request|undefined, response:Response|undefined;
    const started=(r:Request)=>{if(matches(r)){count++;if(count===1)observed=r;}};
    const seen=(r:Response)=>{if(matches(r.request())){received++;if(r.request()===observed)response=r;}};
    const complete=(r:Request)=>{if(r===observed)finished=true;};
    const broken=(r:Request)=>{if(r===observed)failed=true;};
    page.on('request',started);page.on('response',seen);
    page.on('requestfinished',complete);page.on('requestfailed',broken);
    try{
      await page.goto('/#/content',{waitUntil:'domcontentloaded'});
      await required(ctx,'ideas-hub-heading',firstVisible(page.getByRole('heading',{name:/Ý tưởng & cảm hứng/i})));
      const article=firstVisible(page.locator('main a[href^="#/content/"]'));
      try{await article.waitFor({state:'visible',timeout:10000});}
      catch{
        if(page.url()===bareUrl&&count===1&&received===1&&finished&&!failed&&response?.status()===200&&
           !observed?.redirectedFrom()){
          // Only retain a boolean; no response body or exception leaves memory.
          let timer:ReturnType<typeof setTimeout>|undefined;
          const empty=await Promise.race([
            response.json().then((value:unknown)=>Array.isArray(value)&&value.length===0,()=>false),
            new Promise<boolean>(resolve=>{timer=setTimeout(()=>resolve(false),2000);}),
          ]).finally(()=>clearTimeout(timer));
          if(empty&&page.url()===bareUrl&&count===1&&received===1&&finished&&!failed&&
             await firstVisible(page.getByRole('region',{name:'Danh sách nội dung',exact:true})
               .getByRole('heading',{name:'Chưa có nội dung',exact:true})).isVisible()&&
             !await article.isVisible()&&page.url()===bareUrl&&count===1&&received===1&&!failed){
            ctx.block('PUBLISHED_CONTENT_FIXTURE_EMPTY');
          }
        }
        throw Error('Expected public content link not present');
      }
      ctx.check('public-content-link-visible',await article.isVisible());
    }finally{
      page.off('request',started);page.off('response',seen);
      page.off('requestfinished',complete);page.off('requestfailed',broken);
    }
  }));
}
for(const [label,width,height,parent,node] of [['desktop',720,520,1440,'864:3853'],['mobile',390,600,390,'864:3861']] as const){
  const c=panelCase('public-ideas-empty-'+label,'content-admin',node,width,height,parent,'Content discovery empty result and clear',contentFixture);
  test(c.id,async({page,browser})=>runPilot(c,page,browser,async ctx=>{
    await catalogSeed(ctx); // Permit only known seed default offers if public Content renders product references.
    await page.goto('/#/content',{waitUntil:'domcontentloaded'});
    await required(ctx,'ideas-hub-heading',firstVisible(page.getByRole('heading',{name:/Ý tưởng & cảm hứng/i})));
    const empty=firstVisible(page.getByText(emptyContent));
    let filtered=false;
    if(!await empty.isVisible()){
      // The CI fixture publishes an article, so filtering to guides produces
      // an empty result without removing published content.
      const typeFilter=await required(ctx,'content-type-filter-visible',
        page.getByRole('combobox',{name:'Loại nội dung',exact:true}));
      await typeFilter.selectOption('guide');
      filtered=true;
      await empty.waitFor({state:'visible'});
    }
    await required(ctx,'honest-content-empty-copy',empty);
    const panel=nearestSection(empty);
    return {panel:await panel.isVisible()?panel:undefined,afterCapture:async()=>{
      if(filtered){
        const clear=await required(ctx,'clear-content-filter-visible',firstVisible(page.getByText('Xóa bộ lọc',{exact:true})));
        await clear.focus();await page.keyboard.press('Enter');
        await required(ctx,'ideas-hub-restored',firstVisible(page.getByRole('heading',{name:/Ý tưởng & cảm hứng/i})));
      }
    }};
  }));
}
for(const [label,width,height,node] of [['desktop',1440,2100,'864:6118'],['mobile',390,2500,'864:6119']] as const){
  const c=pageCase('existing-admin-draft-'+label,'content-admin',node,width,height,'Content Admin existing private article draft',draftFixture);
  test(c.id,async({page})=>{
    const login=await page.request.post(origin+'/api/v1/admin/session',{data:{
      email:process.env.QA_STAFF_EMAIL,password:process.env.QA_STAFF_PASSWORD,
    }});
    expect(login.ok()).toBe(true);
    await page.setViewportSize(c.viewport);
    await page.goto('/#/admin/content');
    await page.getByRole('link',{name:'Mở Bản nháp kiểm thử CI'}).filter({visible:true}).click();
    await expect(page.getByText('Bản nháp',{exact:true}).filter({visible:true}).first()).toBeVisible();
    await expect(page.getByRole('textbox',{name:'Tiêu đề',exact:true})).toHaveValue('Bản nháp kiểm thử CI');
  });
}
