import { test, expect, type Page, type Locator, type Response, type TestInfo } from '@playwright/test';

// Proposed, unregistered public UI evidence cases. No runtime result or design parity is implied.
const ORIGIN = 'http://127.0.0.1:4173';
const AUTHORED_AGAINST = 'fa450701d69448066ce108283fa316201844fbf0';
const SEED = ['moc', 'noma', 'cella'];
type Case = { id:string; node:string; native:[number,number]; viewport:[number,number]; scope:'page'|'panel'; fixture:string; srs:string };
type Observation = { name:string; passed:boolean };
type Result = { panel?:Locator; afterCapture?:()=>Promise<void> };
type Model = { id:string; slug:string; name:string; price_vnd:number; variant_count:number; default_variant_id:string };
type Variant = { id:string; sku:string; price_vnd:number; finish?:string };
type Catalog = { items:Model[]; total:number };
type Detail = { model:Model; variants:Variant[] };
class FixtureBlocked extends Error {}
class ObservedFailure extends Error {}

const visible = (l:Locator) => l.filter({visible:true}).first();
const exactUrl = (page:Page, route:string) => page.url() === ORIGIN + '/#' + route;
const knownSeed = (rows:Model[]) => rows.length === SEED.length && new Set(rows.map(m=>m.id)).size === rows.length && SEED.every(id=>rows.some(m=>m.id===id));
const modelShape = (m:unknown):m is Model => {
  if(!m || typeof m !== 'object') return false;
  const v=m as Model;
  return typeof v.id==='string' && typeof v.slug==='string' && typeof v.name==='string' &&
    !!v.id && !!v.slug && !!v.name && Number.isSafeInteger(v.price_vnd) && v.price_vnd>0 &&
    Number.isInteger(v.variant_count) && v.variant_count>0 && typeof v.default_variant_id==='string';
};
const variantShape = (v:unknown):v is Variant => !!v && typeof v==='object' &&
  typeof (v as Variant).id==='string' && typeof (v as Variant).sku==='string' &&
  !!(v as Variant).id && !!(v as Variant).sku && Number.isSafeInteger((v as Variant).price_vnd) && (v as Variant).price_vnd>0;
const shopperSafe = (v:unknown):boolean => {
  const forbidden=['stock','inventory','warehouse','order_id','purchase_limit','warranty_claim','owner_id','email','phone'];
  return Array.isArray(v) ? v.every(shopperSafe) :
    v!==null && typeof v==='object' ? Object.entries(v).every(([k,item])=>!forbidden.includes(k)&&shopperSafe(item)) : true;
};
function check(observations:Observation[], name:string, passed:boolean):void {
  observations.push({name,passed});
  try { expect(passed,name).toBe(true); } catch { throw new ObservedFailure(name); }
}
async function see(observations:Observation[], name:string, locator:Locator):Promise<Locator> {
  let shown=false;
  try { await locator.waitFor({state:'visible',timeout:10000}); shown=await locator.isVisible(); } catch { /* record only bounded observation */ }
  check(observations,name,shown);
  return locator;
}
// Observe the normal public GET started by the page, rather than replaying or injecting responses.
function responseFor(page:Page, path:string, matchesQuery: (u:URL)=>boolean = ()=>true):Promise<Response> {
  return page.waitForResponse(r=> {
    const u=new URL(r.url());
    return u.origin===ORIGIN && u.pathname==='/api/v1'+path && r.request().method()==='GET' &&
      !r.request().redirectedFrom() && matchesQuery(u);
  },{timeout:15000});
}
async function publicJson(observations:Observation[], response:Response, name:string):Promise<unknown> {
  check(observations,name+'-http-200',response.status()===200);
  let body:unknown;
  try { body=await response.json(); } catch { check(observations,name+'-json',false); }
  check(observations,name+'-json',true);
  return body;
}
const browseQuery=(u:URL, material?:string) => u.searchParams.get('page')==='1' &&
  u.searchParams.get('limit')==='12' && u.searchParams.get('sort')==='relevant' &&
  u.searchParams.get('category')==='Ghế băng' && (u.searchParams.get('material')??'')===(material??'');
async function parseCatalog(obs:Observation[], response:Response, label:string):Promise<Catalog> {
  const value=await publicJson(obs,response,label) as Catalog;
  check(obs,label+'-shape',!!value&&Array.isArray(value.items)&&value.items.length<=100&&Number.isInteger(value.total)&&value.items.every(modelShape));
  check(obs,label+'-shopper-fields',shopperSafe(value));
  return value;
}
async function cards(obs:Observation[], page:Page, models:Model[], total:number):Promise<void> {
  const grid=await see(obs,'result-grid-visible',visible(page.locator('.catalog-results .grid')));
  const count=page.locator('.toolbar [aria-live="polite"]').filter({hasText:new RegExp('^\\s*'+total+'\\s+sản phẩm\\s*$','i')});
  await see(obs,'result-count-visible',visible(count));
  for(const model of models) {
    const card=visible(grid.locator('.catalog-card').filter({has:page.getByRole('heading',{name:model.name,exact:true})}));
    await see(obs,'exact-current-card-visible',card);
    const link=await see(obs,'card-title-link-visible',visible(card.getByRole('link',{name:model.name,exact:true})));
    check(obs,'canonical-card-pdp-href',await link.getAttribute('href')==='#/products/'+encodeURIComponent(model.slug));
    if(model.variant_count>1) {
      const detail=await see(obs,'configurable-model-detail-action',visible(card.getByRole('link',{name:/Xem chi tiết|Chọn tùy chọn/})));
      check(obs,'configurable-model-detail-href',await detail.getAttribute('href')==='#/products/'+encodeURIComponent(model.slug));
      check(obs,'configurable-model-no-direct-add',await card.getByRole('button',{name:/Thêm vào giỏ/}).filter({visible:true}).count()===0);
    }
  }
}
async function browse(obs:Observation[], page:Page):Promise<Catalog> {
  const incoming=responseFor(page,'/catalog/products',u=>browseQuery(u));
  await page.goto(ORIGIN+'/#/catalog',{waitUntil:'domcontentloaded'});
  const result=await parseCatalog(obs,await incoming,'catalog-default');
  if(result.total!==SEED.length||!knownSeed(result.items))throw new FixtureBlocked('PUBLIC_CATALOG_SEED_UNAVAILABLE');
  await cards(obs,page,result.items,result.total);
  check(obs,'browse-current-route',exactUrl(page,'/catalog'));
  return result;
}
async function pdp(obs:Observation[],page:Page):Promise<Detail> {
  const incoming=responseFor(page,'/catalog/products/moc');
  await page.goto(ORIGIN+'/#/products/moc',{waitUntil:'domcontentloaded'});
  const result=await publicJson(obs,await incoming,'product-detail') as Detail;
  check(obs,'product-detail-shape',!!result&&modelShape(result.model)&&Array.isArray(result.variants)&&result.variants.length<=100&&result.variants.every(variantShape));
  check(obs,'product-detail-shopper-fields',shopperSafe(result));
  if(result.model.id!=='moc')throw new FixtureBlocked('PUBLIC_PDP_SEED_UNAVAILABLE');
  const defaults=result.variants.filter(v=>v.id===result.model.default_variant_id);
  check(obs,'exact-default-variant',defaults.length===1);
  const selected=defaults[0];
  await see(obs,'product-title',visible(page.getByRole('heading',{name:result.model.name,exact:true})));
  const price=await see(obs,'pdp-price-current',visible(page.locator('.price-proof .price')));
  const regular=visible(page.locator('.promoprice s'));
  const text=await (await regular.isVisible()?regular:price).innerText();
  check(obs,'pdp-regular-price-exact',Number(text.replace(/[^0-9]/g,''))===selected.price_vnd);
  const sku=await see(obs,'pdp-selected-sku-visible',visible(page.locator('.sku,.mobile-sku')));
  check(obs,'pdp-selected-sku-exact',(await sku.locator('b').innerText()).trim()===selected.sku);
  if(typeof selected.finish==='string'&&selected.finish) {
    const radio=await see(obs,'pdp-current-finish-visible',visible(page.getByRole('radio',{name:selected.finish,exact:true})));
    check(obs,'pdp-current-finish-checked',await radio.isChecked());
  }
  check(obs,'pdp-current-route',exactUrl(page,'/products/moc'));
  return result;
}

async function evidence(page:Page, testInfo:TestInfo, c:Case, exercise:(obs:Observation[])=>Promise<Result>):Promise<void> {
  const observations:Observation[]=[];
  let functional:'PASS_SCOPED'|'FAIL_OBSERVED'|'FIXTURE_BLOCKED'|'UNTESTED'='UNTESTED';
  let screenshot:'attached'|'unavailable'|'size-capped'='unavailable';
  let reason='NOT_EXECUTED_TO_COMPLETION',captureBoxCss:{width:number;height:number}|undefined,devicePixelRatio:number|undefined;
  let thrown:Error|undefined;
  try {
    await page.setViewportSize({width:c.viewport[0],height:c.viewport[1]});
    devicePixelRatio=await page.evaluate(()=>window.devicePixelRatio);
    const result=await exercise(observations);
    // Actual pixels at the existing target state only; no generated reference or image scaling.
    const dimensions=c.scope==='panel'&&result.panel ? await result.panel.boundingBox() :
      c.scope==='page' ? await page.evaluate(()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight})) : null;
    if(dimensions&&dimensions.width>0&&dimensions.height>0&&dimensions.width*dimensions.height<=12000000){
      captureBoxCss={width:dimensions.width,height:dimensions.height};
      try{
        const pixels=c.scope==='panel'&&result.panel?await result.panel.screenshot({timeout:8000}):await page.screenshot({fullPage:true,timeout:8000});
        if(pixels.length<=5*1024*1024){await testInfo.attach(c.id+'.actual.png',{body:pixels,contentType:'image/png'});screenshot='attached';}
        else screenshot='size-capped';
      }catch{/* screenshot unavailable is not a visual result */}
    }else if(dimensions)screenshot='size-capped';
    if(c.scope==='page'&&dimensions)check(observations,'document-horizontal-reflow',dimensions.width<=c.viewport[0]+1);
    if(result.afterCapture)await result.afterCapture();
    functional='PASS_SCOPED';reason='ACTUAL_BOUNDED_CHECKS_ONLY';
  }catch(e){
    if(e instanceof FixtureBlocked){functional='FIXTURE_BLOCKED';reason=e.message;}
    else if(e instanceof ObservedFailure){functional='FAIL_OBSERVED';reason='OBSERVED_ASSERTION_FAILED_REVIEW_REQUIRED';thrown=new Error('Bounded UI observation failed; see evidence.');}
    else{functional='UNTESTED';reason='RUNNER_OR_STATE_NOT_REACHED';thrown=new Error('Expected observable state was not reached; see evidence.');}
  }finally{
    const sha=process.env.GITHUB_SHA;
    await testInfo.attach(c.id+'.evidence.json',{contentType:'application/json',body:Buffer.from(JSON.stringify({
      case:c.id,authoredAgainst:AUTHORED_AGAINST,candidateSha:sha&&/^[a-f0-9]{40}$/.test(sha)?sha:null,
      figma:{node:c.node,native:{width:c.native[0],height:c.native[1]},referenceDiff:'NOT_PERFORMED',verdict:'UNVERIFIED'},
      viewport:page.viewportSize(),devicePixelRatio,scope:c.scope,captureBoxCss,screenshot,fixture:c.fixture,srs:c.srs,
      functional,reason,observations,comment:'No independent same-state reference diff or environment/guard verdict is implied.'
    },null,2))});
  }
  if(functional==='FIXTURE_BLOCKED')test.skip(true,reason);
  if(thrown)throw thrown;
}

const catalogFixture='ordinary-public-seed-may-differ-from-rich-Figma-data';
for(const [label,width,height,browseNode,pdpNode,reviewNode,reviewWidth,reviewHeight,parent] of [
  ['desktop',1440,2360,'864:4561','864:4563','1002:9844',720,480,720],
  ['mobile',390,2220,'864:4562','864:4564','1002:9845',390,600,390]
] as const){
  test('proposed Browse '+label,async({page},info)=>{
    const c:Case={id:'browse-'+label,node:browseNode,native:[width,height],viewport:[width,width===390?844:900],scope:'page',fixture:catalogFixture,srs:'Catalog PUBLIC-001/008; Browse 12–24; Listing Add 22A'};
    await evidence(page,info,c,async obs=>{await browse(obs,page);return {};});
  });
  test('proposed PDP '+label,async({page},info)=>{
    const c:Case={id:'pdp-'+label,node:pdpNode,native:[width,width===390?2600:1800],viewport:[width,width===390?844:900],scope:'page',fixture:catalogFixture,srs:'Catalog PUBLIC-002/003/007; PDP 29–35'};
    await evidence(page,info,c,async obs=>{await pdp(obs,page);return {};});
  });
  test('proposed PDP empty public reviews '+label,async({page},info)=>{
    const c:Case={id:'empty-reviews-'+label,node:reviewNode,native:[reviewWidth,reviewHeight],viewport:[parent,parent===390?844:900],scope:'panel',fixture:'natural-zero-public-review-fixture-only',srs:'ENG-PUB-REV-001/002; ENG-CAT-001/002'};
    await evidence(page,info,c,async obs=>{
      const incoming=responseFor(page,'/engagement/products/moc/reviews');
      await pdp(obs,page);
      const body=await publicJson(obs,await incoming,'public-reviews') as {count:number;average:number|null;reviews:unknown[];next_offset:number|null};
      check(obs,'review-shape',!!body&&Number.isInteger(body.count)&&Array.isArray(body.reviews)&&body.reviews.length<=100);
      if(body.count!==0)throw new FixtureBlocked('EMPTY_REVIEW_FIXTURE_UNAVAILABLE');
      check(obs,'truthful-zero-review-aggregate',body.average===null&&body.reviews.length===0&&body.next_offset===null);
      const empty=await see(obs,'empty-review-message',visible(page.getByText('Chưa có đánh giá được hiển thị.',{exact:true})));
      const panel=empty.locator('xpath=ancestor::section[1]');
      await see(obs,'review-semantic-panel',panel);
      const link=await see(obs,'public-review-link',visible(panel.getByRole('link',{name:/Xem tất cả đánh giá/i})));
      check(obs,'public-review-link-exact-product',await link.getAttribute('href')==='#/engagement/reviews?product=moc');
      check(obs,'no-fake-zero-star-rating',await panel.getByText(/(?:^|\D)0(?:[.,]0+)?\s*(?:\/\s*5|sao|★)/i).count()===0);
      return {panel};
    });
  });
}

test('proposed Browse desktop material filter',async({page},info)=>{
  const c:Case={id:'browse-material-desktop',node:'924:112',native:[1440,2360],viewport:[1440,900],scope:'page',fixture:catalogFixture,srs:'Catalog PUBLIC-008; Browse 18–23'};
  await evidence(page,info,c,async obs=>{
    const unfiltered=await browse(obs,page);
    const group=await see(obs,'material-group',visible(page.getByText('Chất liệu',{exact:true})));
    const wood=visible(page.getByText('Gỗ',{exact:true}));
    if(!await wood.isVisible())await group.click();
    await see(obs,'wood-option',wood);
    const incoming=responseFor(page,'/catalog/products',u=>browseQuery(u,'Gỗ'));
    await wood.click();
    const filtered=await parseCatalog(obs,await incoming,'catalog-wood');
    if(filtered.total<1||filtered.items.length!==filtered.total||filtered.total>=unfiltered.total||!filtered.items.every(m=>SEED.includes(m.id)))throw new FixtureBlocked('WOOD_FILTER_VARIATION_NOT_IN_SEED');
    await cards(obs,page,filtered.items,filtered.total);
    const grid=visible(page.locator('.catalog-results .grid'));
    for(const m of unfiltered.items.filter(x=>!filtered.items.some(y=>x.id===y.id)))check(obs,'excluded-card-absent',await grid.getByRole('heading',{name:m.name,exact:true}).count()===0);
    return {};
  });
});

test('proposed Browse mobile filter keyboard and focus',async({page},info)=>{
  const c:Case={id:'browse-filter-mobile',node:'924:243',native:[390,2220],viewport:[390,844],scope:'page',fixture:catalogFixture,srs:'Catalog Browse 18–23; mobile filter keyboard'};
  await evidence(page,info,c,async obs=>{
    await browse(obs,page);
    const opener=await see(obs,'filter-opener',visible(page.getByRole('button',{name:/Lọc sản phẩm/i})));
    await opener.click();
    const dialog=await see(obs,'filter-dialog',visible(page.getByRole('dialog')));
    const inside=()=>dialog.evaluate(el=>el.contains(document.activeElement));
    check(obs,'dialog-initial-focus',await inside());
    return {afterCapture:async()=>{
      await page.keyboard.press('Tab');check(obs,'dialog-tab-focus',await inside());
      await page.keyboard.press('Shift+Tab');check(obs,'dialog-reverse-tab-focus',await inside());
      await page.keyboard.press('Escape');
      let hidden=false;try{await dialog.waitFor({state:'hidden',timeout:5000});hidden=true;}catch{/* observed bounded failure */}
      check(obs,'escape-closes-dialog',hidden);
      check(obs,'filter-focus-restored',await opener.evaluate(el=>el===document.activeElement));
    }};
  });
});

