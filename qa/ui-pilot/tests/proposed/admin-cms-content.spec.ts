/**
 * Public editorial checks against the CI article fixture.
 * Private acceptance checklist (not executable without separately reviewed,
 * already-existing authorized synthetic staff session and fixture):
 * - Catalog references loaded D/M: 756:2008 (1440×980), 790:91 (390×900).
 *   SRS Catalog §8/20: visible same-kind choices, current stable row identity,
 *   retained inactive labels, list filtering; no edit/activation/assignment.
 * - Content inventory D/M: 864:4253 (1440×760), 864:4315 (390×940).
 *   CNT-ADM-LST-001–003: actual authorized inventory, visible type/status/search
 *   and schedule state, original order/count; no publication/taxonomy changes.
 * - Existing Idea Article draft D/M: 864:6118 (1440×2100), 864:6119 (390×2500).
 *   CNT-ADM-EDT-001–006: actual authorized existing saved working draft,
 *   semantic block order and displayed status; no draft creation/save.
 * All three private pairs: FIXTURE_BLOCKED in this proposal; no navigation,
 * login, credential entry, private capture, or invented synthetic records.
 */
import {test,expect,type Page,type Locator,type TestInfo,type Response} from '@playwright/test';

type Dimensions={width:number;height:number};
type Case={caseId:string;mode:'empty'|'discovery';node:string;native:Dimensions;viewport:Dimensions};
type Evidence={
 schema:1;caseId:string;figma:{node:string;native:Dimensions;scope:'panel'|'page'};
 viewport:Dimensions&{deviceScaleFactor:1};observedViewport?:Dimensions&{deviceScaleFactor:number};
 fixtureQualification:string;functional:'PASS_SCOPED'|'FAIL'|'UNTESTED'|'FIXTURE_BLOCKED';
 visual:'UNVERIFIED'|'PARTIAL';referenceComparison:'NOT_PERFORMED';checks:Record<string,boolean>;
 actual?:Dimensions;panelBounds?:Dimensions;blocker?:string;
};
type Result={evidence:Evidence;screenshot?:Buffer};
type AnonymousObservation={saw401:boolean;unconfirmed:boolean;signedIn:boolean};
const cases:Case[]=[
 {caseId:'ideas-discovery-desktop',mode:'discovery',node:'864:3790',native:{width:1440,height:1140},viewport:{width:1440,height:900}},
 {caseId:'ideas-discovery-mobile',mode:'discovery',node:'864:3830',native:{width:390,height:1540},viewport:{width:390,height:844}},
 {caseId:'ideas-empty-desktop',mode:'empty',node:'864:3853',native:{width:720,height:520},viewport:{width:1440,height:900}},
 {caseId:'ideas-empty-mobile',mode:'empty',node:'864:3861',native:{width:390,height:600},viewport:{width:390,height:844}},
];
// Only the existing reviewed synthetic public target is eligible; this
// draft neither creates that environment nor authorizes its execution.
const syntheticOrigin='http://127.0.0.1:4173';
const fixtureCap=128*1024, pngCap=5*1024*1024, pixelCap=12_000_000;
const kinds=new Set(['article','guide','landing']);
class ScopedAssertionFailure extends Error {}

async function check(e:Evidence,name:string,observe:()=>Promise<boolean>){
 // Record booleans and static labels only, not dynamic DOM text or responses.
 try{await expect.poll(observe,{timeout:5000}).toBe(true);e.checks[name]=true;}
 catch{e.checks[name]=false;throw new ScopedAssertionFailure(name);}
}
function stop(e:Evidence,blocker:string,functional:'UNTESTED'|'FIXTURE_BLOCKED'):void{
 e.blocker=blocker;e.functional=functional;
}
async function actualViewport(page:Page){
 return page.evaluate(()=>({width:innerWidth,height:innerHeight,deviceScaleFactor:devicePixelRatio}));
}
function matchingViewport(e:Evidence){
 const v=e.observedViewport;
 return !!v&&v.width===e.viewport.width&&v.height===e.viewport.height&&v.deviceScaleFactor===e.viewport.deviceScaleFactor;
}
function observeOrdinarySession(r:Response,anon:AnonymousObservation){
 if(r.url()!==syntheticOrigin+'/api/v1/me'||r.request().method()!=='GET')return;
 // Only status of an ordinary app request; never read /me content or auth state.
 if(!r.request().redirectedFrom()&&r.status()===401)anon.saw401=true;
 else{anon.unconfirmed=true;if(!r.request().redirectedFrom()&&r.status()===200)anon.signedIn=true;}
}
function anonymousConfirmed(anon:AnonymousObservation){return anon.saw401&&!anon.unconfirmed;}
function blockUnconfirmedAnonymous(e:Evidence,anon:AnonymousObservation){
 e.checks['ordinary-anonymous-session-confirmed']=false;
 e.fixtureQualification='PUBLIC_ANONYMOUS_FIXTURE_UNCONFIRMED';
 stop(e,anon.signedIn?'ANONYMOUS_FIXTURE_UNAVAILABLE':'ANONYMOUS_SESSION_RESPONSE_UNCONFIRMED',anon.signedIn?'FIXTURE_BLOCKED':'UNTESTED');
}
async function observePublicFixture(page:Page,e:Evidence,anon:AnonymousObservation):Promise<{total:number;guides:number}|null>{
 // Observe the page's real public GET, not an extra fixture request. Never
 // attach a body, headers, titles, slug or IDs from this response.
 // The public content route can load without issuing a session request.
 // Read only the session status using this case's fresh loopback context.
 const session=await page.request.get(syntheticOrigin+'/api/v1/me',{maxRedirects:0});
 anon.saw401=session.status()===401;
 if(!anonymousConfirmed(anon)){blockUnconfirmedAnonymous(e,anon);return null;}
 const [response]=await Promise.all([
  page.waitForResponse(r=>r.url()===syntheticOrigin+'/api/v1/content'&&r.request().method()==='GET',{timeout:10000}),
  page.goto('/#/content',{waitUntil:'domcontentloaded'}),
 ]);
 if(!anonymousConfirmed(anon)){blockUnconfirmedAnonymous(e,anon);return null;}
 e.checks['ordinary-anonymous-session-confirmed']=true;
 const declared=response.headers()['content-length'];
 const size=declared&&/^\d+$/.test(declared)?Number(declared):NaN;
 const exact=response.status()===200&&!response.request().redirectedFrom()&&Number.isSafeInteger(size)&&size>0&&size<=fixtureCap;
 e.checks['ordinary-public-list-bounded-response']=exact;
 if(!exact)return null;
 const bytes=await response.body();
 if(bytes.length===0||bytes.length>fixtureCap)return null;
 let rows:unknown;
 try{rows=JSON.parse(bytes.toString('utf8'));}catch{return null;}
 if(!Array.isArray(rows)||rows.length>1000||!rows.every(row=>row!==null&&typeof row==='object'&&kinds.has(row.kind)))return null;
 e.checks['public-list-shape-confirmed']=true;
 return {total:rows.length,guides:rows.filter(row=>row.kind==='guide').length};
}
async function captureActual(page:Page,result:Result,anon:AnonymousObservation,panel?:Locator){
 const e=result.evidence;
 try{
  // Only the observed semantic panel or natural full page; no state
  // fabrication, masks, resizing, reference replacement, or visual PASS.
  e.observedViewport=await actualViewport(page);
  if(!matchingViewport(e)||!anonymousConfirmed(anon))return;
  const viewportBox=panel?await panel.boundingBox():await page.evaluate(()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight}));
  if(!viewportBox||!Number.isFinite(viewportBox.width)||!Number.isFinite(viewportBox.height)||viewportBox.width<=0||viewportBox.height<=0||viewportBox.width*viewportBox.height>pixelCap)return;
  if(!anonymousConfirmed(anon))return;
  const png=panel?await panel.screenshot({timeout:5000}):await page.screenshot({fullPage:true,timeout:5000});
  if(!anonymousConfirmed(anon)||png.length<24||png.length>pngCap||png.subarray(0,8).toString('hex')!=='89504e470d0a1a0a')return;
  const actual={width:png.readUInt32BE(16),height:png.readUInt32BE(20)};
  if(actual.width<=0||actual.height<=0||actual.width*actual.height>pixelCap)return;
  e.actual=actual;
  if(panel)e.panelBounds={width:viewportBox.width,height:viewportBox.height};
  result.screenshot=png;e.visual='PARTIAL';
 }catch{/* An unavailable image is UNVERIFIED, separate from functional observations. */}
}
async function inspect(page:Page,c:Case,testInfo:TestInfo):Promise<Result>{
 const e:Evidence={schema:1,caseId:c.caseId,figma:{node:c.node,native:c.native,scope:c.mode==='empty'?'panel':'page'},viewport:{...c.viewport,deviceScaleFactor:1},fixtureQualification:'PUBLIC_FIXTURE_UNPROVEN',functional:'UNTESTED',visual:'UNVERIFIED',referenceComparison:'NOT_PERFORMED',checks:{}};
 const result:Result={evidence:e};
 if(testInfo.project.use.baseURL!==syntheticOrigin){stop(e,'EXACT_EXISTING_SYNTHETIC_TARGET_UNAVAILABLE','UNTESTED');return result;}
 // Configuration presence only: do not read a storageState value, file, or cookie.
 if(Object.hasOwn(testInfo.project.use,'storageState')){stop(e,'CONFIGURED_STORAGE_STATE_NOT_ELIGIBLE','UNTESTED');return result;}
 const anon:AnonymousObservation={saw401:false,unconfirmed:false,signedIn:false};
 const sessionResponse=(r:Response)=>observeOrdinarySession(r,anon);
 page.on('response',sessionResponse);
 try{
  await page.setViewportSize(c.viewport);
  e.observedViewport=await actualViewport(page);
  if(!matchingViewport(e)){stop(e,'EXACT_VIEWPORT_UNAVAILABLE','UNTESTED');return result;}
  const fixture=await observePublicFixture(page,e,anon);
  if(!fixture){if(!e.blocker)stop(e,'PUBLIC_FIXTURE_RESPONSE_UNCONFIRMED','UNTESTED');return result;}
  if(!anonymousConfirmed(anon)){blockUnconfirmedAnonymous(e,anon);return result;}
  e.fixtureQualification=fixture.total?'PUBLIC_SYNTHETIC_LIST_NONEMPTY_DESIGN_CONTENT_MAY_DIFFER':'PUBLIC_SYNTHETIC_LIST_NATURALLY_EMPTY';
  const heading=page.getByRole('heading',{name:'Ý tưởng & cảm hứng',exact:true});
  const region=page.getByRole('region',{name:'Danh sách nội dung',exact:true});
  const typePicker=region.getByRole('combobox',{name:'Loại nội dung',exact:true});
  // CNT-DIS-001/002, public discovery; qualify exact current UI first.
  await check(e,'ideas-hub-heading',()=>heading.isVisible());
  await check(e,'ideas-list-region',()=>region.isVisible());
  const cards=region.getByRole('article');
  if(!fixture.total){
   await check(e,'natural-empty-distinct',()=>region.getByRole('heading',{name:'Chưa có nội dung',exact:true}).isVisible());
   if(c.mode==='discovery'){stop(e,'PUBLISHED_CONTENT_FIXTURE_EMPTY','FIXTURE_BLOCKED');return result;}
  }else{
   await expect(cards).toHaveCount(Math.min(3,fixture.total));
   await check(e,'first-page-card-count',async()=>await cards.count()===Math.min(3,fixture.total));
   await check(e,'published-content-link-visible',()=>cards.first().getByRole('link').first().isVisible());
  }
  if(c.mode==='discovery'){
   await captureActual(page,result,anon);e.functional='PASS_SCOPED';return result;
  }
  if(fixture.guides>0){
   e.fixtureQualification='PUBLIC_SYNTHETIC_GUIDE_FILTER_HAS_RESULTS';
   stop(e,'FILTERED_EMPTY_FIXTURE_UNAVAILABLE','FIXTURE_BLOCKED');return result;
  }
  // The natural general hub is not the filtered-empty state. Use only
  // the real visible type selector, then verify its independently observed
  // empty Guide result and clear via normal keyboard navigation.
  await check(e,'type-picker-visible',()=>typePicker.isVisible());
  await check(e,'guide-choice-present',async()=>await typePicker.getByRole('option',{name:'Cẩm nang',exact:true}).count()===1);
  if(!anonymousConfirmed(anon)){blockUnconfirmedAnonymous(e,anon);return result;}
  await typePicker.selectOption('guide');
  await region.getByRole('heading',{name:'Chưa có nội dung phù hợp',exact:true}).waitFor();
  await check(e,'guide-filter-selected',async()=>await typePicker.inputValue()==='guide');
  await check(e,'filtered-guide-heading',()=>page.getByRole('heading',{name:'Hướng dẫn mua sắm',exact:true}).isVisible());
  await check(e,'filtered-result-count-zero',()=>page.getByText('0 nội dung',{exact:true}).isVisible());
  await check(e,'filtered-empty-copy',()=>region.getByRole('heading',{name:'Chưa có nội dung phù hợp',exact:true}).isVisible());
  await check(e,'filtered-no-content-cards',async()=>await cards.count()===0);
  const clear=region.getByRole('link',{name:'Xóa bộ lọc',exact:true});
  await check(e,'filtered-clear-visible',()=>clear.isVisible());
  e.fixtureQualification=fixture.total?'PUBLIC_SYNTHETIC_GUIDE_EMPTY_FROM_NONEMPTY_LIST':'PUBLIC_SYNTHETIC_GUIDE_EMPTY_FROM_NATURAL_EMPTY_LIST';
  await captureActual(page,result,anon,region);
  if(!anonymousConfirmed(anon)){blockUnconfirmedAnonymous(e,anon);return result;}
  await clear.focus();await page.keyboard.press('Enter');
  await check(e,'keyboard-clear-restores-ideas',()=>heading.isVisible());
  await check(e,'keyboard-clear-restores-type-picker',async()=>await typePicker.inputValue()==='');
  e.functional='PASS_SCOPED';return result;
 }catch(error){
  e.functional=error instanceof ScopedAssertionFailure?'FAIL':'UNTESTED';
  e.blocker=error instanceof ScopedAssertionFailure?'OBSERVED_SCOPED_UI_ASSERTION_FAILED':'OBSERVATION_INCOMPLETE';
  return result;
 }finally{
  page.off('response',sessionResponse);
  if(anon.unconfirmed){
   // A later normal response invalidates eligibility too; never attach an
   // image from an uncertain anonymous visit.
   delete result.screenshot;delete e.actual;delete e.panelBounds;e.visual='UNVERIFIED';
   blockUnconfirmedAnonymous(e,anon);
  }
 }
}
for(const c of cases){
 test(c.caseId,async({page},testInfo)=>{
  const result=await inspect(page,c,testInfo);
  await testInfo.attach(c.caseId+'.evidence.json',{body:Buffer.from(JSON.stringify(result.evidence)),contentType:'application/json'});
  if(result.screenshot)await testInfo.attach(c.caseId+'.actual.png',{body:result.screenshot,contentType:'image/png'});
  if(result.evidence.functional==='FIXTURE_BLOCKED'||result.evidence.functional==='UNTESTED')test.skip(true,result.evidence.blocker);
  expect(result.evidence.functional).toBe('PASS_SCOPED');
 });
}
