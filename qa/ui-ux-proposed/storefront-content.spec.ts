import { test, expect, type Page, type Locator, type Request, type Response, type TestInfo } from '@playwright/test';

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
class StateNotReached extends Error {}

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
// Observe the ordinary public GET initiated by the page, never replay or inject responses.
// Dispose the observer on success, timeout, failed navigation, or a failed prerequisite.
function responseFor(page:Page,path:string,matchesQuery:(u:URL)=>boolean=()=>true){
  let resolve!:(r:Response|undefined)=>void,done=false,timer:ReturnType<typeof setTimeout>|undefined;
  const result=new Promise<Response|undefined>(accept=>{resolve=accept});
  function finish(response?:Response){
    if(done)return;done=true;if(timer)clearTimeout(timer);page.off('response',observe);resolve(response);
  }
  function observe(r:Response){
    const u=new URL(r.url());
    if(u.origin===ORIGIN&&u.pathname==='/api/v1'+path&&r.request().method()==='GET'&&!r.request().redirectedFrom()&&matchesQuery(u))finish(r);
  }
  page.on('response',observe);timer=setTimeout(()=>finish(),15000);
  return {result,close:()=>finish()};
}
async function observedResponse(observer:ReturnType<typeof responseFor>):Promise<Response>{
  const response=await observer.result;if(!response)throw new StateNotReached('EXPECTED_PUBLIC_RESPONSE_NOT_OBSERVED');return response;
}
// Status-only observation of the app's own ordinary GET /me. No credential, body, direct probe, or session transfer.
function anonymousObservation(page:Page){
  const exact=(r:Request)=>r.url()===ORIGIN+'/api/v1/me';
  const seen=new Map<Request,number|undefined>();let unknown=false;
  const started=(r:Request)=>{if(!exact(r))return;if(r.method()!=='GET'||r.redirectedFrom()||seen.size>=8){unknown=true;return}seen.set(r,undefined)};
  const answered=(r:Response)=>{const q=r.request();if(!exact(q))return;if(!seen.has(q)){unknown=true;return}seen.set(q,r.status())};
  const failed=(r:Request)=>{if(exact(r))unknown=true};
  page.on('request',started);page.on('response',answered);page.on('requestfailed',failed);
  function status():'ANONYMOUS_401'|'ABSENT'|'NON_ANONYMOUS'|'UNCERTAIN'{
    if(unknown)return 'UNCERTAIN';
    if([...seen.values()].some(x=>x!==undefined&&x!==401))return 'NON_ANONYMOUS';
    if(!seen.size)return 'ABSENT';
    return [...seen.values()].every(x=>x===401)?'ANONYMOUS_401':'UNCERTAIN';
  }
  async function requireAnonymous(){
    const deadline=Date.now()+8000;
    while(Date.now()<deadline&&!unknown&&['ABSENT','UNCERTAIN'].includes(status()))await new Promise<void>(resolve=>setTimeout(resolve,150));
    const result=status();
    if(result==='ABSENT'||result==='NON_ANONYMOUS')throw new FixtureBlocked(result==='ABSENT'?'ANONYMOUS_OBSERVATION_ABSENT':'NON_ANONYMOUS_STATE');
    if(result!=='ANONYMOUS_401')throw new StateNotReached('ANONYMOUS_OBSERVATION_UNCERTAIN');
  }
  return {status,requireAnonymous,close:()=>{page.off('request',started);page.off('response',answered);page.off('requestfailed',failed)}};
}
async function stableCheck(obs:Observation[],name:string,read:()=>Promise<boolean>){
  let consecutive=0,passed=false;
  try{await expect.poll(async()=>{let ok=false;try{ok=await read()}catch{/* transient surface */}consecutive=ok?consecutive+1:0;return consecutive>=2},{timeout:10000,intervals:[150,300,500]}).toBe(true);passed=true;}catch{/* bounded observed result */}
  check(obs,name,passed);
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
  check(obs,label+'-shape',!!value&&Array.isArray(value.items)&&value.items.length<=100&&Number.isInteger(value.total)&&value.total>=0&&value.total>=value.items.length&&value.items.every(modelShape));
  check(obs,label+'-unique-model-identities',new Set(value.items.map(m=>m.id)).size===value.items.length);
  check(obs,label+'-shopper-fields',shopperSafe(value));
  return value;
}
async function cards(obs:Observation[], page:Page, models:Model[], total:number):Promise<void> {
  const grid=await see(obs,'result-grid-visible',visible(page.locator('.catalog-results .grid')));
  const count=page.locator('.toolbar [aria-live="polite"]').filter({hasText:new RegExp('^\\s*'+total+'\\s+sản phẩm\\s*$','i')});
  await see(obs,'result-count-visible',visible(count));
  await stableCheck(obs,'exact-rendered-card-count',async()=>await grid.locator('.catalog-card').count()===models.length);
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
async function browse(obs:Observation[],page:Page,requireAnonymous:()=>Promise<void>):Promise<Catalog> {
  const incoming=responseFor(page,'/catalog/products',u=>browseQuery(u));
  let result:Catalog;
  try{
    await page.goto(ORIGIN+'/#/catalog',{waitUntil:'domcontentloaded'});
    await requireAnonymous();
    result=await parseCatalog(obs,await observedResponse(incoming),'catalog-default');
  }finally{incoming.close()}
  if(result.total!==SEED.length||!knownSeed(result.items))throw new FixtureBlocked('PUBLIC_CATALOG_SEED_UNAVAILABLE');
  await cards(obs,page,result.items,result.total);
  check(obs,'browse-current-route',exactUrl(page,'/catalog'));
  return result;
}
async function pdp(obs:Observation[],page:Page,requireAnonymous:()=>Promise<void>):Promise<Detail> {
  const incoming=responseFor(page,'/catalog/products/moc');let result:Detail;
  try{
    await page.goto(ORIGIN+'/#/products/moc',{waitUntil:'domcontentloaded'});
    await requireAnonymous();
    result=await publicJson(obs,await observedResponse(incoming),'product-detail') as Detail;
  }finally{incoming.close()}
  check(obs,'product-detail-shape',!!result&&modelShape(result.model)&&Array.isArray(result.variants)&&result.variants.length<=100&&result.variants.every(variantShape));
  check(obs,'product-detail-shopper-fields',shopperSafe(result));
  if(result.model.id!=='moc')throw new FixtureBlocked('PUBLIC_PDP_SEED_UNAVAILABLE');
  const defaults=result.variants.filter(v=>v.id===result.model.default_variant_id);
  check(obs,'exact-default-variant',defaults.length===1);
  const selected=defaults[0];
  await see(obs,'product-title',visible(page.getByRole('heading',{name:result.model.name,exact:true})));
  const sku=visible(page.locator('.sku,.mobile-sku'));
  await stableCheck(obs,'pdp-selected-sku-exact',async()=>await sku.isVisible()&&(await sku.locator('b').innerText()).trim()===selected.sku);
  const price=visible(page.locator('.price-proof .price')),regular=visible(page.locator('.promoprice s'));
  await stableCheck(obs,'pdp-regular-and-displayed-price-exact',async()=>{
    if(!await price.isVisible())return false;
    const displayed=(await price.innerText()).replace(/[^0-9]/g,'');
    if(!displayed)return false;
    if(!await regular.isVisible())return Number(displayed)===selected.price_vnd;
    const base=(await regular.innerText()).replace(/[^0-9]/g,'');
    return !!base&&Number(base)===selected.price_vnd&&Number.isSafeInteger(Number(displayed))&&Number(displayed)>=0&&Number(displayed)<selected.price_vnd;
  });
  if(typeof selected.finish==='string'&&selected.finish) {
    const radio=await see(obs,'pdp-current-finish-visible',visible(page.getByRole('radio',{name:selected.finish,exact:true})));
    check(obs,'pdp-current-finish-checked',await radio.isChecked());
  }
  check(obs,'pdp-current-route',exactUrl(page,'/products/moc'));
  return result;
}

async function evidence(page:Page,testInfo:TestInfo,c:Case,exercise:(obs:Observation[],requireAnonymous:()=>Promise<void>)=>Promise<Result>):Promise<void>{
  const observations:Observation[]=[];
  let functional:'PASS_SCOPED'|'FAIL'|'FIXTURE_BLOCKED'|'UNTESTED'='UNTESTED';
  let screenshot:'attached'|'unavailable'|'size-capped'='unavailable';
  let blocker='NOT_EXECUTED_TO_COMPLETION',actual:{width:number;height:number}|undefined,panelBounds:{width:number;height:number}|undefined;
  let observedViewport:{width:number;height:number;deviceScaleFactor:number}|undefined;
  let thrown:Error|undefined;
  const storageConfigured=testInfo.project.use.storageState!==undefined;
  const anon=anonymousObservation(page);
  const expectedRoute=c.id.startsWith('browse')?'/catalog':'/products/moc';
  async function requireCaptureState(){
    await anon.requireAnonymous();
    const viewport=page.viewportSize(),dpr=await page.evaluate(()=>window.devicePixelRatio);
    if(viewport)observedViewport={...viewport,deviceScaleFactor:dpr};
    if(!exactUrl(page,expectedRoute))throw new StateNotReached('CAPTURE_ROUTE_MISMATCH');
    if(viewport?.width!==c.viewport[0]||viewport.height!==c.viewport[1]||dpr!==1)throw new FixtureBlocked('CAPTURE_VIEWPORT_OR_DPR_MISMATCH');
    if(anon.status()!=='ANONYMOUS_401')throw new StateNotReached('CAPTURE_ANONYMOUS_OBSERVATION_UNCERTAIN');
  }
  try{
    if(storageConfigured)throw new FixtureBlocked('CONFIGURED_STORAGE_STATE_NOT_ALLOWED');
    await page.setViewportSize({width:c.viewport[0],height:c.viewport[1]});
    const viewport=page.viewportSize(),dpr=await page.evaluate(()=>window.devicePixelRatio);
    if(viewport)observedViewport={...viewport,deviceScaleFactor:dpr};
    if(viewport?.width!==c.viewport[0]||viewport.height!==c.viewport[1]||dpr!==1)throw new FixtureBlocked('VIEWPORT_OR_DPR_MISMATCH');
    const result=await exercise(observations,anon.requireAnonymous);
    await requireCaptureState();
    // Actual pixels at the existing target state only; no generated reference or scaling.
    const dimensions=c.scope==='panel'&&result.panel?await result.panel.boundingBox():
      c.scope==='page'?await page.evaluate(()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight})):null;
    if(c.scope==='panel'&&dimensions)panelBounds={width:dimensions.width,height:dimensions.height};
    if(dimensions&&dimensions.width>0&&dimensions.height>0&&dimensions.width*dimensions.height<=12000000){
      let pixels:Buffer|undefined;
      await requireCaptureState();
      try{pixels=c.scope==='panel'&&result.panel?await result.panel.screenshot({timeout:8000}):await page.screenshot({fullPage:true,timeout:8000});}catch{/* actual capture unavailable */}
      // Discard without attaching if the route, exact viewport/DPR, or confirmed anonymous state changed during capture.
      await requireCaptureState();
      if(pixels&&pixels.length<=5*1024*1024&&pixels.length>=24&&pixels.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))){
        actual={width:pixels.readUInt32BE(16),height:pixels.readUInt32BE(20)};
        await testInfo.attach(c.id+'.actual.png',{body:pixels,contentType:'image/png'});screenshot='attached';
      }else if(pixels&&pixels.length>5*1024*1024)screenshot='size-capped';
    }else if(dimensions)screenshot='size-capped';
    if(c.scope==='page'&&dimensions)check(observations,'document-horizontal-reflow',dimensions.width<=c.viewport[0]+1);
    if(result.afterCapture)await result.afterCapture();
    await anon.requireAnonymous();
    functional='PASS_SCOPED';blocker='';
  }catch(e){
    if(e instanceof FixtureBlocked){functional='FIXTURE_BLOCKED';blocker=e.message;}
    else if(e instanceof StateNotReached){functional='UNTESTED';blocker=e.message;thrown=new Error('Expected bounded state was not confirmed; see evidence.');}
    else if(e instanceof ObservedFailure){functional=anon.status()==='ANONYMOUS_401'?'FAIL':'UNTESTED';blocker='OBSERVED_ASSERTION_FAILED_REVIEW_REQUIRED';thrown=new Error('Bounded observation requires review; see evidence.');}
    else{functional='UNTESTED';blocker='RUNNER_OR_STATE_NOT_REACHED';thrown=new Error('Expected observable state was not reached; see evidence.');}
  }finally{
    const sha=process.env.GITHUB_SHA;
    const checks:Record<string,boolean>={};for(const o of observations)checks[o.name]=(checks[o.name]??true)&&o.passed;
    await testInfo.attach(c.id+'.evidence.json',{contentType:'application/json',body:Buffer.from(JSON.stringify({
      schema:1,caseId:c.id,authoredAgainst:AUTHORED_AGAINST,candidateSha:sha&&/^[a-f0-9]{40}$/.test(sha)?sha:null,
      figma:{node:c.node,native:{width:c.native[0],height:c.native[1]},scope:c.scope},
      viewport:{width:c.viewport[0],height:c.viewport[1],deviceScaleFactor:1},observedViewport,
      fixtureQualification:c.fixture,expectedRoute:'#'+expectedRoute,anonymousObservation:anon.status(),storageStateConfigured:storageConfigured,
      functional,visual:'UNVERIFIED',referenceComparison:'NOT_PERFORMED',checks,actual,panelBounds,screenshot,srs:c.srs,blocker:blocker||undefined,
      comment:'No independent same-state reference diff or environment/guard verdict is implied.'
    },null,2))});
    anon.close();
  }
  if(functional==='FIXTURE_BLOCKED')test.skip(true,blocker);
  if(thrown)throw thrown;
}

const catalogFixture='ordinary-public-seed-may-differ-from-rich-Figma-data';
for(const [label,width,height,browseNode,pdpNode,reviewNode,reviewWidth,reviewHeight,parent] of [
  ['desktop',1440,2360,'864:4561','864:4563','1002:9844',720,480,720],
  ['mobile',390,2220,'864:4562','864:4564','1002:9845',390,600,390]
] as const){
  test('proposed Browse '+label,async({page},info)=>{
    const c:Case={id:'browse-'+label,node:browseNode,native:[width,height],viewport:[width,width===390?844:900],scope:'page',fixture:catalogFixture,srs:'Catalog PUBLIC-001/008; Browse 12–24; Listing Add 22A'};
    await evidence(page,info,c,async (obs,requireAnonymous)=>{await browse(obs,page,requireAnonymous);return {};});
  });
  test('proposed PDP '+label,async({page},info)=>{
    const c:Case={id:'pdp-'+label,node:pdpNode,native:[width,width===390?2600:1800],viewport:[width,width===390?844:900],scope:'page',fixture:catalogFixture,srs:'Catalog PUBLIC-002/003/007; PDP 29–35'};
    await evidence(page,info,c,async (obs,requireAnonymous)=>{await pdp(obs,page,requireAnonymous);return {};});
  });
  test('proposed PDP empty public reviews '+label,async({page},info)=>{
    const c:Case={id:'empty-reviews-'+label,node:reviewNode,native:[reviewWidth,reviewHeight],viewport:[parent,parent===390?844:900],scope:'panel',fixture:'natural-zero-public-review-fixture-only',srs:'ENG-PUB-REV-001/002; ENG-CAT-001/002'};
    await evidence(page,info,c,async (obs,requireAnonymous)=>{
      const incoming=responseFor(page,'/engagement/products/moc/reviews');
      let body:{count:number;average:number|null;reviews:unknown[];next_offset:number|null};
      try{
        await pdp(obs,page,requireAnonymous);
        body=await publicJson(obs,await observedResponse(incoming),'public-reviews') as typeof body;
      }finally{incoming.close()}
      check(obs,'review-shape',!!body&&Number.isInteger(body.count)&&body.count>=0&&Array.isArray(body.reviews)&&body.reviews.length<=100);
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
  await evidence(page,info,c,async (obs,requireAnonymous)=>{
    const unfiltered=await browse(obs,page,requireAnonymous);
    const group=await see(obs,'material-group',visible(page.getByText('Chất liệu',{exact:true})));
    const wood=visible(page.getByRole('radio',{name:'Gỗ',exact:true}));
    if(!await wood.isVisible())await group.click();
    await see(obs,'wood-option',wood);
    const incoming=responseFor(page,'/catalog/products',u=>browseQuery(u,'Gỗ'));let filtered:Catalog;
    try{
      await wood.check();
      filtered=await parseCatalog(obs,await observedResponse(incoming),'catalog-wood');
    }finally{incoming.close()}
    check(obs,'wood-filter-selected-and-expanded',await wood.isVisible()&&await wood.isChecked());
    if(filtered.total<1||filtered.items.length!==filtered.total||filtered.total>=unfiltered.total||!filtered.items.every(m=>SEED.includes(m.id)))throw new FixtureBlocked('WOOD_FILTER_VARIATION_NOT_IN_SEED');
    await cards(obs,page,filtered.items,filtered.total);
    const grid=visible(page.locator('.catalog-results .grid'));
    for(const m of unfiltered.items.filter(x=>!filtered.items.some(y=>x.id===y.id)))check(obs,'excluded-card-absent',await grid.getByRole('heading',{name:m.name,exact:true}).count()===0);
    return {};
  });
});

test('proposed Browse mobile filter keyboard and focus',async({page},info)=>{
  const c:Case={id:'browse-filter-mobile',node:'924:243',native:[390,2220],viewport:[390,844],scope:'page',fixture:catalogFixture,srs:'Catalog Browse 18–23; mobile filter keyboard'};
  await evidence(page,info,c,async (obs,requireAnonymous)=>{
    await browse(obs,page,requireAnonymous);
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

