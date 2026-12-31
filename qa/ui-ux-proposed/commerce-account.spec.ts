// UNREGISTERED REVIEW DRAFT ONLY. No current workflow discovers this file.
// A future reviewed scope must preserve the existing isolated synthetic fixture,
// network guard, and runner approvals. This file neither provisions fixtures nor
// authorizes browser execution. No login, account change, lookup or order submit.
import {test, expect, type Locator, type Page, type TestInfo} from '@playwright/test';

const authoringCheckpoint='fa450701d69448066ce108283fa316201844fbf0';
const origin='http://127.0.0.1:4173';
type DraftCase={
  id:string;
  kind:'sign-in'|'tracking';
  route:string;
  node:string;
  reference:{width:number;height:number};
  viewport:{width:number;height:number};
  srs:string;
};
const cases:readonly DraftCase[]=[
  {id:'proposed-guest-sign-in-desktop',kind:'sign-in',route:'/#/account/sign-in',node:'838:1442',
   reference:{width:1440,height:760},viewport:{width:1440,height:900},srs:'ACC-PUB-001/002; guest blank form only'},
  {id:'proposed-guest-sign-in-mobile',kind:'sign-in',route:'/#/account/sign-in',node:'840:2057',
   reference:{width:390,height:760},viewport:{width:390,height:844},srs:'ACC-PUB-001/002; guest blank form only'},
  {id:'proposed-blank-tracking-desktop',kind:'tracking',route:'/#/orders/track',node:'967:5027',
   reference:{width:720,height:760},viewport:{width:720,height:760},srs:'Order tracking lookup entry; no lookup submitted'},
  {id:'proposed-blank-tracking-mobile',kind:'tracking',route:'/#/orders/track',node:'967:5028',
   reference:{width:390,height:760},viewport:{width:390,height:760},srs:'Order tracking lookup entry; no lookup submitted'},
];
type Functional='UNTESTED'|'PASS_SCOPED'|'FAIL'|'FIXTURE_BLOCKED';
type Visual='UNVERIFIED'|'PARTIAL';
type Evidence={
  schema:'grip-ui-ux-proposed-v1';draft:boolean;authoringCheckpoint:string;
  id:string;nodeId:string;srs:string;viewport:DraftCase['viewport'];reference:DraftCase['reference'];
  fixture:'UNVERIFIED'|'PUBLIC_BLANK_LIVE_FORM_OBSERVED'|'FIXTURE_BLOCKED';
  reason:string|null;functional:Functional;visual:Visual;visualReason:string;
  capture:{width:number;height:number;dimensionsMatch:boolean}|null;
  referenceDiffPerformed:false;
};
function evidence(c:DraftCase):Evidence{
  return {schema:'grip-ui-ux-proposed-v1',draft:true,authoringCheckpoint,id:c.id,nodeId:c.node,srs:c.srs,
    viewport:c.viewport,reference:c.reference,fixture:'UNVERIFIED',reason:null,functional:'UNTESTED',
    visual:'UNVERIFIED',visualReason:'NO_SAME_STATE_REFERENCE_DIFF',capture:null,referenceDiffPerformed:false};
}
function fixtureBlocked(e:Evidence,reason:string):never{
  e.fixture='FIXTURE_BLOCKED';e.reason=reason;e.functional='FIXTURE_BLOCKED';
  test.skip(true,reason);
  throw Error('Fixture not available');
}
async function visibleUnique(locator:Locator){
  await expect(locator).toHaveCount(1);
  await expect(locator).toBeVisible();
  return locator;
}
async function blankRequired(field:Locator,e:Evidence,type:string,autocomplete:string){
  // Only a boolean is returned from the DOM; never expose an unexpected field value.
  if(!await field.evaluate(el=>(el as HTMLInputElement).value===''))fixtureBlocked(e,'PUBLIC_FORM_NOT_BLANK');
  await expect(field).toHaveAttribute('type',type);
  await expect(field).toHaveAttribute('autocomplete',autocomplete);
  expect(await field.evaluate(el=>(el as HTMLInputElement).required)).toBe(true);
  await expect(field).toBeEnabled();
}
async function tabReaches(page:Page,first:Locator,second:Locator){
  await first.focus();
  expect(await first.evaluate(el=>el===document.activeElement)).toBe(true);
  let reached=false;
  for(let i=0;i<4;i++){
    await page.keyboard.press('Tab'); // No Enter, fill, click, or submission.
    if(await second.evaluate(el=>el===document.activeElement)){reached=true;break;}
  }
  expect(reached).toBe(true);
}
async function attachPublicCapture(page:Page,info:TestInfo,e:Evidence){
  // Capture only after observing the expected blank live form. No customer data,
  // reference fabrication, resize/padding, or automatic visual acceptance.
  const bytes=await page.screenshot({fullPage:true,animations:'disabled'});
  const width=bytes.readUInt32BE(16),height=bytes.readUInt32BE(20);
  const dimensionsMatch=width===e.reference.width&&height===e.reference.height;
  e.capture={width,height,dimensionsMatch};
  e.visual=dimensionsMatch?'UNVERIFIED':'PARTIAL';
  e.visualReason=dimensionsMatch?'SAME_STATE_REFERENCE_DIFF_NOT_PERFORMED':'CAPTURE_REFERENCE_DIMENSIONS_DIFFER';
  await info.attach(e.id+'-actual.png',{body:bytes,contentType:'image/png'});
}
async function checkBlankSignIn(page:Page,info:TestInfo,e:Evidence){
  await visibleUnique(page.getByRole('heading',{name:'Đăng nhập',exact:true}));
  if(await page.getByRole('button',{name:'Dùng tài khoản demo',exact:true}).isVisible())fixtureBlocked(e,'LIVE_GUEST_FORM_UNAVAILABLE');
  const email=await visibleUnique(page.getByLabel('Email',{exact:true}));
  const password=await visibleUnique(page.getByLabel('Mật khẩu',{exact:true}));
  await blankRequired(email,e,'email','email');
  await blankRequired(password,e,'password','current-password');
  const submit=await visibleUnique(page.getByRole('button',{name:'Đăng nhập',exact:true}));
  await expect(submit).toHaveAttribute('type','submit');
  await expect(submit).toBeEnabled();
  const reveal=await visibleUnique(page.getByRole('button',{name:'Hiện mật khẩu',exact:true}));
  await expect(reveal).toHaveAttribute('type','button');
  e.fixture='PUBLIC_BLANK_LIVE_FORM_OBSERVED';
  await attachPublicCapture(page,info,e);
  await tabReaches(page,email,password);
}
async function checkBlankTracking(page:Page,info:TestInfo,e:Evidence){
  await visibleUnique(page.getByRole('heading',{name:'Theo dõi đơn hàng',exact:true}));
  if(await page.getByText('Nhập mã để mở đơn demo thuộc phiên của bạn.',{exact:true}).isVisible())fixtureBlocked(e,'LIVE_TRACKING_FORM_UNAVAILABLE');
  const orderCode=await visibleUnique(page.getByLabel('Mã đơn hàng',{exact:true}));
  const phone=await visibleUnique(page.getByLabel('Số điện thoại đặt hàng',{exact:true}));
  await blankRequired(orderCode,e,'text','off');
  await blankRequired(phone,e,'tel','tel');
  const submit=await visibleUnique(page.getByRole('button',{name:'Tra cứu đơn hàng',exact:true}));
  await expect(submit).toHaveAttribute('type','submit');
  await visibleUnique(page.getByText('Thông tin này chỉ dùng để xác minh quyền xem đơn.',{exact:true}));
  const history=await visibleUnique(page.getByRole('link',{name:/Đơn hàng của tôi/}));
  await expect(history).toHaveAttribute('href','#/orders'); // Observe, never follow.
  await expect(page.getByText('Không thể mở đơn hàng',{exact:true})).toHaveCount(0);
  e.fixture='PUBLIC_BLANK_LIVE_FORM_OBSERVED';
  await attachPublicCapture(page,info,e);
  await tabReaches(page,orderCode,phone);
}
for(const c of cases){
  test(c.id,async({page},info)=>{
    const e=evidence(c);
    try{
      await page.setViewportSize(c.viewport);
      await page.goto(origin+c.route,{waitUntil:'domcontentloaded'});
      if(page.url()!==origin+c.route)fixtureBlocked(e,'EXPECTED_PUBLIC_FORM_ROUTE_UNAVAILABLE');
      if(c.kind==='sign-in')await checkBlankSignIn(page,info,e);
      else await checkBlankTracking(page,info,e);
      e.functional='PASS_SCOPED';
    }catch(error){
      if(e.functional!=='FIXTURE_BLOCKED')e.functional='FAIL';
      throw error;
    }finally{
      // Actual tested revision must be bound separately by the approved runner.
      // The authoring checkpoint is not a claim that this draft ran there.
      await info.attach(e.id+'-evidence.json',{body:Buffer.from(JSON.stringify(e,null,2)),contentType:'application/json'});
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
