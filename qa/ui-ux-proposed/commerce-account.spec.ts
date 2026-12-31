// UNREGISTERED REVIEW DRAFT ONLY. No current workflow discovers this file.
// A future reviewed scope must preserve the existing isolated synthetic fixture,
// network guard, and runner approvals. This file neither provisions fixtures nor
// authorizes browser execution. No login, account change, lookup or order submit.
// Fresh anonymous synthetic context must be independently reviewed and attested
// by the future approved runner before any page navigation or screenshot; the
// attestation is only evidence qualification and never grants execution approval.
import {test, expect, type Locator, type Page, type Response, type TestInfo} from '@playwright/test';

const authoringCheckpoint='fa450701d69448066ce108283fa316201844fbf0';
const origin='http://127.0.0.1:4173';
type DraftCase={
  id:string;
  kind:'sign-in'|'tracking';
  route:string;
  node:string;
  reference:{width:number;height:number};
  viewport:{width:number;height:number;deviceScaleFactor:1};
  srs:string;
};
const cases:readonly DraftCase[]=[
  {id:'proposed-guest-sign-in-desktop',kind:'sign-in',route:'/#/account/sign-in',node:'838:1442',
   reference:{width:1440,height:760},viewport:{width:1440,height:900,deviceScaleFactor:1},srs:'ACC-PUB-001/002; guest blank form only'},
  {id:'proposed-guest-sign-in-mobile',kind:'sign-in',route:'/#/account/sign-in',node:'840:2057',
   reference:{width:390,height:760},viewport:{width:390,height:844,deviceScaleFactor:1},srs:'ACC-PUB-001/002; guest blank form only'},
  {id:'proposed-blank-tracking-desktop',kind:'tracking',route:'/#/orders/track',node:'967:5027',
   reference:{width:720,height:760},viewport:{width:720,height:760,deviceScaleFactor:1},srs:'Order tracking lookup entry; no lookup submitted'},
  {id:'proposed-blank-tracking-mobile',kind:'tracking',route:'/#/orders/track',node:'967:5028',
   reference:{width:390,height:760},viewport:{width:390,height:760,deviceScaleFactor:1},srs:'Order tracking lookup entry; no lookup submitted'},
];
type Functional='UNTESTED'|'PASS_SCOPED'|'FAIL'|'FIXTURE_BLOCKED';
type Visual='UNVERIFIED'|'PARTIAL';
type Evidence={
  schema:1;caseId:string;draft:true;authoringCheckpoint:string;srs:string;route:string;
  figma:{node:string;native:DraftCase['reference'];scope:'page'};
  viewport:DraftCase['viewport'];observedViewport?:{width:number;height:number;deviceScaleFactor:number};
  fixtureQualification:'UNVERIFIED'|'REVIEWED_SYNTHETIC_CONTEXT_AND_PUBLIC_BLANK_FORM_OBSERVED'|'FIXTURE_BLOCKED';
  functional:Functional;visual:Visual;referenceComparison:'NOT_PERFORMED';
  checks:Record<string,boolean>;ordinaryMeStatus?:number|null;actual?:{width:number;height:number};dimensionsMatch?:boolean;
  visualReason:string;blocker?:string;
};
function evidence(c:DraftCase):Evidence{
  return {schema:1,caseId:c.id,draft:true,authoringCheckpoint,srs:c.srs,route:c.route,
    figma:{node:c.node,native:c.reference,scope:'page'},viewport:c.viewport,
    fixtureQualification:'UNVERIFIED',functional:'UNTESTED',visual:'UNVERIFIED',
    referenceComparison:'NOT_PERFORMED',checks:{},visualReason:'NO_SAME_STATE_REFERENCE_DIFF'};
}
function fixtureBlocked(e:Evidence,reason:string):never{
  e.fixtureQualification='FIXTURE_BLOCKED';e.blocker=reason;e.functional='FIXTURE_BLOCKED';
  test.skip(true,reason);
  throw Error('Fixture not available');
}
function checked(e:Evidence,key:string,pass:boolean){
  e.checks[key]=pass; expect(pass,key).toBe(true);
}
async function visibleUnique(locator:Locator,e:Evidence,key:string){
  const visible=await locator.waitFor({state:'visible',timeout:12000}).then(()=>true,()=>false);
  checked(e,key,visible&&await locator.count()===1);
  return locator;
}
async function blankRequired(field:Locator,e:Evidence,key:string,type:string,autocomplete:string){
  // Only a boolean is returned from the DOM; never expose an unexpected field value.
  const blank=await field.evaluate(el=>(el as HTMLInputElement).value==='');
  e.checks[key+'-blank']=blank;
  if(!blank)fixtureBlocked(e,'PUBLIC_FORM_NOT_BLANK');
  checked(e,key+'-type',await field.getAttribute('type')===type);
  checked(e,key+'-autocomplete',await field.getAttribute('autocomplete')===autocomplete);
  checked(e,key+'-required',await field.evaluate(el=>(el as HTMLInputElement).required));
  checked(e,key+'-enabled',await field.isEnabled());
}
async function tabReaches(page:Page,first:Locator,second:Locator,e:Evidence){
  await first.focus();
  checked(e,'initial-field-focused',await first.evaluate(el=>el===document.activeElement));
  let reached=false;
  for(let i=0;i<4;i++){
    await page.keyboard.press('Tab'); // No Enter, fill, click, or submission.
    if(await second.evaluate(el=>el===document.activeElement)){reached=true;break;}
  }
  checked(e,'next-field-keyboard-reachable',reached);
}
// Observe the app's existing ordinary same-origin /me response only. Never
// issue a request, examine a body or header, or probe authentication.
function observeOrdinaryAnonymous(page:Page,e:Evidence){
  const exact=(r:Response)=>r.url()===origin+'/api/v1/me'&&r.request().method()==='GET';
  let seen=false,conflict=false;
  const observed=(r:Response)=>{
    if(!exact(r))return;
    seen=true;const status=r.status();
    if(e.ordinaryMeStatus===undefined)e.ordinaryMeStatus=status;
    if(status!==401)conflict=true;
  };
  page.on('response',observed);
  const first=page.waitForResponse(exact,{timeout:12000}).then(()=>undefined,()=>undefined);
  return {
    first,
    check(){
      const qualified=seen&&!conflict&&e.ordinaryMeStatus===401;
      if(!seen)e.ordinaryMeStatus=null;
      e.checks['ordinary-app-me-anonymous-401']=qualified;
      if(!qualified)fixtureBlocked(e,'ORDINARY_APP_ANONYMOUS_STATUS_NOT_OBSERVED');
    },
    close:()=>page.off('response',observed)
  };
}
async function checkPublicShell(page:Page,e:Evidence){
  // Known pending-add/auth continuation notices or an alert indicate the
  // expected fresh public blank state was not observed. Do not capture them.
  const unexpected=await page.locator('.pending-add-notice, .status[role="alert"], [role="alert"]').filter({visible:true}).count();
  e.checks['no-unexpected-global-notice']=unexpected===0;
  if(unexpected!==0)fixtureBlocked(e,'UNEXPECTED_PUBLIC_STATE_NOTICE');
}
async function observeViewport(page:Page,e:Evidence){
  const observed=await page.evaluate(()=>({width:window.innerWidth,height:window.innerHeight,deviceScaleFactor:window.devicePixelRatio}));
  e.observedViewport=observed;
  const match=observed.width===e.viewport.width&&observed.height===e.viewport.height&&observed.deviceScaleFactor===e.viewport.deviceScaleFactor;
  e.checks['observed-viewport-matches']=match;
  if(!match)fixtureBlocked(e,'EXPECTED_VIEWPORT_OR_DPR_NOT_OBSERVED');
}
async function attachPublicCapture(page:Page,info:TestInfo,e:Evidence,fields:readonly Locator[],verifyAnonymous:()=>void,verifyState?:()=>Promise<void>){
  // Recheck actual state immediately before capture, without reading any value.
  // The reviewed fixture prerequisite remains distinct from visual form evidence.
  if(page.url()!==origin+e.route)fixtureBlocked(e,'EXPECTED_PUBLIC_FORM_ROUTE_UNAVAILABLE');
  verifyAnonymous();
  await checkPublicShell(page,e);
  await observeViewport(page,e);
  if(verifyState)await verifyState();
  for(const field of fields)if(!await field.evaluate(el=>(el as HTMLInputElement).value===''))fixtureBlocked(e,'PUBLIC_FORM_NOT_BLANK');
  // No customer data, reference fabrication, resize/padding, or visual acceptance.
  verifyAnonymous();
  const bytes=await page.screenshot({fullPage:true,animations:'disabled'});
  // Don't attach the in-memory capture if the scoped state changed meanwhile.
  verifyAnonymous();await checkPublicShell(page,e);
  if(verifyState)await verifyState();
  for(const field of fields)if(!await field.evaluate(el=>(el as HTMLInputElement).value===''))fixtureBlocked(e,'PUBLIC_FORM_NOT_BLANK');
  await observeViewport(page,e);
  if(page.url()!==origin+e.route)fixtureBlocked(e,'EXPECTED_PUBLIC_FORM_ROUTE_UNAVAILABLE');
  const width=bytes.readUInt32BE(16),height=bytes.readUInt32BE(20);
  const dimensionsMatch=width===e.figma.native.width&&height===e.figma.native.height;
  verifyAnonymous();
  e.actual={width,height};e.dimensionsMatch=dimensionsMatch;
  e.visual=dimensionsMatch?'UNVERIFIED':'PARTIAL';
  e.visualReason=dimensionsMatch?'SAME_STATE_REFERENCE_DIFF_NOT_PERFORMED':'CAPTURE_REFERENCE_DIMENSIONS_DIFFER';
  await info.attach(e.caseId+'-actual.png',{body:bytes,contentType:'image/png'});
}
async function checkBlankSignIn(page:Page,info:TestInfo,e:Evidence,verifyAnonymous:()=>void){
  await visibleUnique(page.getByRole('heading',{name:'Đăng nhập',exact:true}),e,'sign-in-heading');
  if(await page.getByRole('button',{name:'Dùng tài khoản demo',exact:true}).isVisible())fixtureBlocked(e,'LIVE_GUEST_FORM_UNAVAILABLE');
  const email=await visibleUnique(page.getByLabel('Email',{exact:true}),e,'email-label-control');
  const password=await visibleUnique(page.getByLabel('Mật khẩu',{exact:true}),e,'password-label-control');
  await blankRequired(email,e,'email','email','email');
  await blankRequired(password,e,'password','password','current-password');
  const submit=await visibleUnique(page.getByRole('button',{name:'Đăng nhập',exact:true}),e,'sign-in-button');
  checked(e,'sign-in-submit-control',await submit.getAttribute('type')==='submit'&&await submit.isEnabled());
  const reveal=await visibleUnique(page.getByRole('button',{name:'Hiện mật khẩu',exact:true}),e,'password-reveal-control');
  checked(e,'password-reveal-non-submit',await reveal.getAttribute('type')==='button');
  // Blank fields alone never prove an anonymous session or a login flow.
  e.fixtureQualification='REVIEWED_SYNTHETIC_CONTEXT_AND_PUBLIC_BLANK_FORM_OBSERVED';
  await attachPublicCapture(page,info,e,[email,password],verifyAnonymous);
  await tabReaches(page,email,password,e);
}
async function trackingHasNoResult(page:Page,e:Evidence){
  const trackingRoot=page.locator('.tracking-focus').filter({visible:true});
  if(await trackingRoot.count()!==1)fixtureBlocked(e,'TRACKING_PUBLIC_FORM_SCOPE_UNAVAILABLE');
  // An existing result renders a panel/secondary heading here. No content of
  // that result is read, and a result-bearing fixture is not captured.
  const results=await trackingRoot.locator(':scope > .panel').filter({visible:true}).count();
  const resultHeadings=await trackingRoot.getByRole('heading',{level:2}).filter({visible:true}).count();
  const failure=await page.getByText('Không thể mở đơn hàng',{exact:true}).filter({visible:true}).count();
  e.checks['tracking-no-result-or-failure']=results===0&&resultHeadings===0&&failure===0;
  if(!e.checks['tracking-no-result-or-failure'])fixtureBlocked(e,'TRACKING_RESULT_OR_FAILURE_ALREADY_VISIBLE');
  const populatedCart=await page.getByRole('link',{name:/^Giỏ hàng, .+ sản phẩm$/}).filter({visible:true}).count();
  e.checks['no-populated-cart-indicator']=populatedCart===0;
  if(populatedCart!==0)fixtureBlocked(e,'UNEXPECTED_POPULATED_CART_INDICATOR');
}
async function checkBlankTracking(page:Page,info:TestInfo,e:Evidence,verifyAnonymous:()=>void){
  await visibleUnique(page.getByRole('heading',{name:'Theo dõi đơn hàng',exact:true}),e,'tracking-heading');
  if(await page.getByText('Nhập mã để mở đơn demo thuộc phiên của bạn.',{exact:true}).isVisible())fixtureBlocked(e,'LIVE_TRACKING_FORM_UNAVAILABLE');
  const orderCode=await visibleUnique(page.getByLabel('Mã đơn hàng',{exact:true}),e,'order-code-label-control');
  const phone=await visibleUnique(page.getByLabel('Số điện thoại đặt hàng',{exact:true}),e,'phone-label-control');
  await blankRequired(orderCode,e,'order-code','text','off');
  await blankRequired(phone,e,'phone','tel','tel');
  const submit=await visibleUnique(page.getByRole('button',{name:'Tra cứu đơn hàng',exact:true}),e,'tracking-button');
  checked(e,'tracking-submit-control',await submit.getAttribute('type')==='submit');
  await visibleUnique(page.getByText('Thông tin này chỉ dùng để xác minh quyền xem đơn.',{exact:true}),e,'tracking-privacy-guidance');
  const history=await visibleUnique(page.getByRole('link',{name:/Đơn hàng của tôi/}),e,'tracking-history-link');
  checked(e,'tracking-history-destination',await history.getAttribute('href')==='#/orders'); // Observe, never follow.
  await trackingHasNoResult(page,e);
  e.fixtureQualification='REVIEWED_SYNTHETIC_CONTEXT_AND_PUBLIC_BLANK_FORM_OBSERVED';
  await attachPublicCapture(page,info,e,[orderCode,phone],verifyAnonymous,()=>trackingHasNoResult(page,e));
  await tabReaches(page,orderCode,phone,e);
}
for(const c of cases){
  test(c.id,async({page},info)=>{
    const e=evidence(c);let stopAnonymous=()=>{};
    try{
      // This draft has no registered runner. Qualification must be supplied
      // independently by a future reviewed runner, not inferred from UI,
      // cookies, storage, a login attempt, or a test-created annotation.
      const attested=info.annotations.some(item=>item.type==='fixture-qualification'&&item.description==='REVIEWED_FRESH_SYNTHETIC_ANONYMOUS');
      e.checks['reviewed-fresh-anonymous-fixture-attested']=attested;
      if(!attested)fixtureBlocked(e,'FUTURE_REVIEWED_FIXTURE_PREREQUISITE_UNAVAILABLE');
      // Qualify only the absence of configured storage state; never inspect it.
      const storageStateAbsent=info.project.use.storageState===undefined;
      e.checks['configured-storage-state-absent']=storageStateAbsent;
      if(!storageStateAbsent)fixtureBlocked(e,'CONFIGURED_STORAGE_STATE_PRESENT');
      const anonymous=observeOrdinaryAnonymous(page,e);stopAnonymous=anonymous.close;
      await page.setViewportSize({width:c.viewport.width,height:c.viewport.height});
      await page.goto(origin+c.route,{waitUntil:'domcontentloaded'});
      if(page.url()!==origin+c.route)fixtureBlocked(e,'EXPECTED_PUBLIC_FORM_ROUTE_UNAVAILABLE');
      await anonymous.first;anonymous.check();
      // A route which naturally performs no ordinary /me cannot qualify this
      // anonymous screenshot; it stays fixture-blocked, with no added probe.
      await observeViewport(page,e);
      await checkPublicShell(page,e);
      if(c.kind==='sign-in')await checkBlankSignIn(page,info,e,anonymous.check);
      else await checkBlankTracking(page,info,e,anonymous.check);
      e.functional='PASS_SCOPED';
    }catch(error){
      if(e.functional!=='FIXTURE_BLOCKED')e.functional='FAIL';
      throw error;
    }finally{
      stopAnonymous();
      // Actual tested revision must be bound separately by the approved runner.
      // The authoring checkpoint is not a claim that this draft ran there.
      await info.attach(e.caseId+'-evidence.json',{body:Buffer.from(JSON.stringify(e,null,2)),contentType:'application/json'});
    }
  });
}

// FIXTURE_BLOCKED checklist only, NOT Playwright cases:
// 864:4553 / 864:4554  Existing loaded shopping bag, 1440x1080 / 390x980.
// Requires exact existing cart state/selection; no cart creation or pricing actions.
// 1087:21391 / 1087:21462 Accepted PurchaseHandoff revalidation, 1440x1080 / 390x1036.
// Requires existing owned accepted quotation+matching cart and read-only handoff snapshot;
// no creation, accept, revalidation, acknowledgment, checkout or place-order actions.
// 1100:4 / 1100:5 Owned Business request list, 1440x1160 / 390x1180.
// Requires pre-existing authorized synthetic session and matching requests; no login or mutation.
// 978:7789 / 978:7790 Existing case backend-safe status, 720x700 / 390x730.
// Requires already-owned synthetic case with matching state; no order, lookup or case creation.
// 1001:9456 / 1001:9457 Saved Lists default, 1440x980 / 390x1120.
// Requires already-provisioned matching owned list; no auth or list writes.
// These absent fixtures cannot support a visual verdict; no substitutes or fabricated states.
